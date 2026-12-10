#!/usr/bin/env python3
"""Evaluate local knowledge and retrieval ranking against fixed queries."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import knowledge, retrieval  # noqa: E402

CASES = (
    ("What is the scientific method?", "science-method"),
    ("How does photosynthesis work?", "biology-photosynthesis"),
    ("What is DNA?", "biology-dna"),
    ("How does evolution work?", "biology-evolution"),
    ("What is a cell?", "biology-cell"),
    ("How does the immune system work?", "biology-immune"),
    ("What is homeostasis?", "biology-homeostasis"),
    ("What is ecology?", "biology-ecology"),
    ("What is climate?", "geography-climate"),
    ("What causes earthquakes?", "geography-plate-tectonics"),
    ("What is the water cycle?", "geography-water-cycle"),
    ("What is Earth's atmosphere?", "geography-atmosphere"),
    ("What is latitude and longitude?", "geography-latitude-longitude"),
    ("What causes seasons?", "geography-seasons"),
    ("What is a map projection?", "geography-map-projection"),
    ("What is Euclidean geometry?", "geometry-euclidean"),
    ("What is the Pythagorean theorem?", "geometry-pythagorean"),
    ("What is a circle?", "geometry-circle"),
    ("What is a Platonic solid?", "geometry-platonic"),
    ("What is topology?", "geometry-topology"),
    ("What is a fractal?", "geometry-fractal"),
    ("What is the golden ratio?", "geometry-golden-ratio"),
    ("What is non-Euclidean geometry?", "geometry-non-euclidean"),
    ("What is probability?", "mathematics-probability"),
    ("What is statistics?", "mathematics-statistics"),
    ("What is linear algebra?", "mathematics-linear-algebra"),
    ("What is calculus?", "mathematics-calculus"),
    ("What is a mathematical proof?", "mathematics-proof"),
    ("How do I make a forecast?", "prediction-forecasting"),
    ("What is scenario planning?", "prediction-scenario"),
    ("What is a black swan?", "prediction-black-swan"),
    ("What is superforecasting?", "prediction-superforecasting"),
    ("Is stage magic real?", "magic-illusion"),
    ("What is a black hole?", "astronomy-black-hole"),
    ("What is the solar system?", "astronomy-solar-system"),
    ("What is gravity?", "physics-gravity"),
    ("What is quantum mechanics?", "physics-quantum"),
    ("What is relativity?", "physics-relativity"),
    ("What is thermodynamics?", "physics-thermodynamics"),
    ("What is energy?", "physics-energy"),
    ("What is electricity?", "physics-electricity"),
    ("What is magnetism?", "physics-magnetism"),
    ("What is an atom?", "chemistry-atom"),
    ("What is a chemical bond?", "chemistry-bond"),
)


def _ids(result):
    return [item["id"] for item in result.get("matches") or result.get("results") or []]


def evaluate(min_top1=0.85, min_top3=0.95):
    rows = []
    top1 = top3 = retrieval_top3 = 0
    reciprocal = 0.0
    for query, expected in CASES:
        knowledge_ids = _ids(knowledge.lookup(query, limit=3))
        retrieval_ids = _ids(retrieval.search(query, limit=3))
        hit1 = bool(knowledge_ids) and knowledge_ids[0] == expected
        hit3 = expected in knowledge_ids
        hit_retrieval = expected in retrieval_ids
        top1 += int(hit1)
        top3 += int(hit3)
        retrieval_top3 += int(hit_retrieval)
        if expected in knowledge_ids:
            reciprocal += 1.0 / (knowledge_ids.index(expected) + 1)
        rows.append({
            "query": query,
            "expected": expected,
            "knowledge_top3": knowledge_ids,
            "retrieval_top3": retrieval_ids,
            "top1": hit1,
            "top3": hit3,
            "retrieval_top3_hit": hit_retrieval,
        })
    total = len(CASES)
    metrics = {
        "cases": total,
        "top1": top1 / total,
        "top3": top3 / total,
        "retrieval_top3": retrieval_top3 / total,
        "mrr": reciprocal / total,
        "min_top1": min_top1,
        "min_top3": min_top3,
        "passed": top1 / total >= min_top1 and top3 / total >= min_top3 and retrieval_top3 / total >= min_top3,
        "misses": [
            row for row in rows
            if not row["top1"] or not row["top3"] or not row["retrieval_top3_hit"]
        ],
    }
    return metrics


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--min-top1", type=float, default=0.85)
    parser.add_argument("--min-top3", type=float, default=0.95)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    metrics = evaluate(args.min_top1, args.min_top3)
    if args.json:
        print(json.dumps(metrics, indent=2))
    else:
        print("VOIDAI RETRIEVAL RANK EVALUATION")
        print("- cases: %d" % metrics["cases"])
        print("- knowledge top1: %.3f" % metrics["top1"])
        print("- knowledge top3: %.3f" % metrics["top3"])
        print("- retrieval top3: %.3f" % metrics["retrieval_top3"])
        print("- MRR: %.3f" % metrics["mrr"])
        print("- thresholds: top1 >= %.2f, top3 >= %.2f" % (args.min_top1, args.min_top3))
        for row in metrics["misses"]:
            print("- MISS %s" % row["query"])
            print("  expected: %s" % row["expected"])
            print("  knowledge: %s" % ", ".join(row["knowledge_top3"]))
            print("  retrieval: %s" % ", ".join(row["retrieval_top3"]))
        print("PASS" if metrics["passed"] else "FAIL")
    return 0 if metrics["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
