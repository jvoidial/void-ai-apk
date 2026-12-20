#!/usr/bin/env python3
"""Smoke every registered command and a set of offline invocations.

``--help`` proves a command is importable, wired, and its parser builds. The
curated invocations below then prove the offline paths actually run. Anything
that needs a provider key or the network is left out on purpose: a smoke test
that fails without secrets teaches nothing.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import commands  # noqa: E402

INVOCATIONS = (
    ("help", []),
    ("versions", []),
    ("audit", []),
    ("xref", []),
    ("persistence", []),
    ("planet", ["status"]),
    ("spectrum", []),
    ("clock", []),
    ("pqc", ["status"]),
    ("quantum", ["bell", "--shots", "16", "--seed", "smoke"]),
    ("virtualize", ["explain"]),
    ("academics", ["protein"]),
    ("retrieve", ["test"]),
    ("understand", ["test"]),
    ("awaken", []),
    ("mindmap", []),
)


def run(args, timeout=180):
    return subprocess.run(
        [sys.executable, "-m", "voidai", *args],
        cwd=str(ROOT), capture_output=True, text=True, timeout=timeout,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-help", action="store_true", help="only run the curated invocations")
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args(argv)

    failures = []
    checked = 0

    if not args.skip_help:
        for name in sorted(commands.COMMANDS):
            checked += 1
            result = run([name, "--help"], args.timeout)
            if result.returncode != 0:
                failures.append((name + " --help", result.returncode,
                                 (result.stderr or result.stdout).strip()[:160]))

    for name, extra in INVOCATIONS:
        checked += 1
        result = run([name, *extra], args.timeout)
        if result.returncode != 0:
            failures.append(("%s %s" % (name, " ".join(extra)), result.returncode,
                             (result.stderr or result.stdout).strip()[:160]))
        elif not result.stdout.strip():
            failures.append(("%s %s" % (name, " ".join(extra)), 0, "printed nothing"))

    print("SMOKE: %d checks, %d failed" % (checked, len(failures)))
    for label, code, detail in failures:
        print("  FAIL %-28s exit=%s %s" % (label, code, detail))
    if not failures:
        print("  all commands respond and the offline paths run")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
