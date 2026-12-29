#!/usr/bin/env python3
"""Download an SFT split as JSONL through the datasets-server rows API.

The training repositories are private to their owner, so the dataset files
themselves need credentials. The rows API is public for public dataset metadata
and is enough to rebuild a training file with its provenance:

    python3 scripts/fetch_sft_rows.py \
        --dataset VOIDASI/voidasi-coherence-curriculum --split train \
        --out training/data/train.jsonl --limit 500

Each record keeps the ``messages`` list and the ``provenance`` object the dataset
carries, and a sidecar ``<out>.manifest.json`` records the source, split, row
count, byte count and SHA-256 so a run can be reproduced and attributed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import urllib.parse
import urllib.request
from pathlib import Path

ROWS = "https://datasets-server.huggingface.co/rows"
PAGE = 100
USER_AGENT = "VOIDASI/fetch-sft (+https://github.com/jvoidial/void-ai-apk)"


def fetch_page(dataset: str, split: str, offset: int, length: int) -> dict:
    query = urllib.parse.urlencode({
        "dataset": dataset, "config": "default", "split": split,
        "offset": offset, "length": length,
    })
    request = urllib.request.Request("%s?%s" % (ROWS, query),
                                     headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read())


def to_messages(row: dict, layout: str):
    """Return a messages list for the dataset's layout, or None."""
    if layout == "instruction":
        instruction = (row.get("instruction") or "").strip()
        context = (row.get("input") or "").strip()
        answer = (row.get("output") or "").strip()
        if not instruction or not answer:
            return None
        prompt = instruction + ("\n\n" + context if context else "")
        return [{"role": "user", "content": prompt},
                {"role": "assistant", "content": answer}]
    return row.get("messages")


def collect(dataset: str, split: str, limit: int, layout: str = "messages"):
    records, offset = [], 0
    while len(records) < limit:
        page = fetch_page(dataset, split, offset, min(PAGE, limit - len(records)))
        rows = page.get("rows", [])
        if not rows:
            break
        for entry in rows:
            row = entry.get("row", {})
            messages = to_messages(row, layout)
            if not messages or not isinstance(messages, list):
                continue
            record = {"messages": messages}
            if row.get("provenance"):
                record["provenance"] = row["provenance"]
            records.append(record)
        offset += len(rows)
        if len(rows) < PAGE:
            break
    return records


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Fetch an SFT split as JSONL.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--split", default="train")
    parser.add_argument("--out", required=True)
    parser.add_argument("--limit", type=int, default=500)
    parser.add_argument("--layout", default="messages", choices=("messages", "instruction"),
                        help="messages, or instruction/input/output columns")
    args = parser.parse_args(argv)

    records = collect(args.dataset, args.split, args.limit, args.layout)
    if not records:
        raise SystemExit("no rows came back for %s/%s" % (args.dataset, args.split))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    payload = out.read_bytes()
    provenance = records[0].get("provenance", {})
    manifest = {
        "dataset": args.dataset,
        "split": args.split,
        "rows": len(records),
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "license": provenance.get("license"),
        "consent": provenance.get("consent"),
        "closed_model_outputs": provenance.get("closed_model_outputs"),
        "layout": args.layout,
        "fetched_via": ROWS,
    }
    out.with_suffix(out.suffix + ".manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
