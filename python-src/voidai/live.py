"""Live retrieval from public scholarly indexes.

This module performs explicit, read-only HTTP GET requests against Crossref,
PubMed, arXiv, and Wikipedia. It is not an answer engine. Results are leads,
not conclusions, and preprints are not peer reviewed.
"""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html import unescape
from typing import Any

VERSION = "1.0"
DEFAULT_LIMIT = 5
MAX_LIMIT = 10
DEFAULT_TIMEOUT = 8
USER_AGENT = "VOIDAI/1.0 (bounded research ledger; read-only public API client)"

DISCLOSURE = (
    "Live public-index retrieval. Results may be incomplete, preprints may not "
    "be peer reviewed, and a result is a lead rather than an answer. Check the "
    "primary paper and the official record before relying on it."
)

PROVIDERS = ("crossref", "pubmed", "arxiv", "wikipedia")


class LiveError(ValueError):
    """Raised when a live retrieval query is missing or malformed."""


def _get(url: str, timeout: int) -> str:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json, application/atom+xml, text/xml;q=0.9, */*;q=0.8",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read(2_000_000).decode("utf-8", "replace")


def _clean(text: Any) -> str:
    text = re.sub(r"<[^>]+>", " ", str(text or ""))
    return re.sub(r"\s+", " ", unescape(text)).strip()


def _short(text: Any, size: int = 320) -> str:
    text = _clean(text)
    if len(text) <= size:
        return text
    return text[: size - 1].rstrip() + "…"


def _query(value: str) -> str:
    return urllib.parse.quote_plus(_clean(value)[:300])


def _crossref(query: str, limit: int, timeout: int, sort: str = "relevance") -> list[dict[str, Any]]:
    params = {
        "query.bibliographic": _clean(query)[:300],
        "rows": limit,
        "select": "DOI,title,author,issued,URL,abstract,type,container-title",
    }
    if sort == "recent":
        params.update({"sort": "published", "order": "desc"})
    url = "https://api.crossref.org/works?" + urllib.parse.urlencode(params)
    data = json.loads(_get(url, timeout))
    results = []
    for item in (data.get("message") or {}).get("items") or []:
        title = _clean((item.get("title") or [""])[0])
        if not title:
            continue
        authors = []
        for author in item.get("author") or []:
            name = " ".join(part for part in (author.get("given"), author.get("family")) if part)
            if name:
                authors.append(name)
        issued = ((item.get("issued") or {}).get("date-parts") or [[None]])[0]
        year = issued[0] if issued else None
        doi = item.get("DOI")
        link = item.get("URL") or ("https://doi.org/" + doi if doi else None)
        results.append({
            "provider": "crossref",
            "kind": item.get("type") or "scholarly work",
            "title": title,
            "authors": authors[:6],
            "year": year,
            "venue": _clean((item.get("container-title") or [""])[0]),
            "url": link,
            "doi": doi,
            "abstract": _short(item.get("abstract")),
        })
    return results


def _pubmed(query: str, limit: int, timeout: int, sort: str = "relevance") -> list[dict[str, Any]]:
    params = {"db": "pubmed", "term": _clean(query)[:300], "retmode": "json", "retmax": limit}
    if sort == "recent":
        params["sort"] = "date"
    search_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?" + urllib.parse.urlencode(params)
    search = json.loads(_get(search_url, timeout))
    ids = ((search.get("esearchresult") or {}).get("idlist") or [])[:limit]
    if not ids:
        return []
    summary_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?" + urllib.parse.urlencode({
        "db": "pubmed", "id": ",".join(ids), "retmode": "json",
    })
    summary = json.loads(_get(summary_url, timeout))
    result = summary.get("result") or {}
    rows = []
    for uid in ids:
        item = result.get(uid) or {}
        title = _clean(item.get("title"))
        if not title:
            continue
        authors = [entry.get("name") for entry in item.get("authors") or [] if entry.get("name")]
        rows.append({
            "provider": "pubmed",
            "kind": "biomedical index record",
            "title": title,
            "authors": authors[:6],
            "year": _clean(item.get("pubdate"))[:4] or None,
            "venue": _clean(item.get("source")),
            "url": "https://pubmed.ncbi.nlm.nih.gov/%s/" % uid,
            "doi": next((entry.get("value") for entry in item.get("articleids") or [] if entry.get("idtype") == "doi"), None),
            "abstract": "",
        })
    return rows


def _arxiv(query: str, limit: int, timeout: int, sort: str = "relevance") -> list[dict[str, Any]]:
    phrase = _clean(query)[:300].replace('"', "")
    params = {
        "search_query": 'all:"%s"' % phrase,
        "start": 0,
        "max_results": limit,
    }
    if sort == "recent":
        params.update({"sortBy": "submittedDate", "sortOrder": "descending"})
    url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(params)
    root = ET.fromstring(_get(url, timeout))
    ns = {"a": "http://www.w3.org/2005/Atom"}
    rows = []
    for entry in root.findall("a:entry", ns):
        title = _clean(entry.findtext("a:title", "", ns))
        if not title:
            continue
        authors = [_clean(author.findtext("a:name", "", ns)) for author in entry.findall("a:author", ns)]
        rows.append({
            "provider": "arxiv",
            "kind": "preprint",
            "title": title,
            "authors": [author for author in authors if author][:6],
            "year": _clean(entry.findtext("a:published", "", ns))[:4] or None,
            "venue": "arXiv",
            "url": _clean(entry.findtext("a:id", "", ns)),
            "doi": None,
            "abstract": _short(entry.findtext("a:summary", "", ns)),
        })
    return rows


def _wikipedia(query: str, limit: int, timeout: int, sort: str = "relevance") -> list[dict[str, Any]]:
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "list": "search", "srsearch": _clean(query)[:300],
        "format": "json", "srlimit": limit,
    })
    data = json.loads(_get(url, timeout))
    rows = []
    for item in ((data.get("query") or {}).get("search") or [])[:limit]:
        title = _clean(item.get("title"))
        if not title:
            continue
        rows.append({
            "provider": "wikipedia",
            "kind": "encyclopedia background",
            "title": title,
            "authors": [],
            "year": None,
            "venue": "Wikipedia",
            "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")),
            "doi": None,
            "abstract": _short(item.get("snippet")),
        })
    return rows


_FETCHERS = {
    "crossref": _crossref,
    "pubmed": _pubmed,
    "arxiv": _arxiv,
    "wikipedia": _wikipedia,
}


def _normalize_providers(providers) -> list[str]:
    if providers is None:
        return ["crossref", "arxiv", "wikipedia"]
    if isinstance(providers, str):
        names = [name.strip().lower() for name in providers.split(",") if name.strip()]
    else:
        names = [str(name).strip().lower() for name in providers if str(name).strip()]
    unknown = [name for name in names if name not in _FETCHERS]
    if unknown:
        raise LiveError("unknown provider: %s" % ", ".join(sorted(set(unknown))))
    return names or ["crossref"]


def search(query, limit=DEFAULT_LIMIT, providers=None, timeout=DEFAULT_TIMEOUT, verify=False, sort="relevance") -> dict[str, Any]:
    text = str(query or "").strip()
    if not text:
        raise LiveError("query is required")
    size = max(1, min(MAX_LIMIT, int(limit)))
    order = "recent" if str(sort).lower() == "recent" else "relevance"
    wait = max(2, min(30, int(timeout)))
    names = _normalize_providers(providers)
    rows = []
    errors = []
    for name in names:
        try:
            rows.extend(_FETCHERS[name](text, size, wait, order))
        except Exception as exc:  # network and parse failures are reported, not hidden
            errors.append({"provider": name, "error": "%s: %s" % (type(exc).__name__, exc)})
    seen = set()
    unique = []
    for item in rows:
        keys = {
            str(item.get("doi") or "").lower(),
            str(item.get("url") or "").lower(),
            re.sub(r"\W+", " ", str(item.get("title") or "").lower()).strip(),
        }
        keys.discard("")
        if not keys or keys & seen:
            continue
        seen.update(keys)
        unique.append(item)
        if len(unique) >= size:
            break
    if verify:
        from . import doi as doi_mod
        for item in unique:
            if item.get("doi"):
                try:
                    item["verification"] = doi_mod.verify(item["doi"], timeout=wait)
                except Exception as exc:
                    item["verification_error"] = "%s: %s" % (type(exc).__name__, exc)
    return {
        "ok": bool(unique),
        "version": VERSION,
        "query": text,
        "providers": names,
        "sort": order,
        "results": unique,
        "errors": errors,
        "disclosure": DISCLOSURE,
    }


def context(query, limit=DEFAULT_LIMIT, providers=None, timeout=DEFAULT_TIMEOUT, max_chars=6000, verify=False, sort="relevance") -> str:
    data = search(query, limit=limit, providers=providers, timeout=timeout, verify=verify, sort=sort)
    lines = [
        "LIVE RETRIEVAL CONTEXT %s" % VERSION,
        "Query: %s" % data["query"],
        "Sort: %s" % data["sort"],
        "Use these as current leads, not conclusions. Cite the URL and check the primary record.",
        "",
    ]
    for index, item in enumerate(data["results"], 1):
        lines.append("%d. [%s] %s" % (index, item["provider"], item["title"]))
        if item.get("authors"):
            lines.append("   Authors: %s" % ", ".join(item["authors"]))
        if item.get("year") or item.get("venue"):
            lines.append("   Year/venue: %s / %s" % (item.get("year") or "n/a", item.get("venue") or "n/a"))
        if item.get("url"):
            lines.append("   URL: %s" % item["url"])
        if item.get("abstract"):
            lines.append("   Abstract: %s" % item["abstract"])
        verification = item.get("verification")
        if verification:
            oa = verification["open_access"]
            lines.append("   DOI status: %s | open access: %s (%s)" % (
                verification["retraction"]["status"], "yes" if oa["is_oa"] else "no", oa.get("status") or "unknown",
            ))
            if oa.get("url"):
                lines.append("   Open-access link: %s" % oa["url"])
        if item.get("verification_error"):
            lines.append("   DOI verification error: %s" % item["verification_error"])
    if not data["results"]:
        lines.append("No live results. Report the failure and do not invent a citation.")
    for error in data["errors"]:
        lines.append("Provider error: %s (%s)" % (error["provider"], error["error"]))
    lines.append("")
    lines.append(DISCLOSURE)
    block = "\n".join(lines)
    if len(block) > max_chars:
        suffix = "\n...\n" + DISCLOSURE
        block = block[: max_chars - len(suffix)].rstrip() + suffix if max_chars > len(suffix) else DISCLOSURE
    return block


def text(data: dict[str, Any]) -> str:
    lines = [
        "VOIDAI LIVE RETRIEVAL %s" % VERSION,
        "- query: %s" % data["query"],
        "- providers: %s" % ", ".join(data["providers"]),
        "- sort: %s" % data.get("sort", "relevance"),
        "- results: %d" % len(data["results"]),
    ]
    for item in data["results"]:
        lines.append("- [%s] %s" % (item["provider"], item["title"]))
        if item.get("authors"):
            lines.append("  Authors: %s" % ", ".join(item["authors"]))
        if item.get("year") or item.get("venue"):
            lines.append("  Year/venue: %s / %s" % (item.get("year") or "n/a", item.get("venue") or "n/a"))
        if item.get("url"):
            lines.append("  %s" % item["url"])
        verification = item.get("verification")
        if verification:
            oa = verification["open_access"]
            lines.append("  DOI status: %s | open access: %s (%s)" % (
                verification["retraction"]["status"], "yes" if oa["is_oa"] else "no", oa.get("status") or "unknown",
            ))
            if oa.get("url"):
                lines.append("  Open access: %s" % oa["url"])
            if oa.get("pdf_url"):
                lines.append("  PDF: %s" % oa["pdf_url"])
        if item.get("verification_error"):
            lines.append("  DOI verification error: %s" % item["verification_error"])
    for error in data["errors"]:
        lines.append("- error [%s]: %s" % (error["provider"], error["error"]))
    lines.append("")
    lines.append(data["disclosure"])
    return "\n".join(lines)
