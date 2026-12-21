"""Local knowledge packs for the OpenAI math and OSSU CS catalogs.

The packs contain catalog metadata and abstracts, not the full source payloads.
Every entry keeps its source URL and license. The symbolic pack is a labeled
case study, not a physical or medical claim.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).with_name("data") / "knowledge_packs.json"
VERSION = "0.1"
DEFAULT_LIMIT = 6
MAX_CONTEXT_CHARS = 4200
MAX_SUMMARY_CHARS = 700

DISCLOSURE = (
    "Local catalog retrieval only. The math, CS, science, paper, and patent packs "
    "index titles, abstracts, and links; they do not bundle PDFs, Lean proofs, "
    "course videos, or full patent files. The symbolic and pseudoscience packs "
    "are labeled boundary catalogs, not physics or medical advice. This is not "
    "live search, not a proof checker, and not a claim of omniscience."
)

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "how",
    "in", "into", "is", "it", "of", "on", "or", "that", "the", "their", "this",
    "to", "was", "what", "when", "where", "which", "who", "why", "with",
}


class KnowledgePackError(ValueError):
    """Raised when the knowledge pack data is missing or malformed."""


@lru_cache(maxsize=1)
def load() -> dict[str, Any]:
    if not DATA_PATH.is_file():
        raise KnowledgePackError("knowledge pack data is missing")
    try:
        data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise KnowledgePackError("knowledge pack data is unreadable: %s" % exc) from exc
    if data.get("format") != "voidai-knowledge-packs" or not isinstance(data.get("packs"), dict):
        raise KnowledgePackError("knowledge pack data has an unexpected format")
    return data


def packs() -> list[dict[str, Any]]:
    return list(load()["packs"].values())


def coverage() -> dict[str, Any]:
    data = load()
    rows = []
    total = 0
    for pack in data["packs"].values():
        entries = pack.get("entries") or []
        total += len(entries)
        rows.append({
            "id": pack.get("id"),
            "title": pack.get("title"),
            "source": pack.get("source"),
            "license": pack.get("license"),
            "commit": pack.get("commit"),
            "counts": pack.get("counts") or {},
            "entries": len(entries),
        })
    return {
        "ok": True,
        "version": VERSION,
        "generated": data.get("generated"),
        "packs": rows,
        "entries": total,
        "disclosure": DISCLOSURE,
    }


def _tokens(text: str) -> list[str]:
    return [
        token for token in re.findall(r"[a-z0-9]+", str(text or "").lower())
        if len(token) > 1 and token not in STOPWORDS
    ]


MAGIC_ALIASES = ("alchemy", "astrology", "ritual", "psychic", "spell", "divination", "occult", "supernatural")


def _expand_tokens(text: str) -> list[str]:
    tokens = _tokens(text)
    if "magic" in tokens or "magick" in tokens:
        tokens.extend(alias for alias in MAGIC_ALIASES if alias not in tokens)
    return tokens


def _score(entry: dict[str, Any], query: str, tokens: list[str]) -> int:
    title = str(entry.get("title") or "").lower()
    summary = str(entry.get("summary") or "").lower()
    keywords = " ".join(str(item) for item in entry.get("keywords") or []).lower()
    haystack = title + " " + summary + " " + keywords
    score = 0
    if query and query in title:
        score += 10
    if query and query in keywords:
        score += 6
    if query and query in summary:
        score += 3
    for token in tokens:
        if token in title:
            score += 4
        if token in keywords:
            score += 3
        if token in summary:
            score += 1
    if not score and query and query in haystack:
        score = 1
    return score


def search(query, limit=DEFAULT_LIMIT, pack=None) -> dict[str, Any]:
    text = str(query or "").strip()
    if not text:
        raise KnowledgePackError("query is required")
    size = max(1, min(20, int(limit)))
    query_lower = text.lower()
    tokens = _expand_tokens(text)
    rows = []
    for pack_data in packs():
        if pack and pack_data.get("id") != pack:
            continue
        for entry in pack_data.get("entries") or []:
            score = _score(entry, query_lower, tokens)
            if score <= 0:
                continue
            summary = str(entry.get("summary") or "").strip()
            rows.append({
                "pack": pack_data.get("id"),
                "pack_title": pack_data.get("title"),
                "source": pack_data.get("source"),
                "license": pack_data.get("license"),
                "id": entry.get("id"),
                "kind": entry.get("kind"),
                "title": entry.get("title"),
                "summary": summary[:MAX_SUMMARY_CHARS] + ("..." if len(summary) > MAX_SUMMARY_CHARS else ""),
                "url": entry.get("url"),
                "status": entry.get("status"),
                "boundary": entry.get("boundary"),
                "score": score,
            })
    rows.sort(key=lambda item: (-int(item["score"]), str(item["pack"]), str(item["title"])))
    seen = set()
    unique = []
    for item in rows:
        key = (item["pack"], item["id"])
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
        "packs": sorted({item["pack"] for item in unique}),
        "disclosure": DISCLOSURE,
    }


def context(query, limit=4, max_chars=MAX_CONTEXT_CHARS) -> str:
    try:
        result = search(query, limit=limit)
    except KnowledgePackError:
        return ""
    if not result["results"]:
        return ""
    lines = [
        "[KNOWLEDGE PACKS] local catalog retrieval, not live search",
        "Query: %s" % result["query"],
        "Use these entries as bounded background. Cite the source link when present.",
        "",
    ]
    for index, item in enumerate(result["results"], 1):
        lines.append("%d. [%s/%s] %s" % (index, item["pack"], item["kind"], item["title"]))
        if item.get("status"):
            lines.append("   Status: %s" % item["status"])
        lines.append("   %s" % item["summary"])
        if item.get("url"):
            lines.append("   Source: %s" % item["url"])
        if item.get("license"):
            lines.append("   License: %s" % item["license"])
        if item.get("boundary"):
            lines.append("   Boundary: %s" % item["boundary"])
    lines.append("")
    lines.append(DISCLOSURE)
    block = "\n".join(lines)
    if len(block) > max_chars:
        suffix = "\n...\n" + DISCLOSURE
        if len(suffix) >= max_chars:
            return DISCLOSURE[-max_chars:] if max_chars > 0 else ""
        block = block[: max_chars - len(suffix)].rstrip() + suffix
    return block


def text(query=None, limit=DEFAULT_LIMIT) -> str:
    if not query:
        data = coverage()
        lines = [
            "VOIDAI KNOWLEDGE PACKS 0.1",
            "- generated: %s" % data.get("generated", "unknown"),
            "- entries: %d" % data["entries"],
        ]
        for pack in data["packs"]:
            lines.append("- %s: %s entries; %s; %s" % (
                pack["id"], pack["entries"], pack["license"], pack["source"]))
        lines.extend(["", "Usage: voidai packs QUERY [--limit N] [--json]", "", DISCLOSURE])
        return "\n".join(lines)
    result = search(query, limit=limit)
    lines = ["VOIDAI KNOWLEDGE PACKS 0.1", "- query: %s" % result["query"]]
    if not result["results"]:
        lines.append("- no local matches")
    for item in result["results"]:
        lines.append("- [%s/%s] %s" % (item["pack"], item["kind"], item["title"]))
        lines.append("  %s" % item["summary"])
        if item.get("status"):
            lines.append("  status: %s" % item["status"])
        if item.get("url"):
            lines.append("  %s" % item["url"])
        if item.get("boundary"):
            lines.append("  boundary: %s" % item["boundary"])
    lines.extend(["", DISCLOSURE])
    return "\n".join(lines)


def audit() -> dict[str, Any]:
    data = load()
    issues = []
    total = 0
    for pack in data["packs"].values():
        pack_id = pack.get("id") or "unknown"
        for field in ("title", "source", "license", "disclosure"):
            if not pack.get(field):
                issues.append("%s: missing %s" % (pack_id, field))
        entries = pack.get("entries") or []
        if not entries:
            issues.append("%s: no entries" % pack_id)
        for entry in entries:
            total += 1
            if not entry.get("title") or not entry.get("summary"):
                issues.append("%s: entry %s is incomplete" % (pack_id, entry.get("id")))
            if pack_id in ("symbolic-research", "pseudoscience") and not entry.get("boundary"):
                issues.append("%s: boundary entry %s has no boundary" % (pack_id, entry.get("id")))
            blob = json.dumps(entry, ensure_ascii=False)
            if re.search(r"((?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{12,}|X-VOID-KEY|service_role)", blob):
                issues.append("%s: entry %s may contain a credential" % (pack_id, entry.get("id")))
    return {
        "ok": not issues,
        "version": VERSION,
        "packs": len(data["packs"]),
        "entries": total,
        "issues": issues,
        "disclosure": DISCLOSURE,
    }
