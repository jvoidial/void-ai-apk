#!/usr/bin/env python3
"""Install one Supabase publishable key in every file that carries a copy.

    python3 scripts/sync_supabase_key.py --check
    python3 scripts/sync_supabase_key.py --key sb_publishable_...

Rotating the key in the dashboard does not reach the tree; the app, the iOS
client, the three Android flavours and the SDK each hold their own copy. This
writes them together so a rotation cannot land in half of them.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COPIES = (
    "python-src/voidai/config.py",
    "android-app/app/src/main/assets/index.html",
    "android-app/app/build.gradle",
    "android-app/voidasi-app/build.gradle",
    "android-app/bot-app/build.gradle",
    "ios-app/VOIDAI/AuthManager.swift",
)
PUBLISHABLE = re.compile(r"sb_publishable_[A-Za-z0-9_-]{16,}")
VALID = re.compile(r"^sb_publishable_[A-Za-z0-9_-]{16,}$")


def stored_key(path: Path) -> str:
    found = PUBLISHABLE.findall(path.read_text(encoding="utf-8"))
    if len(found) != 1:
        raise SystemExit("%s holds %d publishable keys, expected 1" % (path, len(found)))
    return found[0]


def install(key: str) -> list[str]:
    if not VALID.match(key):
        raise SystemExit("not a publishable key: %r" % key[:24])
    changed = []
    for name in COPIES:
        path = ROOT / name
        text = path.read_text(encoding="utf-8")
        path.write_text(PUBLISHABLE.sub(key, text, count=1), encoding="utf-8")
        changed.append(name)
    return changed


def check() -> int:
    pairs = [(name, stored_key(ROOT / name)) for name in COPIES]
    for name, key in pairs:
        print("  %-46s %s…" % (name, key[:22]))
    distinct = {key for _, key in pairs}
    if len(distinct) != 1:
        print("MISMATCH: %d different keys across %d files" % (len(distinct), len(pairs)))
        return 1
    print("one key in all %d files" % len(pairs))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Keep one Supabase key everywhere.")
    parser.add_argument("--key", default=os.environ.get("SUPABASE_ANON_KEY", ""))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    if args.check or not args.key:
        return check()
    for name in install(args.key):
        print("wrote", name)
    return check()


if __name__ == "__main__":
    sys.exit(main())
