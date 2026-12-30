#!/usr/bin/env python3
"""Check that the SDK wheel on a release matches the source at that tag.

    python3 scripts/check_package_sync.py --tag v1.8.64
    python3 scripts/check_package_sync.py --latest

The wheel is the upgrade path: `pip install voidai-...whl` is what a Colab
runtime and a phone client run. It is built from `python-src/voidai` at the tag,
so every module in the wheel must be byte-identical to the tagged file and the
wheel version must equal the tagged package version. A wheel built from another
commit installs code that no tag describes, which is invisible until a user
reports a bug that was already fixed.

The comparison is pure: `compare()` takes the tagged files and an open wheel, so
the check can be tested without the network.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import sys
import urllib.error
import urllib.request
import zipfile

API = "https://api.github.com"
RAW = "https://raw.githubusercontent.com/%s/%s/%s"
DEFAULT_REPO = "jvoidial/void-ai-apk"
PREFIX = "python-src/voidai/"
WHEEL = re.compile(r"^voidai-(\d[^-]*)-py3-none-any\.whl$")


def token() -> str:
    return (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "").strip()


def get(url: str, raw: bool = False):
    request = urllib.request.Request(url, headers={
        "Authorization": "Bearer %s" % token(),
        "Accept": "application/vnd.github+json",
    })
    with urllib.request.urlopen(request, timeout=60) as response:
        payload = response.read()
    return payload if raw else json.loads(payload)


def package_version_bump(metadata: str) -> str:
    for line in metadata.splitlines():
        if line.startswith("Version:"):
            return line.split(":", 1)[1].strip()
    return ""


def compare(tree: dict[str, bytes], wheel: zipfile.ZipFile, source_init: bytes) -> dict:
    """Diff the tagged modules against the wheel's modules."""
    modules = {}
    metadata = ""
    for name in wheel.namelist():
        if name.startswith("voidai/") and name.endswith(".py"):
            modules[name.split("voidai/", 1)[1]] = wheel.read(name)
        elif name.endswith(".dist-info/METADATA"):
            metadata = wheel.read(name).decode("utf-8", "replace")

    differing = sorted(name for name in set(tree) & set(modules)
                       if hashlib.sha256(tree[name]).hexdigest()
                       != hashlib.sha256(modules[name]).hexdigest())
    unshipped = sorted(set(tree) - set(modules))
    extra = sorted(set(modules) - set(tree))
    version = package_version_bump(metadata)
    source_version = ""
    match = re.search(r'__version__\s*=\s*"([^"]+)"', source_init.decode("utf-8", "replace"))
    if match:
        source_version = match.group(1)
    return {
        "modules": len(tree),
        "wheel_modules": len(modules),
        "differing": differing,
        "unshipped": unshipped,
        "extra": extra,
        "version": version,
        "source_version": source_version,
        "version_ok": bool(version) and version == source_version,
        "ok": not differing and not unshipped and not extra
              and bool(version) and version == source_version,
    }


def tag_commit(repo: str, tag: str) -> str:
    """The commit a tag points at, following an annotated tag object."""
    data = get("%s/repos/%s/git/ref/tags/%s" % (API, repo, tag))
    target = data["object"]
    if target["type"] == "tag":
        target = get("%s/repos/%s/git/tags/%s" % (API, repo, target["sha"]))["object"]
    return target["sha"]


def tagged_modules(repo: str, sha: str) -> dict[str, bytes]:
    tree = get("%s/repos/%s/git/trees/%s?recursive=1" % (API, repo, sha))
    files = {}
    for entry in tree["tree"]:
        path = entry["path"]
        if entry["type"] != "blob" or not path.startswith(PREFIX) or not path.endswith(".py"):
            continue
        files[path[len(PREFIX):]] = get(RAW % (repo, sha, path), raw=True)
    return files


def latest_app_tag(repo: str) -> str:
    from voidai import release_audit
    return release_audit.latest_tag(repo, token())


def wheel_asset(repo: str, tag: str, version: str) -> dict:
    release = get("%s/repos/%s/releases/tags/%s" % (API, repo, tag))
    candidates = [asset for asset in release["assets"] if WHEEL.match(asset["name"])]
    if not candidates:
        raise SystemExit("no wheel on %s; the release carries no SDK package" % tag)
    for asset in candidates:
        if WHEEL.match(asset["name"]).group(1) == version:
            return asset
    return candidates[0]


def summary(result: dict, tag: str) -> str:
    lines = ["PACKAGE SYNC: %s, wheel %s vs source %s" % (
        tag, result["version"] or "(none)", result["source_version"] or "(none)")]
    lines.append("  %d modules, %d in the wheel, %d differ" % (
        result["modules"], result["wheel_modules"], len(result["differing"])))
    for name in result["differing"][:5]:
        lines.append("  DIFFERS %s" % name)
    for name in result["unshipped"][:5]:
        lines.append("  MISSING FROM WHEEL %s" % name)
    for name in result["extra"][:5]:
        lines.append("  NOT IN SOURCE %s" % name)
    if not result["version_ok"]:
        lines.append("  VERSION wheel %s != source %s" % (
            result["version"] or "(none)", result["source_version"] or "(none)"))
    lines.append("  " + ("the wheel matches the tag" if result["ok"]
                         else "the wheel does not match the tag"))
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check the SDK wheel matches its tag.")
    parser.add_argument("--tag", help="release tag, for example v1.8.64")
    parser.add_argument("--latest", action="store_true", help="newest app release")
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if not args.tag and not args.latest:
        parser.error("pass --tag or --latest")

    tag = args.tag or latest_app_tag(args.repo)
    try:
        sha = tag_commit(args.repo, tag)
        tree = tagged_modules(args.repo, sha)
        source_init = tree.get("__init__.py", b"")
        version = ""
        match = re.search(r'__version__\s*=\s*"([^"]+)"', source_init.decode("utf-8", "replace"))
        if match:
            version = match.group(1)
        asset = wheel_asset(args.repo, tag, version)
        payload = get(asset["browser_download_url"], raw=True)
    except urllib.error.HTTPError as error:
        print("PACKAGE SYNC: %s could not be read (HTTP %d)" % (tag, error.code))
        return 1

    with zipfile.ZipFile(io.BytesIO(payload)) as wheel:
        result = compare(tree, wheel, source_init)
    result["tag"] = tag
    result["wheel"] = asset["name"]
    if args.json:
        print(json.dumps(result, indent=1))
    else:
        print(summary(result, tag))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
