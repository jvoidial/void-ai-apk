#!/usr/bin/env python3
"""Run the full symbolic KPI calibration sweep.

Retention and freshness are the outcomes. Resonance and k_index stay diagnostic.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import calibration


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--top", type=int, default=8)
    parser.add_argument("--quick", action="store_true", help="smaller sweep for tests")
    args = parser.parse_args(argv)
    report = calibration.run(top=args.top, quick=args.quick)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
