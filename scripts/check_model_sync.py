#!/usr/bin/env python3
"""Check that the public HF model files match the GitHub release that mirrors them.

The 0.6B preview is copied from Hugging Face into a GitHub release by
``scripts/fetch_own_model_release_assets.py``. Model lanes also publish their
own releases, so the mirror is looked up in the newest release that carries it
instead of assuming it is always the newest tag.

The HF tree API exposes the LFS SHA-256 as ``lfs.oid``; GitHub exposes the same
value as ``sha256:<hex>``. Small non-LFS files are checked by size and, when
fetched, by SHA-256.

No token is required for the public model repository. Use GITHUB_TOKEN for API
rate limits.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request

REPO = os.environ.get("VOIDAI_GITHUB_REPO", "jvoidial/void-ai-apk")
HF_REPO = "VOIDASI/voidasi-gpt-0.6b"
MODEL_MAP = {
    "model.safetensors": "voidasi-gpt-0.6b-model.safetensors",
    "adapter/adapter_model.safetensors": "voidasi-gpt-0.6b-adapter.safetensors",
    "README.md": "voidasi-gpt-0.6b-README.md",
    "MODEL_STATUS.json": "voidasi-gpt-0.6b-MODEL_STATUS.json",
    "TRAINING.md": "voidasi-gpt-0.6b-TRAINING.md",
    "training_report.json": "voidasi-gpt-0.6b-training_report.json",
    "LICENSE": "voidasi-gpt-0.6b-LICENSE",
}
SMALL_DOWNLOAD_LIMIT = 2_000_000


def _request(url, *, token=""):
    headers = {"User-Agent": "voidai-model-sync", "Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer %s" % token
    return urllib.request.Request(url, headers=headers)


def _json(url, token=""):
    with urllib.request.urlopen(_request(url, token=token), timeout=60) as response:
        return json.loads(response.read())


def _bytes(url):
    with urllib.request.urlopen(urllib.request.Request(
        url, headers={
            "User-Agent": "voidai-model-sync",
            "Accept": "application/octet-stream",
        }
    ), timeout=120) as response:
        return response.read()


def normalise_digest(value):
    text = str(value or "").strip().lower()
    return text.split(":", 1)[1] if text.startswith("sha256:") else text


def pick_mirrored_release(releases, wanted=MODEL_MAP.values()):
    """The newest published release that carries any of the mirror assets."""
    for release in releases:
        if release.get("draft"):
            continue
        assets = {asset["name"]: asset for asset in release.get("assets") or []}
        if set(wanted) & set(assets):
            return release, assets
    return None, {}


def mirrored_release():
    token = os.environ.get("GITHUB_TOKEN", "")
    releases = _json(
        "https://api.github.com/repos/%s/releases?per_page=40" % REPO, token
    )
    release, assets = pick_mirrored_release(releases)
    if release is None:
        raise ValueError("no published release carries the %s mirror" % HF_REPO)
    return release, assets


def hf_tree(repo=HF_REPO):
    rows = _json(
        "https://huggingface.co/api/models/%s/tree/main?recursive=true&expand=true" % repo
    )
    return {row["path"]: row for row in rows if row.get("type") == "file"}


def compare(release, assets, tree, repo=HF_REPO, download_small=True):
    rows = []
    for hf_name, gh_name in MODEL_MAP.items():
        asset = assets.get(gh_name)
        item = tree.get(hf_name)
        entry = {"hf": hf_name, "github": gh_name, "ok": False, "mode": "missing"}
        if not asset or not item:
            entry["detail"] = "missing HF file or GitHub asset"
            rows.append(entry)
            continue
        entry["size"] = {"hf": item.get("size"), "github": asset.get("size")}
        if item.get("size") != asset.get("size"):
            entry["detail"] = "size differs"
            rows.append(entry)
            continue
        lfs = (item.get("lfs") or {}).get("oid")
        digest = normalise_digest(asset.get("digest"))
        if lfs:
            entry["mode"] = "sha256"
            entry["sha256"] = {"hf": lfs, "github": digest}
            entry["ok"] = lfs == digest
            entry["detail"] = "LFS SHA-256 matches" if entry["ok"] else "LFS SHA-256 differs"
            rows.append(entry)
            continue
        entry["mode"] = "size"
        entry["ok"] = True
        entry["detail"] = "non-LFS size matches"
        if download_small and asset.get("size", 0) <= SMALL_DOWNLOAD_LIMIT:
            hf_url = "https://huggingface.co/%s/resolve/main/%s" % (repo, hf_name)
            try:
                hf_digest = hashlib.sha256(_bytes(hf_url)).hexdigest()
                gh_digest = hashlib.sha256(_bytes(asset["url"])).hexdigest()
                entry["mode"] = "sha256"
                entry["sha256"] = {"hf": hf_digest, "github": gh_digest}
                entry["ok"] = hf_digest == gh_digest
                entry["detail"] = "SHA-256 matches" if entry["ok"] else "SHA-256 differs"
            except (OSError, urllib.error.URLError) as exc:
                entry["detail"] = "size matches; content check unavailable: %s" % exc
        rows.append(entry)
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=HF_REPO)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--no-download", action="store_true")
    args = parser.parse_args(argv)
    try:
        release, assets = mirrored_release()
        tree = hf_tree(args.repo)
        rows = compare(release, assets, tree, repo=args.repo,
                       download_small=not args.no_download)
    except (OSError, urllib.error.URLError, ValueError) as exc:
        print("model sync check failed: %s" % exc, file=sys.stderr)
        return 2
    ok = all(row["ok"] for row in rows)
    report = {
        "ok": ok,
        "repo": args.repo,
        "release": release.get("tag_name"),
        "release_created_at": release.get("created_at"),
        "files": rows,
    }
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print("MODEL SYNC: %s -> %s" % (args.repo, release.get("tag_name")))
        for row in rows:
            print("  %-6s %s -> %s [%s]" % (
                "PASS" if row["ok"] else "FAIL",
                row["hf"], row["github"], row["mode"],
            ))
            if not row["ok"]:
                print("         " + row.get("detail", ""))
        print("  " + ("all mapped model files match" if ok else "model files differ"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
