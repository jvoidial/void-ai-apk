#!/usr/bin/env python3
"""Benchmark the local QAOA Max-Cut simulator on small fixed graphs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import quantum  # noqa: E402

GRAPHS = {
    "triangle": [(0, 1), (1, 2), (2, 0)],
    "square": [(0, 1), (1, 2), (2, 3), (3, 0)],
    "k4": [(i, j) for i in range(4) for j in range(i + 1, 4)],
    "star4": [(0, 1), (0, 2), (0, 3)],
    "c5": [(0, 1), (1, 2), (2, 3), (3, 4), (4, 0)],
    "k5": [(i, j) for i in range(5) for j in range(i + 1, 5)],
    "c6": [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0)],
    "k33": [(i, j) for i in range(3) for j in range(3, 6)],
    "c7": [(i, (i + 1) % 7) for i in range(7)],
    "c8": [(i, (i + 1) % 8) for i in range(8)],
}


def evaluate(layers=(1, 2, 3), shots=4096):
    rows = []
    for layer in layers:
        for name, edges in GRAPHS.items():
            result = quantum.maxcut(
                edges, layers=layer, shots=shots, seed="bench:%s:%d" % (name, layer)
            )
            rows.append({
                "graph": name,
                "layers": layer,
                "best_ratio": result["approximation_ratio"],
                "expected_ratio": result["expected_ratio"],
                "most_likely_ratio": round(
                    result["most_likely_cut"] / result["optimal_cut"], 6
                ) if result["optimal_cut"] else 0.0,
                "best_count": result["best_count"],
                "most_likely_count": result["most_likely_count"],
            })
    summary = {}
    for layer in layers:
        subset = [row for row in rows if row["layers"] == layer]
        summary[str(layer)] = {
            "best": round(sum(row["best_ratio"] for row in subset) / len(subset), 6),
            "expected": round(sum(row["expected_ratio"] for row in subset) / len(subset), 6),
            "most_likely": round(sum(row["most_likely_ratio"] for row in subset) / len(subset), 6),
        }
    return {"rows": rows, "summary": summary, "shots": shots}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shots", type=int, default=4096)
    parser.add_argument("--min-best-ratio", type=float, default=0.9)
    parser.add_argument("--min-expected-ratio", type=float, default=0.4)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    data = evaluate(shots=args.shots)
    worst_best = min(row["best_ratio"] for row in data["rows"])
    worst_expected = min(row["expected_ratio"] for row in data["rows"])
    passed = worst_best >= args.min_best_ratio and worst_expected >= args.min_expected_ratio
    if args.json:
        print(json.dumps({**data, "passed": passed}, indent=2))
    else:
        print("VOIDAI QAOA BENCHMARK")
        print("- graphs: %d, layers: 1-3, shots: %d" % (len(GRAPHS), args.shots))
        for layer, summary in data["summary"].items():
            print(
                "- layer %s: best %.3f, expected %.3f, most likely %.3f"
                % (layer, summary["best"], summary["expected"], summary["most_likely"])
            )
        print("- worst best-sampled ratio: %.3f" % worst_best)
        print("- worst expected ratio: %.3f" % worst_expected)
        print("- thresholds: best >= %.2f, expected >= %.2f" % (
            args.min_best_ratio, args.min_expected_ratio,
        ))
        for row in data["rows"]:
            if row["best_ratio"] < args.min_best_ratio or row["expected_ratio"] < args.min_expected_ratio:
                print(
                    "- LOW %s layer %d: best %.3f expected %.3f most likely %.3f"
                    % (
                        row["graph"], row["layers"], row["best_ratio"],
                        row["expected_ratio"], row["most_likely_ratio"],
                    )
                )
        print("PASS" if passed else "FAIL")
        print(
            "Statevector simulation only. best-sampled ratio is not evidence of "
            "quantum advantage."
        )
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
