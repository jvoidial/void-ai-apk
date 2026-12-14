"""Resolve a DOI and report retraction and open-access status.

Crossref supplies the DOI record and update notices. OpenAlex supplies the
retraction flag, open-access location, and citation count. Both are external
indexes; their status can lag the publisher's official record.
"""

from __future__ import annotations

import json
import re
import urllib.parse
from datetime import datetime, timezone
from typing import Any

from . import live

VERSION = "1.0"

DISCLOSURE = (
    "DOI verification uses Crossref and OpenAlex. Retraction and open-access "
    "status depend on their metadata and may lag the publisher. Check the "
    "official DOI landing page before relying on a paper. No scientific claim "
    "is verified by this check."
)

_DOI = re.compile(r"10\.\d{4,9}/\S+", re.IGNORECASE)
_RETRACTION = {"retraction", "retraction-notice", "withdrawal"}
_CONCERN = {"expression_of_concern", "concern"}
_CORRECTION = {"correction", "erratum", "corrigendum"}


class DoiError(ValueError):
    """Raised when a DOI is missing or malformed."""


def normalize(value) -> str:
    text = str(value or "").strip()
    text = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", text, flags=re.IGNORECASE)
    text = text.strip().strip(".")
    if not _DOI.fullmatch(text):
        raise DoiError("invalid DOI: %s" % text)
    return text


def _safe(doi: str) -> str:
    return urllib.parse.quote(doi, safe="/()[]:;.,_-+")


def _crossref(doi: str, timeout: int) -> dict[str, Any]:
    url = "https://api.crossref.org/works/" + _safe(doi)
    message = (json.loads(live._get(url, timeout)) or {}).get("message") or {}
    return message


def _openalex(doi: str, timeout: int) -> dict[str, Any]:
    url = "https://api.openalex.org/works/https://doi.org/" + _safe(doi)
    return json.loads(live._get(url, timeout)) or {}


def _authors(message: dict[str, Any]) -> list[str]:
    names = []
    for author in message.get("author") or []:
        name = " ".join(part for part in (author.get("given"), author.get("family")) if part)
        if name:
            names.append(name)
    return names[:8]


def _year(message: dict[str, Any]) -> int | None:
    parts = ((message.get("issued") or {}).get("date-parts") or [[None]])[0]
    return parts[0] if parts else None


def _notices(message: dict[str, Any]) -> list[dict[str, Any]]:
    notices = []
    for update in message.get("updated-by") or []:
        notices.append({
            "doi": update.get("DOI"),
            "type": str(update.get("type") or "").lower(),
            "label": update.get("label"),
            "date": (update.get("updated") or {}).get("date-time"),
            "source": update.get("source"),
            "relation": "this record was updated by",
        })
    for update in message.get("update-to") or []:
        notices.append({
            "doi": update.get("DOI"),
            "type": str(update.get("type") or "").lower(),
            "label": update.get("label"),
            "date": (update.get("updated") or {}).get("date-time"),
            "source": update.get("source"),
            "relation": "this record updates",
        })
    return notices


def _retraction(message: dict[str, Any], openalex: dict[str, Any]) -> dict[str, Any]:
    notices = _notices(message)
    updated_by = {notice["type"] for notice in notices if notice.get("relation") == "this record was updated by"}
    updates = {notice["type"] for notice in notices if notice.get("relation") == "this record updates"}
    title = str((message.get("title") or [""])[0]).lower()
    if openalex.get("is_retracted") or title.startswith("retracted") or updated_by & _RETRACTION:
        status = "retracted"
    elif updates & _RETRACTION:
        status = "retraction notice"
    elif updated_by & _CONCERN:
        status = "expression of concern"
    elif updated_by & _CORRECTION:
        status = "corrected"
    elif message or openalex:
        status = "clean"
    else:
        status = "unknown"
    return {
        "status": status,
        "is_retracted": status == "retracted",
        "notices": notices,
    }


def _open_access(openalex: dict[str, Any]) -> dict[str, Any]:
    oa = openalex.get("open_access") or {}
    best = openalex.get("best_oa_location") or {}
    source = best.get("source") or {}
    url = oa.get("oa_url") or best.get("landing_page_url") or best.get("pdf_url")
    return {
        "is_oa": bool(oa.get("is_oa") or best.get("is_oa")),
        "status": oa.get("oa_status") or "unknown",
        "url": url,
        "pdf_url": best.get("pdf_url"),
        "license": best.get("license"),
        "version": best.get("version"),
        "host": source.get("display_name"),
        "any_repository_has_fulltext": bool(oa.get("any_repository_has_fulltext")),
    }


