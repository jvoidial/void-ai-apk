#!/usr/bin/env python3
"""Extract release notes from CHANGELOG.md for a release tag or version."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADING = re.compile(r"^##\s+v?([0-9][^\s]*)\b.*$", re.M)
SEPARATOR = re.compile(r"^---\s*$", re.M)


def extract(version: str, root: Path = ROOT) -> str:
    """Return the CHANGELOG body for a version, without the heading or rule."""
    wanted = version.lstrip("v")
    text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        match = HEADING.match(line)
        if match and match.group(1).lstrip("v") == wanted:
            start = index
            break
    if start is None:
        return ""
    end = len(lines)
    for index in range(start + 1, len(lines)):
        if SEPARATOR.match(lines[index]) or HEADING.match(lines[index]):
            end = index
            break
    return "\n".join(lines[start + 1:end]).strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--out", default="")
    parser.add_argument("--require", action="store_true")
    args = parser.parse_args(argv)
    body = extract(args.version, Path(args.root).resolve())
    if not body:
        if args.require:
            print(
                "error: no CHANGELOG.md section for v%s" % args.version.lstrip("v"),
                file=sys.stderr,
            )
            return 1
        body = "See CHANGELOG.md for the changes in this release."
    if args.out:
        Path(args.out).write_text(body + "\n", encoding="utf-8")
    else:
        print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
