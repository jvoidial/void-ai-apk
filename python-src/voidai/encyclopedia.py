"""Unified bounded lookup across the answer atlas and local catalogs."""

from __future__ import annotations

from typing import Any

from . import answers, coherence

VERSION = "1.0.0"

BOUNDARY = (
    "Bounded encyclopedia lookup. It joins the answer atlas, health index, "
    "discovery ledger, and local source catalog. It is not all knowledge on "
    "Earth, not a live web search, not a diagnosis, and not a treatment plan."
)


def lookup(query, limit=6) -> dict[str, Any]:
    text = str(query or "").strip()
    if not text:
        raise ValueError("query is required")
    size = max(1, min(20, int(limit)))
    data = answers.answer_map(text, limit=size)
    links = coherence.connections(text, limit=size)
    data["connections"] = links["connections"]
    data["discovery_links"] = links["discovery"]
    data["sources"] = [
        {
            "source": item.get("source"),
            "title": item.get("title"),
            "url": item.get("url"),
        }
        for item in links["connections"]
        if item.get("url")
    ]
    data["boundary"] = BOUNDARY
    return data


def text(data: dict[str, Any]) -> str:
    lines = [answers.text(data)]
    if data.get("sources"):
        lines.append("")
        lines.append("Local source links:")
        for item in data["sources"]:
            lines.append("- [%s] %s" % (item["source"], item["title"]))
            lines.append("  %s" % item["url"])
    if data.get("discovery_links"):
        lines.append("")
        lines.append("Discovery links:")
        for item in data["discovery_links"]:
            lines.append("- %s (%s)" % (item["title"], item["section"]))
    return "\n".join(lines)
