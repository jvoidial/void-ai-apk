#!/usr/bin/env python3
"""Audit a JSONL SFT dataset for provenance, repetition, and answer quality.

The audit is deliberately separate from training. It catches the failures that
made the 8B merge unusable: benchmark rows dominating the mix, very short
answers, repeated n-grams, blocked provenance, and a system prompt that does not
match the model being trained.
"""

from __future__ import annotations

import argparse
import collections
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import facets  # noqa: E402


def load_rows(path: str) -> list[dict]:
    text = Path(path).read_text(encoding="utf-8")
    rows = []
    # split("\n") keeps U+2028/U+2029 inside JSON strings intact.
    for number, line in enumerate(text.split("\n"), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise SystemExit("%s:%d: invalid JSON: %s" % (path, number, exc))
    return rows


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9-]+", text.lower())


def repeated_ngram(text: str, size: int = 4, times: int = 3) -> bool:
    tokens = words(text)
    if len(tokens) < size * times:
        return False
    grams = [" ".join(tokens[i:i + size]) for i in range(len(tokens) - size + 1)]
    return collections.Counter(grams).most_common(1)[0][1] >= times


def assistant_of(row: dict) -> str:
    return "\n".join(
        message.get("content", "")
        for message in row.get("messages", [])
        if message.get("role") == "assistant"
    )


def question_of(row: dict) -> str:
    return "\n".join(
        message.get("content", "")
        for message in row.get("messages", [])
        if message.get("role") == "user"
    )


def system_of(row: dict) -> str:
    return "\n".join(
        message.get("content", "")
        for message in row.get("messages", [])
        if message.get("role") == "system"
    )


def audit(rows: list[dict], max_repeat_fraction: float = 0.02,
          max_short_fraction: float = 0.25, short_chars: int = 80) -> dict:
    lengths = [len(assistant_of(row).strip()) for row in rows]
    sources = collections.Counter()
    licenses = collections.Counter()
    labels = collections.Counter()
    errors: list[str] = []
    warnings: list[str] = []
    short = repeated = 0
    short_explained = 0

    for index, row in enumerate(rows):
        provenance = row.get("provenance") or {}
        source = provenance.get("source") or "missing"
        license_name = provenance.get("license") or "missing"
        sources[source] += 1
        licenses[license_name] += 1
        labels[row.get("facet") or "missing"] += 1
        if source in facets.BLOCKED_SOURCES:
            errors.append("row %d: blocked provenance source %s" % (index + 1, source))
        if provenance.get("closed_model_outputs") is not False:
            errors.append("row %d: closed_model_outputs is not false" % (index + 1))
        if license_name not in facets.ALLOWED_LICENSES:
            warnings.append("row %d: licence %s is not in the allowlist" % (index + 1, license_name))
        answer = assistant_of(row).strip()
        if not answer:
            errors.append("row %d: no assistant answer" % (index + 1))
        if len(answer) < short_chars:
            short += 1
            if facets.needs_explanation(question_of(row)):
                short_explained += 1
        if repeated_ngram(answer):
            repeated += 1

    total = len(rows)
    repeat_fraction = repeated / total if total else 0.0
    short_fraction = short / total if total else 0.0
    if total and repeat_fraction > max_repeat_fraction:
        errors.append("repeated 4-grams in %.1f%% of rows (limit %.1f%%)" % (
            repeat_fraction * 100, max_repeat_fraction * 100))
    explained = sum(1 for row in rows if facets.needs_explanation(question_of(row)))
    explained_fraction = short_explained / explained if explained else 0.0
    if explained and explained_fraction > max_short_fraction:
        errors.append(
            "answers under %d chars in %.1f%% of explaining rows (limit %.1f%%)" % (
                short_chars, explained_fraction * 100, max_short_fraction * 100))

    if explained:
        warnings.append(
            "explanatory questions: %d, answered under %d chars: %d (%.1f%%)" % (
                explained, short_chars, short_explained, explained_fraction * 100))

    benchmark = [name for name in sources if any(
        marker in name.lower() for marker in ("gsm8k", "mmlu", "squad", "ai2_arc", "mbpp"))]
    if benchmark:
        warnings.append("benchmark-like sources dominate or appear: %s" % ", ".join(sorted(benchmark)))

    identity = collections.Counter()
    for row in rows:
        text = system_of(row)
        if "Qwen3-8B" in text:
            identity["Qwen3-8B"] += 1
        elif "Astra" in text:
            identity["Astra"] += 1
        elif "GPT endpoint" in text:
            identity["GPT endpoint"] += 1
        else:
            identity["none"] += 1
    if len(identity) > 1:
        warnings.append("system identity is mixed: %s" % dict(identity))

    return {
        "rows": total,
        "sources": dict(sources),
        "licenses": dict(licenses),
        "facets": dict(labels),
        "assistant_chars": {
            "median": statistics.median(lengths) if lengths else 0,
            "p10": sorted(lengths)[len(lengths) // 10] if lengths else 0,
            "mean": round(statistics.mean(lengths), 1) if lengths else 0,
        },
        "short_answers": short,
        "short_fraction": round(short_fraction, 4),
        "repeated_answers": repeated,
        "repeated_fraction": round(repeat_fraction, 4),
        "identity": dict(identity),
        "errors": errors,
        "warnings": warnings,
    }


def report_text(result: dict) -> str:
    lines = [
        "VOIDASI TRAINING DATA AUDIT",
        "- rows: %d" % result["rows"],
        "- assistant chars: median %s p10 %s mean %s" % (
            result["assistant_chars"]["median"],
            result["assistant_chars"]["p10"],
            result["assistant_chars"]["mean"],
        ),
        "- short answers: %d (%.1f%%)" % (
            result["short_answers"], result["short_fraction"] * 100),
        "- repeated answers: %d (%.1f%%)" % (
            result["repeated_answers"], result["repeated_fraction"] * 100),
        "- sources: %s" % ", ".join("%s=%d" % item for item in
                                    sorted(result["sources"].items(), key=lambda item: -item[1])[:8]),
        "- identity: %s" % result["identity"],
    ]
    for warning in result["warnings"]:
        lines.append("- WARN " + warning)
    for error in result["errors"]:
        lines.append("- FAIL " + error)
    lines.append("PASS" if not result["errors"] else "FAIL")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="JSONL dataset to audit")
    parser.add_argument("--json", action="store_true", help="emit JSON")
    parser.add_argument("--max-repeat-fraction", type=float, default=0.02)
    parser.add_argument("--max-short-fraction", type=float, default=0.25)
    parser.add_argument("--short-chars", type=int, default=80)
    parser.add_argument("--strict", action="store_true",
                        help="exit non-zero when errors are present")
    args = parser.parse_args(argv)

    rows = load_rows(args.path)
    result = audit(rows, args.max_repeat_fraction, args.max_short_fraction, args.short_chars)
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(report_text(result))
    return 1 if args.strict and result["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
