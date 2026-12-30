#!/usr/bin/env python3
"""Assemble the v2 training set from the reviewed curriculum and the licensed corpus.

Deduplicates by question, splits with a fixed seed, drops any validation row that
shares an 8-gram with training, then validates the result under strict facet rules.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import contamination, facets  # noqa: E402

DEFAULT_SOURCES = [
    "training/data/curriculum-extension.jsonl",
    "training/data/public-corpus.jsonl",
    "training/data/seed/train.jsonl",
    "training/data/seed/val.jsonl",
]


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()


def question_of(row: dict) -> str:
    for message in row.get("messages", []):
        if message.get("role") == "user":
            return message.get("content", "")
    return ""


def load(paths: list[str], required: bool = False) -> list[dict]:
    rows: list[dict] = []
    for raw in paths:
        path = Path(raw)
        if not path.is_absolute():
            path = ROOT / path
        if not path.exists():
            if required:
                raise SystemExit("error: missing source: %s" % path)
            print("skip (missing default source): %s" % path, file=sys.stderr)
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    return rows


def dedupe(rows: list[dict]) -> tuple[list[dict], int]:
    seen: set[str] = set()
    kept: list[dict] = []
    for row in rows:
        key = normalize(question_of(row))
        if not key or key in seen:
            continue
        seen.add(key)
        kept.append(row)
    return kept, len(rows) - len(kept)


def split(rows: list[dict], seed: int = 7, val_fraction: float = 0.05,
          min_val: int = 20) -> tuple[list[dict], list[dict]]:
    shuffled = list(rows)
    random.Random(seed).shuffle(shuffled)
    val_size = max(min_val, int(len(shuffled) * val_fraction))
    val_size = min(val_size, max(1, len(shuffled) // 5))
    return shuffled[val_size:], shuffled[:val_size]


def split_three(rows: list[dict], seed: int = 7, val_fraction: float = 0.05,
                test_fraction: float = 0.05, min_val: int = 20,
                min_test: int = 17) -> tuple[list[dict], list[dict], list[dict]]:
    """Train, validation and test, drawn once so no row lands in two splits."""
    shuffled = list(rows)
    random.Random(seed).shuffle(shuffled)
    cap = max(1, len(shuffled) // 5)
    test_size = min(max(min_test, int(len(shuffled) * test_fraction)), cap)
    val_size = min(max(min_val, int(len(shuffled) * val_fraction)), cap)
    return (shuffled[test_size + val_size:], shuffled[test_size:test_size + val_size],
            shuffled[:test_size])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", action="append", default=[], help="JSONL input, repeatable")
    parser.add_argument("--out-dir", default="training/data/v2")
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args(argv)

    paths = args.source or DEFAULT_SOURCES
    rows = load(paths, required=bool(args.source))
    print("loaded: %d rows from %d sources" % (len(rows), len(paths)))
    if not rows:
        raise SystemExit(
            "error: no rows loaded. Pass --source for each input, or generate the "
            "default sources first with scripts/rebuild_curriculum.sh"
        )

    rows, dropped_dupes = dedupe(rows)
    print("after dedupe: %d rows (%d duplicates removed)" % (len(rows), dropped_dupes))

    train_rows, val_rows, test_rows = split_three(rows, seed=args.seed)
    before = len(val_rows) + len(test_rows)
    for name in ("validation", "test"):
        held = val_rows if name == "validation" else test_rows
        hits = contamination.find_overlaps(train_rows, held)
        if hits:
            bad = {hit["val_index"] for hit in hits}
            held = [row for i, row in enumerate(held) if i not in bad]
            if name == "validation":
                val_rows = held
            else:
                test_rows = held
    print("validation: %d rows, test: %d rows (%d dropped as contaminated)" % (
        len(val_rows), len(test_rows), before - len(val_rows) - len(test_rows)))

    out = Path(args.out_dir)
    if not out.is_absolute():
        out = ROOT / out
    out.mkdir(parents=True, exist_ok=True)
    for name, data in (("train.jsonl", train_rows), ("val.jsonl", val_rows),
                       ("test.jsonl", test_rows)):
        target = out / name
        with target.open("w", encoding="utf-8") as handle:
            for row in data:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    for name in ("train.jsonl", "val.jsonl", "test.jsonl"):
        report = facets.validate_dataset(str(out / name), strict=True)
        status = "ok" if report["ok"] else "FAILED"
        print("%-10s %4d rows  strict=%s" % (name, report["records"], status))
        if not report["ok"]:
            for error in report["errors"][:5]:
                print("   ", error)
            return 1

    licences: dict[str, int] = {}
    for row in train_rows + val_rows + test_rows:
        key = (row.get("provenance") or {}).get("license", "none")
        licences[key] = licences.get(key, 0) + 1
    print("licences: " + ", ".join("%s=%d" % item for item in sorted(licences.items())))
    print("written to %s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
