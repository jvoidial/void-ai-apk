#!/usr/bin/env python3
"""Fetch a bounded, provenance-tagged sample from a Hugging Face dataset.

This is a smoke-test tool, not a bulk downloader. It uses the public
datasets-server rows API so it needs no extra Python packages. For a real run,
stream the dataset with `datasets` or download Parquet shards directly.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://datasets-server.huggingface.co/rows"


def _require_http_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("corpus API URL must be absolute http(s)")
    return url


class _HttpRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _require_http_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_OPENER = urllib.request.build_opener(_HttpRedirectHandler())


def fetch_page(api: str, dataset: str, config: str, split: str, offset: int, length: int, timeout: int) -> dict:
    api = _require_http_url(api)
    query = urllib.parse.urlencode({
        "dataset": dataset,
        "config": config,
        "split": split,
        "offset": offset,
        "length": length,
    })
    request = urllib.request.Request(
        api + "?" + query,
        headers={"User-Agent": "voidai-corpus-sample/1.0"},
    )
    with _OPENER.open(request, timeout=timeout) as response:  # nosec B310 - URL validated above and in redirects
        return json.loads(response.read().decode("utf-8"))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default=API, help="rows API endpoint (default: Hugging Face)")
    parser.add_argument("--dataset", default="HuggingFaceFW/fineweb-edu")
    parser.add_argument("--config", default="sample-10BT")
    parser.add_argument("--split", default="train")
    parser.add_argument("--rows", type=int, default=100)
    parser.add_argument("--page-size", type=int, default=100)
    parser.add_argument("--out", default="training/corpus/sample.jsonl")
    parser.add_argument("--text-field", default="text")
    parser.add_argument("--max-chars", type=int, default=4000)
    parser.add_argument("--license", default="ODC-By 1.0")
    parser.add_argument("--attribution", default="")
    parser.add_argument("--timeout", type=int, default=45)
    parser.add_argument("--delay", type=float, default=0.2)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    if args.rows <= 0:
        raise SystemExit("--rows must be positive")
    page_size = max(1, min(100, args.page_size))
    attribution = args.attribution or args.dataset
    out = Path(args.out)
    manifest_path = out.with_suffix(out.suffix + ".manifest.json")

    if args.dry_run:
        print("api: " + args.api)
        print("dataset: " + args.dataset)
        print("config: " + args.config)
        print("split: " + args.split)
        print("rows: %d" % args.rows)
        print("page size: %d" % page_size)
        print("out: " + str(out))
        print("manifest: " + str(manifest_path))
        print("license: " + args.license)
        print("attribution: " + attribution)
        return 0

    out.parent.mkdir(parents=True, exist_ok=True)
    fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows_written = 0
    offset = 0
    digest = hashlib.sha256()
    total_bytes = 0

    with out.open("w", encoding="utf-8") as handle:
        while rows_written < args.rows:
            length = min(page_size, args.rows - rows_written)
            try:
                page = fetch_page(args.api, args.dataset, args.config, args.split, offset, length, args.timeout)
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", "replace")[:500]
                raise SystemExit("datasets-server HTTP %s: %s" % (exc.code, body))
            except urllib.error.URLError as exc:
                raise SystemExit("datasets-server request failed: %s" % exc)
            rows = page.get("rows") or []
            if not rows:
                break
            for item in rows:
                row = item.get("row") or {}
                text = str(row.get(args.text_field) or "").strip()
                if not text:
                    continue
                if len(text) > args.max_chars:
                    text = text[:args.max_chars] + "\n...[trimmed]"
                record = {
                    "text": text,
                    "source": args.dataset,
                    "dataset": args.dataset,
                    "config": args.config,
                    "split": args.split,
                    "row": item.get("row_idx", offset),
                    "license": args.license,
                    "attribution": attribution,
                    "fetched_at": fetched_at,
                    "sha256": sha256_text(text),
                }
                line = json.dumps(record, ensure_ascii=False) + "\n"
                handle.write(line)
                digest.update(line.encode("utf-8"))
                total_bytes += len(line.encode("utf-8"))
                rows_written += 1
                if rows_written >= args.rows:
                    break
            offset += len(rows)
            if args.delay:
                time.sleep(args.delay)

    if not rows_written:
        out.unlink(missing_ok=True)
        raise SystemExit("no rows written; check --text-field and the dataset split")

    manifest = {
        "dataset": args.dataset,
        "config": args.config,
        "split": args.split,
        "rows_requested": args.rows,
        "rows_written": rows_written,
        "text_field": args.text_field,
        "max_chars": args.max_chars,
        "license": args.license,
        "attribution": attribution,
        "fetched_at": fetched_at,
        "api": args.api,
        "output": str(out),
        "bytes": total_bytes,
        "sha256": digest.hexdigest(),
        "note": "Bounded smoke sample. Check the dataset card and subset terms before training.",
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("wrote %d rows to %s" % (rows_written, out))
    print("manifest: %s" % manifest_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