def verify(value, timeout=live.DEFAULT_TIMEOUT) -> dict[str, Any]:
    doi = normalize(value)
    wait = max(2, min(30, int(timeout)))
    errors = []
    crossref = {}
    openalex = {}
    try:
        crossref = _crossref(doi, wait)
    except Exception as exc:
        errors.append({"source": "crossref", "error": "%s: %s" % (type(exc).__name__, exc)})
    try:
        openalex = _openalex(doi, wait)
    except Exception as exc:
        errors.append({"source": "openalex", "error": "%s: %s" % (type(exc).__name__, exc)})
    title = str((crossref.get("title") or [""])[0]) or str(openalex.get("title") or "")
    return {
        "ok": bool(crossref or openalex),
        "version": VERSION,
        "doi": doi,
        "url": "https://doi.org/" + _safe(doi),
        "title": title,
        "authors": _authors(crossref),
        "year": _year(crossref) or openalex.get("publication_year"),
        "venue": str((crossref.get("container-title") or [""])[0]) or "",
        "publisher": crossref.get("publisher") or "",
        "type": crossref.get("type") or openalex.get("type") or "",
        "cited_by": crossref.get("is-referenced-by-count") or openalex.get("cited_by_count"),
        "openalex_id": openalex.get("id"),
        "retraction": _retraction(crossref, openalex),
        "open_access": _open_access(openalex),
        "errors": errors,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "disclosure": DISCLOSURE,
    }


def verify_many(values, timeout=live.DEFAULT_TIMEOUT) -> dict[str, Any]:
    results = [verify(value, timeout=timeout) for value in values]
    return {
        "ok": all(item["ok"] for item in results) if results else False,
        "version": VERSION,
        "count": len(results),
        "results": results,
        "disclosure": DISCLOSURE,
    }


def context(value, timeout=live.DEFAULT_TIMEOUT) -> str:
    data = verify(value, timeout=timeout)
    lines = [
        "[DOI VERIFICATION]",
        "DOI: %s" % data["doi"],
        "Title: %s" % (data["title"] or "unknown"),
    ]
    if data.get("authors"):
        lines.append("Authors: %s" % ", ".join(data["authors"]))
    if data.get("year") or data.get("venue"):
        lines.append("Year/venue: %s / %s" % (data.get("year") or "n/a", data.get("venue") or "n/a"))
    lines.append("Retraction: %s" % data["retraction"]["status"])
    for notice in data["retraction"]["notices"]:
        lines.append("  notice: %s %s %s" % (notice.get("type") or "update", notice.get("doi") or "", notice.get("date") or ""))
    oa = data["open_access"]
    lines.append("Open access: %s (%s)" % ("yes" if oa["is_oa"] else "no", oa.get("status") or "unknown"))
    if oa.get("url"):
        lines.append("  landing: %s" % oa["url"])
    if oa.get("pdf_url"):
        lines.append("  pdf: %s" % oa["pdf_url"])
    if oa.get("license"):
        lines.append("  license: %s" % oa["license"])
    if data["errors"]:
        for error in data["errors"]:
            lines.append("Error: %s (%s)" % (error["source"], error["error"]))
    lines.append("Boundary: " + DISCLOSURE)
    return "\n".join(lines)


def text(data: dict[str, Any]) -> str:
    if "results" in data:
        lines = [
            "VOIDAI DOI VERIFICATION %s" % VERSION,
            "- count: %d" % data["count"],
        ]
        for item in data["results"]:
            lines.append("- %s: %s" % (item["doi"], item["retraction"]["status"]))
            lines.append("  %s" % (item["title"] or "unknown title"))
            lines.append("  open access: %s (%s)" % ("yes" if item["open_access"]["is_oa"] else "no", item["open_access"].get("status") or "unknown"))
            if item["open_access"].get("url"):
                lines.append("  %s" % item["open_access"]["url"])
    else:
        lines = [
            "VOIDAI DOI VERIFICATION %s" % VERSION,
            "- DOI: %s" % data["doi"],
            "- title: %s" % (data["title"] or "unknown"),
            "- retraction: %s" % data["retraction"]["status"],
            "- open access: %s (%s)" % ("yes" if data["open_access"]["is_oa"] else "no", data["open_access"].get("status") or "unknown"),
        ]
        if data["open_access"].get("url"):
            lines.append("- landing: %s" % data["open_access"]["url"])
        if data["open_access"].get("pdf_url"):
            lines.append("- pdf: %s" % data["open_access"]["pdf_url"])
        if data["open_access"].get("license"):
            lines.append("- license: %s" % data["open_access"]["license"])
        for notice in data["retraction"]["notices"]:
            lines.append("- notice: %s %s %s" % (notice.get("type") or "update", notice.get("doi") or "", notice.get("date") or ""))
        for error in data["errors"]:
            lines.append("- error [%s]: %s" % (error["source"], error["error"]))
    lines.append("")
    lines.append(data["disclosure"])
    return "\n".join(lines)
