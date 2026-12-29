"""Rebuild the Space release index from a published GitHub release.

The index under hf-spaces/voidasi-bot is a derived artifact: every field except
the release metadata is copied from the release assets. Deriving it keeps the
digests honest and stops the index drifting behind the app version.
"""

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from urllib.request import Request, urlopen

INDEX = "hf-spaces/voidasi-bot/releases.json"
REPO = os.environ.get("VOIDAI_GITHUB_REPO", "jvoidial/void-ai-apk")


def api(path):
    token = os.environ.get("GITHUB_TOKEN", "") or os.environ.get("GH_TOKEN", "")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "voidai-cli"}
    if token:
        headers["Authorization"] = "Bearer %s" % token
    url = "https://api.github.com/repos/%s%s" % (REPO, path)
    with urlopen(Request(url, headers=headers), timeout=60) as response:
        return json.loads(response.read())


def asset_map(release):
    return {
        asset["name"]: {
            "content_type": asset.get("content_type") or "application/octet-stream",
            "digest": asset.get("digest") or "",
            "download_count": asset.get("download_count", 0),
            "name": asset["name"],
            "size": asset["size"],
            "url": asset["browser_download_url"],
        }
        for asset in release["assets"]
    }


PIN = "keys/release-ml-dsa-65-public.pem"


def pinned_fingerprint():
    try:
        with open(PIN, "rb") as handle:
            return hashlib.sha256(handle.read().strip()).hexdigest()
    except OSError:
        return ""


def signing_key(available, tag):
    """Fingerprint the release's ML-DSA-65 key so the index carries it."""
    asset = available.get("ml-dsa-65-public.pem")
    if not asset:
        return None
    with urlopen(Request(asset["url"], headers={"User-Agent": "voidai-cli"}), timeout=60) as response:
        pem = response.read()
    digest = hashlib.sha256(pem.strip()).hexdigest()
    pin = pinned_fingerprint()
    return {
        "algorithm": "ML-DSA-65",
        "fingerprint": digest[:16],
        "sha256": digest,
        "trust": "pinned" if pin and digest == pin else "self-signed",
        "url": asset["url"],
    }


