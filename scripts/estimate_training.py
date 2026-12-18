#!/usr/bin/env python3
"""Print compute, wall-clock, and cost estimates for a training run.

The math lives in voidai.compute_estimate so the CLI and this script cannot drift.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai.compute_estimate import (  # noqa: E402
    GPUS,
    PRICES,
    chinchilla_tokens,
    cost_usd,
    estimate,
    gpu_hours,
    training_flops,
)

SCENARIOS = [
    ("0.6B, 12B tokens", 0.6e9, 12e9, "rtx4090", 1),
    ("0.6B, 12B tokens", 0.6e9, 12e9, "a100", 8),
    ("0.6B, 12B tokens", 0.6e9, 12e9, "h100", 8),
    ("0.6B, 120B tokens (10x)", 0.6e9, 120e9, "h100", 8),
    ("8B, 160B tokens", 8e9, 160e9, "h100", 64),
    ("8B, 160B tokens", 8e9, 160e9, "h100", 128),
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--params", type=float, default=0.0, help="parameters, e.g. 0.6e9")
    parser.add_argument("--tokens", type=float, default=0.0, help="training tokens")
    parser.add_argument("--gpu", default="a100", choices=sorted(GPUS))
    parser.add_argument("--count", type=int, default=8)
    parser.add_argument("--mfu", type=float, default=0.40)
    parser.add_argument("--price", type=float, default=None, help="USD per GPU-hour")
    parser.add_argument("--table", action="store_true", help="print the standard scenarios")
    args = parser.parse_args(argv)

    if args.params and args.tokens:
        row = estimate(args.params, args.tokens, args.gpu, args.count, args.mfu, args.price)
        print("params: %.2fB  tokens: %.1fB" % (row["params"] / 1e9, row["tokens"] / 1e9))
        print("compute: %.2e FLOPs" % row["flops"])
        print("GPU-hours: %.1f  wall clock: %.1f h (%.2f days)" % (
            row["gpu_hours"], row["wall_clock_hours"], row["wall_clock_days"]))
        print("cost: $%.0f at %d x %s" % (row["cost_usd"], row["count"], row["gpu"]))
        print("chinchilla-optimal tokens: %.1fB" % (chinchilla_tokens(row["params"]) / 1e9))
        return 0

    print("%-26s %-8s %4s %10s %9s %9s" % ("scenario", "gpu", "n", "GPU-hours", "days", "cost"))
    for label, params, tokens, gpu, count in SCENARIOS:
        row = estimate(params, tokens, gpu, count)
        print("%-26s %-8s %4d %10.1f %9.2f %9s" % (
            label, gpu, count, row["gpu_hours"], row["wall_clock_days"],
            "$%.0f" % row["cost_usd"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
