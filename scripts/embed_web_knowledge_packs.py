#!/usr/bin/env python3
"""Embed a compact knowledge-pack index in the shared WebView UI."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "python-src" / "voidai" / "data" / "knowledge_packs.json"
UI = ROOT / "android-app" / "app" / "src" / "main" / "assets" / "index.html"
BEGIN = "<!-- BEGIN VOIDAI PACK INDEX -->"
END = "<!-- END VOIDAI PACK INDEX -->"


def compact(data_path: Path = DATA) -> list[dict[str, str]]:
    data = json.loads(data_path.read_text(encoding="utf-8"))
    rows = []
    for pack in data["packs"].values():
        pack_id = pack["id"]
        for entry in pack.get("entries") or []:
            summary = str(entry.get("summary") or "").strip()
            keywords = entry.get("keywords") or []
            if not keywords:
                keywords = [
                    str(entry.get("section") or ""),
                    str(entry.get("result_title") or ""),
                    str(entry.get("kind") or ""),
                ]
            rows.append({
                "p": pack_id,
                "k": str(entry.get("kind") or ""),
                "t": str(entry.get("title") or ""),
                "s": summary[:260],
                "u": str(entry.get("url") or ""),
                "w": " ".join(str(item) for item in keywords)[:180],
                "st": str(entry.get("status") or ""),
                "b": str(entry.get("boundary") or "")[:320],
            })
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ui", default=str(UI))
    parser.add_argument("--data", default=str(DATA))
    args = parser.parse_args(argv)
    data_path = Path(args.data)
    ui_path = Path(args.ui)
    rows = compact(data_path)
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    block = "%s\n<script id=\"voidai-pack-index\" type=\"application/json\">%s</script>\n%s" % (
        BEGIN, payload, END,
    )
    text = ui_path.read_text(encoding="utf-8")
    if BEGIN in text and END in text:
        text = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), lambda _: block, text, flags=re.S)
    else:
        marker = "<script>\n(function() {\n  'use strict';"
        if marker not in text:
            raise SystemExit("main UI script marker not found")
        text = text.replace(marker, block + "\n\n" + marker, 1)
    ui_path.write_text(text, encoding="utf-8")
    print("embedded %d entries (%d bytes) into %s" % (len(rows), len(payload), ui_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
