#!/usr/bin/env python3
"""Verify a VOIDAI ML-DSA-65 release manifest and every file it lists."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--signature", required=True)
    parser.add_argument("--public-key", required=True)
    parser.add_argument("--root", default=None)
    parser.add_argument(
        "--require-all",
        action="store_true",
        help="fail if the release directory contains an artifact the manifest does not list",
    )
    args = parser.parse_args(argv)
    try:
        from voidai import pqc
    except Exception as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    if not pqc.status()["available"]:
        print('error: install the PQC extra: pip install "voidai[pqc]"', file=sys.stderr)
        return 2
    try:
        data = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print("error: manifest: %s" % exc, file=sys.stderr)
        return 2
    if not isinstance(data, dict) or data.get("format") != "voidai-pq-manifest-v1":
        print("error: not a voidai-pq-manifest-v1 file", file=sys.stderr)
        return 2
    if not pqc.verify_file(args.manifest, args.signature, args.public_key):
        print("error: ML-DSA-65 signature did not verify", file=sys.stderr)
        return 1
    root = Path(args.root).resolve() if args.root else Path(args.manifest).resolve().parent
    checked = 0
    for item in data.get("files") or []:
        name = str(item.get("name") or "")
        if not name or name.startswith("/") or ".." in Path(name).parts:
            print("error: unsafe manifest path: %r" % name, file=sys.stderr)
            return 2
        path = root / name
        if not path.is_file():
            print("error: missing file: %s" % path, file=sys.stderr)
            return 1
        actual = sha256(path)
        if actual != item.get("sha256"):
            print("error: checksum mismatch: %s" % path, file=sys.stderr)
            return 1
        checked += 1
    if args.require_all:
        listed = {str(item.get("name") or "") for item in data.get("files") or []}
        metadata = {
            "release-manifest.json",
            "release-manifest.json.mldsa65.sig",
            "release-manifest.sha256",
        }
        unlisted = [
            path.relative_to(root).as_posix()
            for path in sorted(root.rglob("*"))
            if path.is_file()
            and path.relative_to(root).as_posix() not in listed
            and path.relative_to(root).as_posix() not in metadata
        ]
        if unlisted:
            print("error: manifest does not cover: %s" % ", ".join(unlisted), file=sys.stderr)
            return 1
    print("PQC manifest verified: %d files, ML-DSA-65 signature valid." % checked)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
