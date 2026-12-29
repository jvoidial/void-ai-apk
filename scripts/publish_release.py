#!/usr/bin/env python3
"""Publish the GGUF artifacts as a GitHub Release, the free weight host.

A GitHub Release asset can be 2 GB, downloads through GitHub's CDN, and needs no
subscription. That makes it the cheapest place to keep the weights when a
Hugging Face Space would need PRO.

    python3 scripts/publish_release.py --dir gguf --tag gguf-0.6b-v1
    python3 scripts/publish_release.py --dir gguf --tag gguf-0.6b-v1 --execute

Without ``--execute`` the script prints the plan and touches nothing. With it,
the script creates or reuses the release, uploads each asset, and verifies the
size GitHub reports against the local file.

``--no-weights`` uploads only the card, the manifest and the checksums, which is
what a draft looks like before the gigabytes go up.
"""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.github.com"
UPLOADS = "https://uploads.github.com"
MAX_ASSET_BYTES = 2 * 1024 ** 3
SMALL_ASSETS = ("MANIFEST.json", "README.md", "SHA256SUMS")
USER_AGENT = "VOIDASI/publish-release (+https://github.com/jvoidial/void-ai-apk)"


def say(text: str = "") -> None:
    print(text, flush=True)


def token_from_env(name: str) -> str:
    token = os.environ.get(name, "")
    if not token:
        raise SystemExit("%s is required; export a token with repo scope" % name)
    return token


def request(url: str, token: str, method: str = "GET", payload=None, raw=None,
            content_type="application/json"):
    """Call the GitHub API and return (status, parsed body or text)."""
    data = None
    headers = {
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "User-Agent": USER_AGENT,
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if raw is not None:
        data = raw
        headers["Content-Type"] = content_type
    elif payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=600) as response:
            body = response.read().decode("utf-8", "replace")
            return response.status, (json.loads(body) if body.strip().startswith(("{", "[")) else body)
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", "replace")
        try:
            parsed = json.loads(body)
        except json.JSONDecodeError:
            parsed = body
        return error.code, parsed


def assets_for(directory: Path, include_weights: bool, manifest=None):
    """Choose the files to attach, refusing anything the manifest rejected."""
    rejected = {item.get("quant") for item in (manifest or {}).get("rejected", [])}
    chosen, refused = [], []
    for path in sorted(directory.iterdir()):
        if not path.is_file():
            continue
        if path.suffix == ".gguf":
            quant = path.name.rsplit("-", 1)[-1].removesuffix(".gguf")
            if quant in rejected:
                refused.append((path, "the manifest marks %s rejected" % quant))
                continue
            if not include_weights:
                continue
        elif path.name not in SMALL_ASSETS:
            continue
        if path.stat().st_size > MAX_ASSET_BYTES:
            refused.append((path, "larger than the 2 GB asset limit"))
            continue
        chosen.append(path)
    return chosen, refused


def plan(args) -> dict:
    directory = Path(args.dir)
    if not directory.is_dir():
        raise SystemExit("no artifact directory at %s" % directory)
    manifest_path = directory / "MANIFEST.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.is_file() else {}
    chosen, refused = assets_for(directory, not args.no_weights, manifest)
    return {
        "repo": args.repo,
        "tag": args.tag,
        "draft": bool(args.draft),
        "assets": [{"name": item.name, "bytes": item.stat().st_size} for item in chosen],
        "total_bytes": sum(item.stat().st_size for item in chosen),
        "refused": [{"name": item.name, "reason": why} for item, why in refused],
    }


def find_release(repo: str, tag: str, token: str):
    status, body = request("%s/repos/%s/releases/tags/%s" % (API, repo, tag), token)
    if status == 200:
        return body
    if status == 404:
        return None
    raise SystemExit("cannot read releases: %s %s" % (status, body))


def create_release(args, token: str):
    notes = ""
    if args.notes_file:
        notes = Path(args.notes_file).read_text(encoding="utf-8")
    payload = {
        "tag_name": args.tag,
        "name": args.name or args.tag,
        "body": notes,
        "draft": bool(args.draft),
        "prerelease": bool(args.prerelease),
    }
    status, body = request("%s/repos/%s/releases" % (API, args.repo), token,
                           method="POST", payload=payload)
    if status not in (200, 201):
        raise SystemExit("cannot create the release: %s %s" % (status, body))
    return body


def delete_asset(repo: str, asset_id: int, token: str) -> None:
    request("%s/repos/%s/releases/assets/%d" % (API, repo, asset_id), token, method="DELETE")


def upload(repo: str, release: dict, path: Path, token: str) -> dict:
    existing = {asset["name"]: asset for asset in release.get("assets", [])}
    if path.name in existing:
        delete_asset(repo, existing[path.name]["id"], token)
    url = "%s/repos/%s/releases/%d/assets?name=%s" % (UPLOADS, repo, release["id"], path.name)
    started = time.time()
    with path.open("rb") as handle:
        status, body = request(url, token, method="POST", raw=handle.read(),
                               content_type="application/octet-stream")
    if status not in (200, 201):
        raise SystemExit("upload of %s failed: %s %s" % (path.name, status, body))
    say("  uploaded %-34s %10d bytes in %4.1fs" % (path.name, path.stat().st_size, time.time() - started))
    return body


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Publish the GGUF artifacts as a GitHub Release.")
    parser.add_argument("--dir", default="gguf", help="artifact directory")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "jvoidial/void-ai-apk"))
    parser.add_argument("--tag", default="gguf-0.6b-v1")
    parser.add_argument("--name", help="release title, defaults to the tag")
    parser.add_argument("--notes-file", help="markdown for the release body")
    parser.add_argument("--draft", action="store_true", help="create as a draft")
    parser.add_argument("--prerelease", action="store_true")
    parser.add_argument("--no-weights", action="store_true",
                        help="attach only the card, manifest and checksums")
    parser.add_argument("--token-env", default="GITHUB_TOKEN")
    parser.add_argument("--execute", action="store_true", help="actually create and upload")
    args = parser.parse_args(argv)

    report = plan(args)
    if not args.execute:
        say(json.dumps(report, indent=2))
        say("")
        say("dry run: pass --execute to create the release and upload")
        return 0

    token = token_from_env(args.token_env)
    release = find_release(args.repo, args.tag, token) or create_release(args, token)
    say("release %s (%s)" % (release["html_url"], "draft" if release.get("draft") else "published"))

    uploaded = []
    for entry in report["assets"]:
        path = Path(args.dir) / entry["name"]
        uploaded.append(upload(args.repo, release, path, token)["name"])

    refreshed = find_release(args.repo, args.tag, token) or {}
    remote = {asset["name"]: asset["size"] for asset in refreshed.get("assets", [])}
    verified = {name: remote.get(name) == (Path(args.dir) / name).stat().st_size
                for name in uploaded}
    say(json.dumps({"uploaded": uploaded, "verified": verified}, indent=2))
    return 0 if all(verified.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
