#!/usr/bin/env python3
"""Check the signing key on every published release.

Each release from v1.8.1 on carries an ML-DSA-65 public key, a manifest, and a
detached signature over that manifest. This downloads the three files for every
release, verifies the signature, and reports which key each release was signed
with. A release that predates signing is reported as unsigned; a release with a
partial key set, or a signature that does not verify, is a failure.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

REPO = "jvoidial/void-ai-apk"
PIN = ROOT / "keys" / "release-ml-dsa-65-public.pem"
API = "https://api.github.com"
KEY_NAME = "ml-dsa-65-public.pem"
MANIFEST_NAME = "release-manifest.json"
SIG_NAME = "release-manifest.json.mldsa65.sig"
SHA_NAME = "release-manifest.sha256"


def _token() -> str:
    for name in ("GITHUB_TOKEN", "GH_TOKEN"):
        if os.environ.get(name):
            return os.environ[name]
    return ""


def _get(url: str, raw: bool = False):
    request = urllib.request.Request(url, headers={"User-Agent": "voidai-check-release-keys"})
    token = _token()
    if token:
        request.add_header("Authorization", "Bearer " + token)
    last: Exception | None = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                body = response.read()
            return body if raw else json.loads(body)
        except Exception as exc:
            last = exc
            if attempt < 2:
                time.sleep(1 + attempt)
    raise last if last else RuntimeError("download failed")


def releases(limit: int = 0) -> list[dict]:
    items: list[dict] = []
    page = 1
    while True:
        batch = _get("%s/repos/%s/releases?per_page=100&page=%d" % (API, REPO, page))
        if not batch:
            break
        items.extend(batch)
        if limit and len(items) >= limit:
            return items[:limit]
        page += 1
        if len(batch) < 100:
            break
    return items


def _download(tag: str, name: str) -> bytes:
    url = "https://github.com/%s/releases/download/%s/%s" % (REPO, tag, name)
    return _get(url, raw=True)


def version_key(tag: str) -> tuple:
    """Order v1.8.9 before v1.8.56; string order puts '9' after '56'."""
    parts = tag.lstrip("v").split(".")
    return tuple(int(part) if part.isdigit() else -1 for part in parts)


def fingerprint(pem: bytes) -> str:
    return hashlib.sha256(pem.strip()).hexdigest()[:16]


def pinned_fingerprint() -> str | None:
    if not PIN.is_file():
        return None
    return fingerprint(PIN.read_bytes())


def check(release: dict, pin: str | None = None) -> dict:
    tag = release["tag_name"]
    names = {asset["name"] for asset in release["assets"]}
    present = [name for name in (KEY_NAME, MANIFEST_NAME, SIG_NAME) if name in names]
    result = {"tag": tag, "status": "unsigned", "key": None, "notes": []}

    if not present:
        result["notes"].append("predates signing")
        return result
    if len(present) < 3:
        result["status"] = "fail"
        missing = [n for n in (KEY_NAME, MANIFEST_NAME, SIG_NAME) if n not in names]
        result["notes"].append("partial key set, missing " + ", ".join(missing))
        return result

    try:
        pem = _download(tag, KEY_NAME)
        manifest = _download(tag, MANIFEST_NAME)
        signature = _download(tag, SIG_NAME)
    except Exception as exc:
        result["status"] = "fail"
        result["notes"].append("download failed: %s" % type(exc).__name__)
        return result

    result["key"] = fingerprint(pem)

    if SHA_NAME in names:
        try:
            recorded = _download(tag, SHA_NAME).decode().split()[0]
            actual = hashlib.sha256(manifest).hexdigest()
            if recorded != actual:
                result["status"] = "fail"
                result["notes"].append("manifest digest does not match %s" % SHA_NAME)
                return result
        except Exception as exc:
            result["status"] = "fail"
            result["notes"].append("digest check failed: %s" % type(exc).__name__)
            return result

    import tempfile

    from voidai import pqc

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / MANIFEST_NAME).write_bytes(manifest)
        (root / SIG_NAME).write_bytes(signature)
        (root / KEY_NAME).write_bytes(pem)
        try:
            valid = pqc.verify_file(root / MANIFEST_NAME, root / SIG_NAME, root / KEY_NAME)
        except Exception as exc:
            result["status"] = "fail"
            result["notes"].append("verify raised %s: %s" % (type(exc).__name__, exc))
            return result

    if not valid:
        result["status"] = "fail"
        result["notes"].append("signature does not verify against the shipped key")
        return result

    if pin and result["key"] != pin:
        result["status"] = "legacy"
        result["notes"].append("signed with a per-release key, not the pinned one")
    else:
        result["status"] = "pass"
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the signing key on every release")
    parser.add_argument("--limit", type=int, default=0, help="check only the newest N releases")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    try:
        from voidai import pqc
    except ImportError:
        print("error: run with PYTHONPATH=python-src", file=sys.stderr)
        return 1
    if not pqc.status().get("available"):
        print("error: ML-DSA is unavailable; install the pqc extra", file=sys.stderr)
        return 1

    items = releases(args.limit)
    if not items:
        print("error: no releases found", file=sys.stderr)
        return 1

    pin = pinned_fingerprint()
    results = [check(release, pin) for release in items]
    # Everything at or after the first release signed with the pinned key must
    # keep using it; an older key is history, a newer one is a silent rotation.
    pinned_tags = [r["tag"] for r in results if r["status"] == "pass" and r["key"] == pin]
    baseline = min(pinned_tags, key=version_key) if pinned_tags else ""
    if baseline:
        for item in results:
            if item["status"] == "legacy" and version_key(item["tag"]) > version_key(baseline):
                item["status"] = "fail"
                item["notes"].append("newer than %s but not signed with the pinned key" % baseline)
    keys: dict[str, list[str]] = {}
    for item in results:
        if item["key"]:
            keys.setdefault(item["key"], []).append(item["tag"])

    if args.json:
        print(json.dumps({"results": results, "keys": keys}, indent=2, sort_keys=True))
    else:
        unsigned = [r for r in results if r["status"] == "unsigned"]
        legacy = [r for r in results if r["status"] == "legacy"]
        print("PIN: %s" % (pin or "none committed"))
        print("RELEASES: %d checked, %d pinned, %d legacy, %d unsigned" % (
            len(results), len([r for r in results if r["status"] == "pass"]),
            len(legacy), len(unsigned)))
        if legacy:
            print("LEGACY: %s" % ", ".join(sorted(r["tag"] for r in legacy)))
        for item in results:
            if item["status"] in ("unsigned", "legacy"):
                continue
            print("  %-24s %-5s key=%s %s" % (
                item["tag"], item["status"].upper(), item["key"], "; ".join(item["notes"])))
        print("KEYS: %d distinct" % len(keys))
        for key, tags in sorted(keys.items(), key=lambda kv: -len(kv[1])):
            print("  %s  %d releases (%s .. %s)" % (key, len(tags), tags[-1], tags[0]))
        if unsigned:
            print("UNSIGNED: %s" % ", ".join(sorted(r["tag"] for r in unsigned)))

    failed = [r for r in results if r["status"] == "fail"]
    if failed:
        print("FAILED: %s" % ", ".join(r["tag"] for r in failed), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