def write_sidecar(index_path, entry):
    """Mirror an entry into releases/<tag>.json, which the Space serves per version."""
    folder = os.path.join(os.path.dirname(index_path), "releases")
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(folder, "%s.json" % entry["tag"])
    with open(target, "w", encoding="utf-8") as handle:
        json.dump(entry, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return target


APP_TAG = re.compile(r"^v\d+\.\d+\.\d+$")
KEY_ASSET = "ml-dsa-65-public.pem"


def entry_from_release(release, template):
    """Build an index entry from a release's own assets, with no template renaming."""
    tag = release["tag_name"]
    version = tag.lstrip("v")
    available = asset_map(release)
    assets = [available[name] for name in sorted(available)]
    return {
        "assets": assets,
        "body": release.get("body") or "",
        "bot_assets": [a for a in assets if "BOT" in a["name"].upper()],
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "gpt_assets": [
            a for a in assets if a["name"].startswith(
                ("voidai-astra", "voidai-gpt", "voidai-models-demo", "voidasi-gpt"))
        ],
        "name": "VOIDAI %s" % version,
        "published_at": release.get("published_at") or "",
        "repositories": template["repositories"],
        "schema": template.get("schema", 1),
        "signing_key": signing_key(available, tag),
        "tag": tag,
        "url": "https://github.com/%s/releases/tag/%s" % (REPO, tag),
        "version": version,
    }


def version_key(text):
    return tuple(int(part) for part in re.findall(r"\d+", text))


def backfill(index, token=""):
    """Add one entry per signed app release the index does not list yet."""
    listed = {entry["tag"] for entry in index["releases"]}
    template = index["releases"][0]
    added, skipped = [], {"listed": 0, "unsigned": 0, "lane": 0}
    page = 1
    while True:
        rows = api("/releases?per_page=100&page=%d" % page)
        if not rows:
            break
        for release in rows:
            tag = release.get("tag_name", "")
            if release.get("draft") or not APP_TAG.match(tag):
                skipped["lane"] += 1
                continue
            if tag in listed:
                skipped["listed"] += 1
                continue
            names = {asset["name"] for asset in release.get("assets") or []}
            if KEY_ASSET not in names:
                skipped["unsigned"] += 1
            added.append(entry_from_release(release, template))
        if len(rows) < 100:
            break
        page += 1
    index["releases"] = sorted(
        index["releases"] + added, key=lambda entry: entry["published_at"], reverse=True)
    if index["releases"]:
        index["latest"] = max(index["releases"], key=lambda entry: version_key(entry["version"]))["tag"]
        index["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return added, skipped


FULL_ENTRIES = 12


def finish(index, index_path):
    """Cap the inline entry list and list every sidecar version beside it."""
    index["releases"] = sorted(
        index["releases"], key=lambda entry: entry["published_at"], reverse=True)[:FULL_ENTRIES]
    folder = os.path.join(os.path.dirname(index_path), "releases")
    versions = []
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".json"):
            continue
        with open(os.path.join(folder, name), encoding="utf-8") as handle:
            entry = json.load(handle)
        if not entry.get("tag"):
            continue
        key = entry.get("signing_key") or {}
        versions.append({
            "tag": entry["tag"],
            "version": entry.get("version", ""),
            "published_at": entry.get("published_at", ""),
            "trust": key.get("trust", "none"),
            "url": entry.get("url", ""),
            "sidecar": "releases/%s" % name,
        })
    versions.sort(key=lambda item: (version_key(item["version"]), item["published_at"]),
                  reverse=True)
    index["versions"] = versions
    if versions:
        index["latest"] = max(versions, key=lambda item: version_key(item["version"]))["tag"]
    index["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with open(index_path, "w", encoding="utf-8") as handle:
        json.dump(index, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return versions


def rename(name, old_version, new_version, old_sdk, new_sdk):
    out = name.replace(old_version, new_version).replace(old_sdk, new_sdk)
    if new_version >= "1.8.63":
        out = out.replace("VOID-AI-BOT-%s-terminal.apk" % new_version,
                          "VOID-ASI-BOT-%s-terminal.apk" % new_version)
    return out


def main(argv=None):
    global REPO
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", help="Tag to publish into the index, e.g. v1.8.58")
    parser.add_argument("--refresh", action="store_true", help="Rebuild the current tag in place")
    parser.add_argument("--index", default=INDEX)
    parser.add_argument("--repo", default=REPO)
    parser.add_argument("--backfill", action="store_true",
                        help="Add an entry for every signed app release the index omits")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    if not args.backfill and not args.tag:
        parser.error("pass --tag to publish a release, or --backfill to list every signed one")

    REPO = args.repo

    with open(args.index, encoding="utf-8") as handle:
        index = json.load(handle)

    if args.backfill:
        added, skipped = backfill(index)
        print("added:      %d" % len(added))
        print("skipped:    %d already listed, %d lane or draft" % (
            skipped["listed"], skipped["lane"]))
        print("unsigned:   %d of the additions carry no ML-DSA-65 key" % skipped["unsigned"])
        if args.dry_run:
            print("dry run; %s not written" % args.index)
            return 0
        for item in added:
            write_sidecar(args.index, item)
        versions = finish(index, args.index)
        print("wrote %s and %d sidecars (%d versions listed)" % (
            args.index, len(added), len(versions)))
        return 0

    new_tag = args.tag
    new_version = new_tag.lstrip("v")

    if index["releases"] and index["releases"][0]["tag"] == new_tag and not args.refresh:
        write_sidecar(args.index, index["releases"][0])
        print("index already lists %s" % new_tag)
        return 0

    template = index["releases"][0]
    same_tag = template["tag"] == new_tag
    old_tag = template["tag"]
    old_version = template["version"]
    old_sdk = next(
        (a["name"].split("-")[1] for a in template["assets"] if a["name"].startswith("voidai-0.")
         and a["name"].endswith(".whl")),
        "0.0.0",
    )

    release = api("/releases/tags/%s" % new_tag)
    available = asset_map(release)
    with open("pyproject.toml", encoding="utf-8") as handle:
        new_sdk = next(
            line.split('"')[1] for line in handle if line.startswith("version")
        )

    def remap(entries, label):
        out = []
        for entry in entries:
            name = entry["name"] if same_tag else rename(
                entry["name"], old_version, new_version, old_sdk, new_sdk
            )
            if name not in available:
                if same_tag:
                    continue
                print("skipping asset absent from the new release: %s" % name)
                continue
            out.append(available[name])
        return out

    def extras(entries, predicate):
        seen = {entry["name"] for entry in entries}
        return [available[name] for name in sorted(available) if name not in seen and predicate(name)]

    entry = dict(template)
    entry["assets"] = remap(template["assets"], "assets")
    entry["bot_assets"] = remap(template["bot_assets"], "bot_assets")
    entry["gpt_assets"] = remap(template["gpt_assets"], "gpt_assets")
    entry["assets"] += extras(entry["assets"], lambda name: True)
    entry["bot_assets"] += extras(entry["bot_assets"], lambda name: "BOT" in name.upper())
    entry["gpt_assets"] += extras(
        entry["gpt_assets"],
        lambda name: name.startswith(("voidai-astra", "voidai-gpt", "voidai-models-demo", "voidasi-gpt")),
    )
    entry["tag"] = new_tag
    entry["version"] = new_version
    entry["name"] = template["name"] if same_tag else template["name"].replace(old_version, new_version)
    entry["url"] = "https://github.com/%s/releases/tag/%s" % (REPO, new_tag)
    entry["published_at"] = release["published_at"]
    entry["generated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    entry["body"] = release.get("body") or template["body"]
    entry["signing_key"] = signing_key(available, new_tag)

    index["releases"] = [entry] + [r for r in index["releases"] if r["tag"] != new_tag]
    index["latest"] = new_tag
    index["updated_at"] = entry["generated_at"]

    print("tag:        %s" % new_tag)
    print("assets:     %d (bot %d, gpt %d)" % (
        len(entry["assets"]), len(entry["bot_assets"]), len(entry["gpt_assets"])))
    print("sdk:        %s -> %s" % (old_sdk, new_sdk))
    if args.dry_run:
        print("dry run; %s not written" % args.index)
        return 0
    index["latest"] = new_tag
    write_sidecar(args.index, entry)
    finish(index, args.index)
    print("wrote %s" % args.index)
    return 0


if __name__ == "__main__":
    sys.exit(main())
