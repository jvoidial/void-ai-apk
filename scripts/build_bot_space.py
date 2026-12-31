#!/usr/bin/env python3
"""Keep the SDK version on the VOIDASI BOT Space in step with the package.

    python3 scripts/build_bot_space.py
    python3 scripts/build_bot_space.py --check

The landing page shows the version in a terminal transcript. That number was
hand-written and drifted three releases behind the package, so it is rewritten
here from `voidai.__version__`.

--check exits 1 when the Space has drifted from the package.
"""

from __future__ import annotations

import argparse

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import __version__  # noqa: E402

SPACE = ROOT / "hf-spaces" / "voidasi-bot"
PAGES = ("index.html", "README.md")
OLD_VERSION = re.compile(r"VOIDASI BOT \d+\.\d+\.\d+")


def retitle(text: str, version: str) -> str:
    return OLD_VERSION.sub("VOIDASI BOT " + version, text)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Rewrite the BOT Space SDK version.")
    parser.add_argument("--check", action="store_true",
                        help="report drift and exit 1 instead of writing")
    args = parser.parse_args(argv)

    stale = []
    for name in PAGES:
        path = SPACE / name
        text = path.read_text(encoding="utf-8")
        fixed = retitle(text, __version__)
        if fixed != text:
            stale.append(name)
            if not args.check:
                path.write_text(fixed, encoding="utf-8")

    if args.check:
        if stale:
            print("BOT SPACE: version drift in " + ", ".join(stale))
            return 1
        print("BOT SPACE: version %s" % __version__)
        return 0

    print("BOT SPACE: version %s" % __version__)
    for name in stale:
        print("  %s: version now %s" % (name, __version__))
    if not stale:
        print("  already current")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
