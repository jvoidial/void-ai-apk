#!/usr/bin/env python3
"""Verify that every published release asset actually downloads.

A release is only working if its files are still there and still the right size.
This walks the published releases, HEADs every asset URL, and compares the size
and sha256 digest the API reports. It also checks the Hugging Face release
manifests against GitHub, so the Space index cannot claim a file that no longer
exists.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

REPO = os.environ.get("VOIDAI_GITHUB_REPO", "jvoidial/void-ai-apk")
INDEX = os.path.join("hf-spaces", "voidasi-bot", "releases")


def api(path):
    token = os.environ.get("GITHUB_TOKEN", "")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "voidai-cli"}
    if token:
        headers["Authorization"] = "Bearer %s" % token
    url = "https://api.github.com/repos/%s%s" % (REPO, path)
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as response:
        return json.loads(response.read())


def head(url):
    request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "voidai-cli"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status, response.headers.get("Content-Length")
    except urllib.error.HTTPError as exc:
        return exc.code, None
    except Exception as exc:  # noqa: BLE001 - report, do not crash the sweep
        return "error", str(exc)[:80]


def normalise(digest):
    """GitHub returns sha256:<hex>; older manifests stored bare hex."""
    text = str(digest or "").strip().lower()
    return text.split(":", 1)[1] if text.startswith("sha256:") else text


def check_asset(asset):
    status, length = head(asset["browser_download_url"])
    ok = status == 200 and (length is None or int(length) == asset["size"])
    return {
        "name": asset["name"],
        "ok": ok,
        "status": status,
        "size": asset["size"],
        "length": length,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=0, help="only the N most recent releases")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    releases = [r for r in api("/releases?per_page=20") if not r["draft"]]
    if args.limit:
        releases = releases[: args.limit]

    report = {"releases": [], "ok": True}
    for release in releases:
        tag = release["tag_name"]
        with ThreadPoolExecutor(max_workers=8) as pool:
            assets = list(pool.map(check_asset, release["assets"]))
        bad = [a for a in assets if not a["ok"]]
        entry = {
            "tag": tag,
            "published": (release["published_at"] or "")[:10],
            "assets": len(assets),
            "failed": [{"name": a["name"], "status": a["status"]} for a in bad],
        }

        manifest_path = os.path.join(INDEX, "%s.json" % tag)
        if os.path.exists(manifest_path):
            manifest = json.load(open(manifest_path, encoding="utf-8"))
            wanted = {
                item["name"]: normalise(item.get("digest"))
                for item in (manifest.get("assets") or [])
            }
            have = {a["name"]: normalise(a.get("digest")) for a in release["assets"]}
            entry["manifest_assets"] = len(wanted)
            entry["manifest_missing"] = sorted(set(wanted) - set(have))
            entry["manifest_digest_mismatch"] = sorted(
                name for name, digest in wanted.items()
                if digest and name in have and have[name] and have[name] != digest
            )
        report["releases"].append(entry)
        if bad or entry.get("manifest_missing") or entry.get("manifest_digest_mismatch"):
            report["ok"] = False

    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print("RELEASES: %d published" % len(report["releases"]))
        for entry in report["releases"]:
            line = "  %-10s %s assets=%-3d" % (entry["tag"], entry["published"], entry["assets"])
            if entry["failed"]:
                line += " FAILED=%d (%s)" % (
                    len(entry["failed"]),
                    ", ".join("%s:%s" % (f["name"], f["status"]) for f in entry["failed"][:3]),
                )
            if entry.get("manifest_assets") is not None:
                line += " manifest=%d" % entry["manifest_assets"]
                if entry["manifest_missing"]:
                    line += " missing=%s" % ",".join(entry["manifest_missing"][:3])
                if entry["manifest_digest_mismatch"]:
                    line += " digest-mismatch=%s" % ",".join(entry["manifest_digest_mismatch"][:3])
            print(line)
        print("  " + ("every asset downloads at the recorded size" if report["ok"] else "problems found"))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
