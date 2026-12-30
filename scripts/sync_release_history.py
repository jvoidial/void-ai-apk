#!/usr/bin/env python3
"""Build a small, complete index of published GitHub releases for the HF Space.

The main ``releases.json`` entry is the signed, asset-complete current release.
This history keeps every published tag discoverable without copying every asset
record, so the Space can link all releases while binaries remain on GitHub.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

REPO = os.environ.get("VOIDAI_GITHUB_REPO", "jvoidial/void-ai-apk")
APP_TAG = re.compile(r"^v\d+\.\d+\.\d+$")
DEFAULT_OUT = "hf-spaces/voidasi-bot/releases-history.json"


def api(path, token=""):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "voidai-release-history"}
    if token:
        headers["Authorization"] = "Bearer %s" % token
    with urlopen(Request("https://api.github.com/repos/%s%s" % (REPO, path), headers=headers),
                 timeout=60) as response:
        return json.loads(response.read())


def build(token="", repo=REPO):
    releases = []
    page = 1
    while True:
        rows = api("/releases?per_page=100&page=%d" % page, token=token)
        if not rows:
            break
        for release in rows:
            if release.get("draft"):
                continue
            releases.append({
                "tag": release["tag_name"],
                "name": release.get("name") or release["tag_name"],
                "url": release.get("html_url") or "",
                "published_at": release.get("published_at") or "",
                "prerelease": bool(release.get("prerelease")),
                "assets": len(release.get("assets") or []),
            })
        if len(rows) < 100:
            break
        page += 1
    releases.sort(key=lambda item: item["published_at"], reverse=True)
    app = [item for item in releases if APP_TAG.match(item["tag"])]
    return {
        "schema": "voidai-release-history/1",
        "repository": repo,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "count": len(releases),
        "latest": app[0]["tag"] if app else "",
        "newest": releases[0]["tag"] if releases else "",
        "releases": releases,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=DEFAULT_OUT)
    parser.add_argument("--repo", default=REPO)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    data = build(os.environ.get("GITHUB_TOKEN", "") or os.environ.get("GH_TOKEN", ""), args.repo)
    print("releases: %d; latest: %s" % (data["count"], data["latest"]))
    if args.dry_run:
        return 0
    path = Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("wrote %s" % path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
