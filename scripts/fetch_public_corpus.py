#!/usr/bin/env python3
"""Fetch a licensed public corpus and turn it into curriculum rows.

Only sources whose licence is on the repository allowlist are accepted here.
Wikipedia text is CC BY-SA 4.0, which ``voidai.facets.ALLOWED_LICENSES`` already
permits, and every row records the article URL, the licence, and the retrieval
date so attribution travels with the data.

This does not scrape arbitrary sites and does not touch closed-model outputs.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

USER_AGENT = "VOIDASI-curriculum-builder/1.0 (https://github.com/jvoidial/void-ai-apk)"

SOURCES = {
    "wikipedia": {
        "license": "cc-by-sa-4.0",
        "endpoint": "https://en.wikipedia.org/api/rest_v1/page/summary/",
        "attribution": "Wikipedia contributors, CC BY-SA 4.0",
    },
}

MIN_EXTRACT_CHARS = 80


def trim_to_sentences(text: str, max_chars: int) -> str:
    text = " ".join(str(text or "").split())
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars]
    boundary = cut.rfind(". ")
    if boundary >= MIN_EXTRACT_CHARS:
        return cut[: boundary + 1]
    return cut.rstrip() + "..."


def build_row(topic: str, payload: dict, system_prompt: str, source: str, max_chars: int,
              retrieved: str | None = None) -> dict | None:
    """Turn one API payload into a curriculum row, or None if unusable."""
    if not isinstance(payload, dict):
        return None
    if payload.get("type") == "disambiguation":
        return None
    extract = payload.get("extract") or ""
    if len(" ".join(extract.split())) < MIN_EXTRACT_CHARS:
        return None

    meta = SOURCES[source]
    url = ((payload.get("content_urls") or {}).get("desktop") or {}).get("page", "")
    title = payload.get("title") or topic
    return {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": "What is %s?" % topic},
            {"role": "assistant", "content": trim_to_sentences(extract, max_chars)},
        ],
        "facet": "knowledge",
        "provenance": {
            "source": source,
            "license": meta["license"],
            "attribution": meta["attribution"],
            "url": url,
            "title": title,
            "retrieved": retrieved or dt.date.today().isoformat(),
            "closed_model_outputs": False,
        },
    }


def fetch_summary(topic: str, source: str = "wikipedia", timeout: int = 20) -> dict:
    meta = SOURCES[source]
    url = meta["endpoint"] + urllib.parse.quote(topic.replace(" ", "_"), safe="")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def read_topics(path: Path) -> list[str]:
    topics = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            topics.append(line)
    return topics


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="wikipedia", choices=sorted(SOURCES))
    parser.add_argument("--topics", default="", help="file with one topic per line")
    parser.add_argument("--topic", action="append", default=[], help="topic, repeatable")
    parser.add_argument("--limit", type=int, default=0, help="stop after N rows")
    parser.add_argument("--max-chars", type=int, default=600)
    parser.add_argument("--sleep", type=float, default=0.5, help="seconds between requests")
    parser.add_argument("--system-prompt-file", default="astra/system_prompt.txt")
    parser.add_argument("--out", default="training/data/public-corpus.jsonl")
    args = parser.parse_args(argv)

    topics = list(args.topic)
    if args.topics:
        topics.extend(read_topics(Path(args.topics)))
    if not topics:
        raise SystemExit("error: pass --topics FILE or --topic NAME")

    prompt_path = Path(args.system_prompt_file)
    if not prompt_path.is_absolute():
        prompt_path = ROOT / prompt_path
    system_prompt = prompt_path.read_text(encoding="utf-8").strip()

    rows, skipped = [], []
    for topic in topics:
        if args.limit and len(rows) >= args.limit:
            break
        try:
            payload = fetch_summary(topic, source=args.source)
        except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError) as error:
            skipped.append((topic, str(error)))
            continue
        row = build_row(topic, payload, system_prompt, args.source, args.max_chars)
        if row is None:
            skipped.append((topic, "no usable extract"))
            continue
        rows.append(row)
        time.sleep(args.sleep)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    print("%d rows written to %s" % (len(rows), out))
    if skipped:
        print("%d skipped:" % len(skipped))
        for topic, reason in skipped[:20]:
            print("  %-40s %s" % (topic, reason))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
