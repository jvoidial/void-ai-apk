#!/usr/bin/env python3
"""Regenerate the derived parts of the VOIDASI System Space from the package.

    python3 scripts/build_system_space.py
    python3 scripts/build_system_space.py --check

The Space renders canonical data from `python-src/voidai`. The modes and the
counts in `system.json` are derived, so they are rebuilt here instead of being
edited by hand. Prose sections (systems, engines, assets, own_model, upgrades,
boundaries) are left alone: they need human input.

--check exits 1 when the Space has drifted from the package.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import __version__, geometry, metrics, phb  # noqa: E402

SPACE = ROOT / "hf-spaces" / "voidasi-system"
DATA = SPACE / "system.json"
MODE_COUNT = re.compile(r"\b(\d+)( PHB)? modes\b")


def derived() -> dict:
    modes = [
        {
            "id": mode,
            "instruction": phb.MODES[mode],
            "circuits": list(phb.MODE_CIRCUITS.get(mode, ())),
            "aliases": sorted(alias for alias, target in phb.MODE_ALIASES.items() if target == mode),
        }
        for mode in phb.MODES
    ]
    return {
        "version": __version__,
        "modes": modes,
        "counts": {
            "modes": len(phb.MODES),
            "layers": len(phb.LAYERS),
            "circuits": len(phb.CIRCUITS),
            "geometries": len(geometry.GEOMETRIES),
            "metric_keys": len(metrics.KEYS),
        },
    }


def apply(data: dict, fresh: dict) -> list[str]:
    """Copy the derived values in and report what changed."""
    changes = []
    if data.get("version") != fresh["version"]:
        changes.append("version %s -> %s" % (data.get("version"), fresh["version"]))
        data["version"] = fresh["version"]
    if data.get("modes") != fresh["modes"]:
        data["modes"] = fresh["modes"]
        changes.append("modes")
    counts = data.setdefault("counts", {})
    for key, value in fresh["counts"].items():
        if counts.get(key) != value:
            changes.append("counts.%s %s -> %s" % (key, counts.get(key), value))
            counts[key] = value
    return changes


def retitle(text: str, count: int) -> str:
    return MODE_COUNT.sub(lambda match: "%d%s modes" % (count, match.group(2) or ""), text)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Rebuild the derived System Space data.")
    parser.add_argument("--check", action="store_true",
                        help="report drift and exit 1 instead of writing")
    args = parser.parse_args(argv)

    data = json.loads(DATA.read_text(encoding="utf-8"))
    fresh = derived()
    count = fresh["counts"]["modes"]

    stale_counts, stale_text = [], []
    for name in ("README.md", "index.html"):
        path = SPACE / name
        text = path.read_text(encoding="utf-8")
        fixed = retitle(text, count)
        if fixed != text:
            stale_counts.append(name)
            if not args.check:
                path.write_text(fixed, encoding="utf-8")

    if args.check:
        changes = apply(json.loads(json.dumps(data)), fresh)
        problems = []
        if any(item == "modes" or item.startswith("counts.") or item.startswith("version ")
               for item in changes):
            problems.append("system.json: " + ", ".join(changes))
        if stale_counts:
            problems.append("mode count in " + ", ".join(stale_counts))
        if problems:
            print("SYSTEM SPACE: drift")
            for problem in problems:
                print("  " + problem)
            return 1
        print("SYSTEM SPACE: %d modes, counts match the package" % count)
        return 0

    changes = apply(data, fresh)
    DATA.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print("SYSTEM SPACE: %d modes" % count)
    for change in changes:
        print("  system.json: " + change)
    for name in stale_counts:
        print("  %s: mode count now %d" % (name, count))
    if not changes and not stale_counts:
        print("  already current")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
