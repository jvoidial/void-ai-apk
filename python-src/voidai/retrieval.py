"""Local retrieval over the knowledge, book, and curriculum indexes.

This is a deterministic context builder, not live web search, not a vector
database, and not a claim of omniscience. Every result carries its source link.
"""

from __future__ import annotations

from typing import Any

from . import books, curriculum, knowledge, knowledge_packs

VERSION = "0.1"
DEFAULT_LIMIT = 6
MAX_CONTEXT_CHARS = 4000

DISCLOSURE = (
    "Local retrieval only. Results come from the bundled knowledge index, book "
    "catalog, curriculum reference, and knowledge packs. This is not live web "
    "search and does not guarantee completeness."
)


class RetrievalError(ValueError):
    """Raised when a retrieval query is missing or malformed."""


def _knowledge(query, limit):
    result = knowledge.lookup(query, limit=limit)
    return [
        {
            "source": "knowledge",
            "id": item["id"],
            "title": item["title"],
            "summary": item["summary"],
            "url": item.get("url"),
            "domain": item.get("domain"),
            "score": item.get("score", 0),
        }
        for item in result.get("matches") or []
    ]


def _books(query, limit):
    result = books.lookup(query, limit=limit)
    return [
        {
            "source": "books",
            "id": item["id"],
            "title": item["title"],
            "summary": item["summary"],
            "url": item.get("url"),
            "domain": item.get("domain"),
            "author": item.get("author"),
            "year": item.get("year"),
            "gutenberg_search": item.get("gutenberg_search"),
            "score": item.get("score", 0),
        }
        for item in result.get("matches") or []
    ]


def _packs(query, limit):
    result = knowledge_packs.search(query, limit=limit)
    return [
        {
            "source": "packs",
            "id": item["id"],
            "title": item["title"],
            "summary": item["summary"],
            "url": item.get("url"),
            "domain": item.get("pack"),
            "pack": item.get("pack"),
            "kind": item.get("kind"),
            "license": item.get("license"),
            "status": item.get("status"),
            "boundary": item.get("boundary"),
            "score": item.get("score", 0),
        }
        for item in result.get("results") or []
    ]


def _curriculum(query, limit):
    result = curriculum.search(query)
    return [
        {
            "source": "curriculum",
            "id": item["id"],
            "title": item["title"],
            "summary": item["summary"],
            "url": None,
            "domain": item.get("subject"),
            "level": item.get("level"),
            "formulas": list(item.get("formulas") or []),
            "score": 1,
        }
        for item in (result.get("results") or [])[:limit]
    ]


def search(query, limit=DEFAULT_LIMIT) -> dict[str, Any]:
    text = str(query or "").strip()
    if not text:
        raise RetrievalError("query is required")
    size = max(1, min(20, int(limit)))
    rows = []
    for collector in (_knowledge, _books, _curriculum, _packs):
        try:
            rows.extend(collector(text, size))
        except (knowledge.KnowledgeError, books.BooksError, curriculum.CurriculumError, knowledge_packs.KnowledgePackError):
            continue
    priority = {"knowledge": 0, "books": 0, "curriculum": 0, "packs": 1}
    rows.sort(key=lambda item: (
        priority.get(item["source"], 1),
        -float(item.get("score", 0)),
        item["source"],
        item["title"],
    ))
    seen = set()
    unique = []
    for item in rows:
        key = item.get("url") or (item["source"], item["id"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
        if len(unique) >= size:
            break
    return {
        "ok": bool(unique),
        "version": VERSION,
        "query": text,
        "results": unique,
        "sources": sorted({item["source"] for item in unique}),
        "disclosure": DISCLOSURE,
    }


def context(query, limit=DEFAULT_LIMIT, max_chars=MAX_CONTEXT_CHARS) -> str:
    result = search(query, limit=limit)
    lines = [
        "LOCAL RETRIEVAL CONTEXT 0.1",
        "Query: %s" % result["query"],
        "Use these summaries as background. Cite the source link when present.",
        "",
    ]
    for index, item in enumerate(result["results"], 1):
        lines.append("%d. [%s] %s" % (index, item["source"], item["title"]))
        if item.get("author"):
            lines.append("   Author: %s (%s)" % (item["author"], item.get("year", "n/a")))
        lines.append("   %s" % item["summary"])
        if item.get("formulas"):
            lines.append("   Formulas: " + "; ".join(item["formulas"]))
        if item.get("url"):
            lines.append("   Source: %s" % item["url"])
        if item.get("gutenberg_search"):
            lines.append("   Gutenberg search: %s" % item["gutenberg_search"])
    if not result["results"]:
        lines.append("No local matches. Use the model or live research instead.")
    lines.append("")
    lines.append(DISCLOSURE)
    block = "\n".join(lines)
    if len(block) > max_chars:
        suffix = "\n...\n" + DISCLOSURE
        if len(suffix) >= max_chars:
            block = DISCLOSURE[-max_chars:] if max_chars > 0 else ""
        else:
            block = block[: max_chars - len(suffix)].rstrip() + suffix
    return block


def text(query=None, limit=DEFAULT_LIMIT) -> str:
    if not query:
        return "\n".join([
            "VOIDAI LOCAL RETRIEVAL 0.1",
            "- knowledge entries: %d" % knowledge.coverage()["entries"],
            "- books: %d" % books.coverage()["books"],
            "- curriculum topics: %d" % len(curriculum.TOPICS),
            "- knowledge-pack entries: %d" % knowledge_packs.coverage()["entries"],
            "- usage: voidai retrieve QUERY [--context] [--json]",
            "",
            DISCLOSURE,
        ])
    result = search(query, limit=limit)
    lines = [
        "VOIDAI LOCAL RETRIEVAL 0.1",
        "- query: %s" % result["query"],
        "- matches: %d" % len(result["results"]),
    ]
    for item in result["results"]:
        lines.append("- [%s] %s" % (item["source"], item["title"]))
        lines.append("  %s" % item["summary"])
        if item.get("url"):
            lines.append("  %s" % item["url"])
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)
