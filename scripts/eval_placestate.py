#!/usr/bin/env python3
"""Audit the deterministic symbolic place-state index."""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import placestate


def main() -> int:
    report = placestate.audit()
    print(placestate.audit_text(report))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
