#!/usr/bin/env python3
"""Run every CLI command with no arguments and report what it does.

Each command lands in one of six buckets: computes, needs arguments, needs
configuration, reports a failed check, blocks (a server or a long sweep), or
raises. Only the last is a defect. Exit status is the defect count, so this can
gate a release.

    python3 scripts/compute_sweep.py --json
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def sweep(timeout: float = 60.0) -> dict:
    sys.path.insert(0, str(ROOT / "python-src"))
    from voidai import commands

    env = dict(os.environ, PYTHONPATH=str(ROOT / "python-src"))
    buckets = {name: [] for name in
               ("computes", "needs_args", "needs_config", "reported", "blocked", "defects")}
    for name in sorted(commands.COMMANDS):
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "voidai", name],
                capture_output=True, text=True, timeout=timeout, env=env,
            )
        except subprocess.TimeoutExpired:
            buckets["blocked"].append({"command": name,
                                       "why": "still running after %.0fs" % timeout})
            continue
        out = (proc.stdout or "").strip()
        err = (proc.stderr or "").strip()
        first = (out or err).splitlines()[0][:90] if (out or err) else ""
        if "Traceback" in err or "Traceback" in out:
            buckets["defects"].append({
                "command": name,
                "error": (err.splitlines()[-1][:160] if err else "traceback in stdout")})
        elif proc.returncode == 0 and out:
            buckets["computes"].append({"command": name, "first_line": first})
        elif proc.returncode == 2:
            buckets["needs_args"].append({"command": name, "message": first})
        elif proc.returncode == 3:
            buckets["needs_config"].append({"command": name, "message": first})
        elif proc.returncode == 1 and out:
            buckets["reported"].append({"command": name, "first_line": first})
        else:
            buckets["defects"].append({"command": name,
                                       "error": "exit %d: %s" % (proc.returncode, first)})
    return dict(total=len(commands.COMMANDS), **buckets)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--timeout", type=float, default=60.0)
    args = parser.parse_args(argv)
    report = sweep(timeout=args.timeout)
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print("commands: %d" % report["total"])
        for name in ("computes", "needs_args", "needs_config", "reported", "blocked", "defects"):
            print("  %-12s %d" % (name, len(report[name])))
        for item in report["blocked"]:
            print("  BLOCKED %-13s %s" % (item["command"], item["why"]))
        for item in report["defects"]:
            print("  DEFECT  %-13s %s" % (item["command"], item["error"]))
    return len(report["defects"])


if __name__ == "__main__":
    raise SystemExit(main())
