#!/usr/bin/env python3
"""Build an owned instruction corpus from this repository's own text.

Sources are the documentation, the release notes, the Space cards and the
module docstrings in the tree. No model output, no scraped conversation, no
third-party text: everything here was written for this project, which is what
makes it usable as training data without a licence question.

Each record is a user question derived from a heading or a module name, and an
assistant answer taken from the matching paragraph or docstring. Answers under
80 characters are dropped, because a corpus of one-line replies teaches a model
to answer in one line.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIN_ANSWER = 80
MAX_ANSWER = 1600
MAX_RECORDS = 4000

DOC_GLOBS = ("README.md", "CHANGELOG.md", "docs/*.md", "hf-spaces/*/README.md")


def _clean(text: str) -> str:
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"^\s*\|.*\|\s*$", " ", text, flags=re.M)
    text = re.sub(r"^\s*[-*+]\s+", "", text, flags=re.M)
    text = re.sub(r"[#>`*_]+", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _paragraphs(text: str):
    for block in re.split(r"\n\s*\n", text):
        cleaned = _clean(block)
        if MIN_ANSWER <= len(cleaned) <= MAX_ANSWER:
            yield cleaned


def _heading_before(text: str, index: int) -> str:
    head = text[:index]
    matches = re.findall(r"^(#{1,4})\s+(.+)$", head, flags=re.M)
    return matches[-1][1].strip() if matches else ""


def doc_records(path: Path):
    raw = path.read_text(encoding="utf-8", errors="replace")
    title = path.stem.replace("-", " ").replace("_", " ")
    for match in re.finditer(r"(?:^|\n\n)([^\n].*?)(?=\n\s*\n|\Z)", raw, flags=re.S):
        block = match.group(1)
        answer = _clean(block)
        if not MIN_ANSWER <= len(answer) <= MAX_ANSWER:
            continue
        heading = _heading_before(raw, match.start()) or title
        question = "What does the VOIDAI %s documentation say about %s?" % (
            title, heading.lower())
        yield {
            "messages": [{"role": "user", "content": question},
                         {"role": "assistant", "content": answer}],
            "source": "owned_repo_docs",
            "license": "owned",
            "facet": "documentation",
            "origin": str(path.relative_to(ROOT)),
        }


def module_records(path: Path):
    raw = path.read_text(encoding="utf-8", errors="replace")
    match = re.match(r'\s*(?:#!.*\n)?\s*(?:"""|\'\'\')(.*?)(?:"""|\'\'\')', raw, flags=re.S)
    if not match:
        return
    docstring = _clean(match.group(1))
    if len(docstring) < MIN_ANSWER:
        return
    if len(docstring) > MAX_ANSWER:
        docstring = docstring[:MAX_ANSWER].rsplit(" ", 1)[0] + "."
    name = path.stem
    yield {
        "messages": [
            {"role": "user", "content": "What is voidai.%s and what does it compute?" % name},
            {"role": "assistant", "content": docstring},
        ],
        "source": "owned_repo_code",
        "license": "owned",
        "facet": "module",
        "origin": str(path.relative_to(ROOT)),
    }


def collect(limit: int = MAX_RECORDS):
    records = []
    seen = set()

    def add(items):
        for record in items:
            answer = record["messages"][-1]["content"]
            key = hashlib.sha256(answer.encode("utf-8")).hexdigest()
            if key in seen:
                continue
            seen.add(key)
            records.append(record)
            if len(records) >= limit:
                return True
        return False

    for pattern in DOC_GLOBS:
        for path in sorted(ROOT.glob(pattern)):
            if not path.is_file():
                continue
            if add(doc_records(path)):
                return records
    for path in sorted((ROOT / "python-src" / "voidai").glob("*.py")):
        if add(module_records(path)):
            return records
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the owned instruction corpus.")
    parser.add_argument("--out", default="training/data/owned-corpus.jsonl")
    parser.add_argument("--limit", type=int, default=MAX_RECORDS)
    args = parser.parse_args()

    records = collect(args.limit)
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, sort_keys=True) + "\n")

    facets = {}
    for record in records:
        facets[record["facet"]] = facets.get(record["facet"], 0) + 1
    lengths = sorted(len(r["messages"][-1]["content"]) for r in records)
    print(json.dumps({
        "ok": True,
        "records": len(records),
        "facets": facets,
        "answer_chars": {
            "min": lengths[0] if lengths else 0,
            "median": lengths[len(lengths) // 2] if lengths else 0,
            "max": lengths[-1] if lengths else 0,
        },
        "out": str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out),
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
