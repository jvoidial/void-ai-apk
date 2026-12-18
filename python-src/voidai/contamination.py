"""Train/validation contamination check by n-gram overlap.

A validation score means nothing if the validation text also appears in training.
Standard pipelines decontaminate before they trust a number; this makes that check
cheap enough to run on every build.
"""

from __future__ import annotations

import re

TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokens(text: str) -> list[str]:
    return TOKEN_RE.findall(str(text).lower())


def ngrams(text: str, n: int = 8) -> set[tuple[str, ...]]:
    words = tokens(text)
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def row_text(row: dict) -> str:
    """User and assistant turns only; the system prompt is shared by design."""
    return " ".join(
        str(message.get("content", ""))
        for message in row.get("messages", [])
        if message.get("role") != "system"
    )


def find_overlaps(train_rows: list[dict], val_rows: list[dict], n: int = 8,
                  limit: int = 20) -> list[dict]:
    index: set[tuple[str, ...]] = set()
    for row in train_rows:
        index |= ngrams(row_text(row), n)

    hits: list[dict] = []
    for position, row in enumerate(val_rows):
        shared = ngrams(row_text(row), n) & index
        if shared:
            hits.append(
                {
                    "val_index": position,
                    "shared_ngrams": len(shared),
                    "preview": " ".join(next(iter(shared)))[:80],
                }
            )
            if len(hits) >= limit:
                break
    return hits


def report(train_rows: list[dict], val_rows: list[dict], n: int = 8) -> dict:
    hits = find_overlaps(train_rows, val_rows, n=n)
    return {
        "n": n,
        "train_rows": len(train_rows),
        "val_rows": len(val_rows),
        "contaminated": len(hits),
        "clean": not hits,
        "hits": hits,
    }
