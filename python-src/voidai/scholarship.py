"""Bounded live scholarly and patent search.

The connectors call public metadata APIs only. They return titles, authors,
links, and short abstracts; they do not download PDFs or patent files. Every
request is HTTPS-only, host-allowlisted, timeout-bounded, and redirect-blocked
so credentials cannot be forwarded to another host.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

try:
    from defusedxml import DefusedXmlException, ElementTree as ET
    XML_HARDENED = True
except ImportError:  # a source checkout without the optional hardening package
    import xml.etree.ElementTree as ET

    DefusedXmlException = ET.ParseError
    XML_HARDENED = False

from . import config, knowledge_packs

VERSION = "0.1"
DEFAULT_LIMIT = 5
TIMEOUT = 12
MAX_BYTES = 2_000_000
PAPER_SOURCES = ("openalex", "arxiv", "pubmed", "crossref")
ATOM = "{http://www.w3.org/2005/Atom}"
ALLOWED_HOSTS = {
    "api.openalex.org",
    "export.arxiv.org",
    "eutils.ncbi.nlm.nih.gov",
    "api.crossref.org",
    "api.uspto.gov",
}

DISCLOSURE = (
    "Live metadata search against public scholarly and patent APIs. Results are "
    "not a peer-review verdict, not a complete literature review, and not legal "
    "or medical advice. Abstracts may be truncated. Patent documents record "
    "claims, not independent scientific validation. Check the linked source."
)


class ScholarshipError(ValueError):
    """Raised when a query or a live source response is unusable."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "redirect blocked", headers, fp)


def _query(text) -> str:
    value = " ".join(str(text or "").split())
    if not value:
        raise ScholarshipError("query is required")
    if len(value) > 300:
        raise ScholarshipError("query is too long (max 300 characters)")
    return value


def _limit(value) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        number = DEFAULT_LIMIT
    return max(1, min(10, number))


def _fetch(url: str, headers: dict[str, str] | None = None, data: dict[str, Any] | None = None) -> str:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or (parsed.hostname or "").lower() not in ALLOWED_HOSTS:
        raise ScholarshipError("source host is not allowed")
    body = None
    request_headers = {
        "User-Agent": "VOIDAI/0.7 (+https://github.com/jvoidial/void-ai-apk)",
        "Accept": "application/json, application/atom+xml, application/xml, text/xml;q=0.9, */*;q=0.5",
        **(headers or {}),
    }
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        request_headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=body, headers=request_headers, method="POST" if body else "GET")
    opener = urllib.request.build_opener(_NoRedirect())
    try:
        with opener.open(request, timeout=TIMEOUT) as response:
            final = urllib.parse.urlparse(response.geturl())
            if (final.hostname or "").lower() not in ALLOWED_HOSTS:
                raise ScholarshipError("source redirected to a blocked host")
            payload = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise ScholarshipError("source returned HTTP %s" % exc.code) from exc
    except urllib.error.URLError as exc:
        raise ScholarshipError("source network error: %s" % config.redact(str(exc.reason))) from exc
    except TimeoutError as exc:
        raise ScholarshipError("source timed out") from exc
    if len(payload) > MAX_BYTES:
        raise ScholarshipError("source response is too large")
    return payload.decode("utf-8", "replace")


def _json(url: str, headers: dict[str, str] | None = None, data: dict[str, Any] | None = None) -> dict[str, Any]:
    try:
        payload = json.loads(_fetch(url, headers=headers, data=data))
    except ScholarshipError:
        raise
    except ValueError as exc:
        raise ScholarshipError("source returned invalid JSON") from exc
    if not isinstance(payload, dict):
        raise ScholarshipError("source returned an unexpected JSON shape")
    return payload


def _clean(value) -> str:
    text = re.sub(r"<[^>]+>", " ", str(value or ""))
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _https(value) -> str:
    text = _clean(value)
    if text.startswith("http://"):
        return "https://" + text[7:]
    return text


def _abstract_from_inverted(index) -> str:
    if not isinstance(index, dict):
        return ""
    pairs = []
    for word, positions in index.items():
        if not isinstance(positions, list):
            continue
        for position in positions:
            if isinstance(position, int):
                pairs.append((position, str(word)))
    pairs.sort()
    return " ".join(word for _, word in pairs)[:1600]


def _parse_openalex(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for item in payload.get("results") or []:
        authors = [
            _clean((authorship.get("author") or {}).get("display_name"))
            for authorship in (item.get("authorships") or [])[:6]
        ]
        location = item.get("primary_location") or {}
        source = location.get("source") or {}
        rows.append({
            "title": _clean(item.get("title")),
            "authors": [name for name in authors if name],
            "year": item.get("publication_year"),
            "venue": _clean(source.get("display_name")),
            "doi": _clean(item.get("doi")),
            "url": _clean(item.get("doi") or item.get("id")),
            "summary": _abstract_from_inverted(item.get("abstract_inverted_index")),
            "citations": item.get("cited_by_count"),
            "source": "openalex",
        })
    return rows


def _openalex(query: str, limit: int) -> list[dict[str, Any]]:
    params = {
        "search": query,
        "per-page": limit,
        "select": "id,doi,title,publication_year,cited_by_count,authorships,primary_location,abstract_inverted_index",
    }
    mailto = os.environ.get("VOIDAI_OPENALEX_MAILTO")
    if mailto:
        params["mailto"] = mailto
    return _parse_openalex(
        _json("https://api.openalex.org/works?" + urllib.parse.urlencode(params))
    )


def _parse_crossref(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for item in ((payload.get("message") or {}).get("items") or []):
        authors = []
        for author in (item.get("author") or [])[:6]:
            name = " ".join(part for part in (author.get("given"), author.get("family")) if part)
            if name:
                authors.append(_clean(name))
        published = ((item.get("published") or {}).get("date-parts") or [[None]])[0]
        rows.append({
            "title": _clean((item.get("title") or [""])[0]),
            "authors": authors,
            "year": published[0] if published else None,
            "venue": _clean((item.get("container-title") or [""])[0]),
            "doi": _clean(item.get("DOI")),
            "url": _clean(item.get("URL")),
            "summary": _clean(item.get("abstract"))[:1600],
            "source": "crossref",
        })
    return rows


def _crossref(query: str, limit: int) -> list[dict[str, Any]]:
    params = {
        "query": query,
        "rows": limit,
        "select": "DOI,title,author,published,container-title,URL,abstract",
    }
    mailto = os.environ.get("VOIDAI_CROSSREF_MAILTO")
    if mailto:
        params["mailto"] = mailto
    return _parse_crossref(
        _json("https://api.crossref.org/works?" + urllib.parse.urlencode(params))
    )


def _parse_arxiv(text: str) -> list[dict[str, Any]]:
    try:
        root = ET.fromstring(text)
    except (ET.ParseError, DefusedXmlException) as exc:
        raise ScholarshipError("arXiv returned invalid XML") from exc
    rows = []
    for entry in root.findall(ATOM + "entry"):
        authors = [
            _clean(author.findtext(ATOM + "name"))
            for author in entry.findall(ATOM + "author")[:6]
        ]
        published = _clean(entry.findtext(ATOM + "published"))
        rows.append({
            "title": _clean(entry.findtext(ATOM + "title")),
            "authors": [name for name in authors if name],
            "year": published[:4] if published else None,
            "venue": "arXiv",
            "doi": "",
            "url": _https(entry.findtext(ATOM + "id")),
            "summary": _clean(entry.findtext(ATOM + "summary"))[:1600],
            "source": "arxiv",
        })
    return rows


def _arxiv(query: str, limit: int) -> list[dict[str, Any]]:
    params = {"search_query": 'all:"%s"' % query, "start": 0, "max_results": limit}
    return _parse_arxiv(
        _fetch("https://export.arxiv.org/api/query?" + urllib.parse.urlencode(params))
    )


def _pubmed_ids(payload: dict[str, Any]) -> list[str]:
    return [str(item) for item in ((payload.get("esearchresult") or {}).get("idlist") or [])]


def _parse_pubmed_summary(payload: dict[str, Any], ids: list[str]) -> list[dict[str, Any]]:
    result = payload.get("result") or {}
    rows = []
    for uid in ids:
        item = result.get(uid) or {}
        doi = ""
        for identifier in item.get("articleids") or []:
            if identifier.get("idtype") == "doi":
                doi = _clean(identifier.get("value"))
                break
        rows.append({
            "title": _clean(item.get("title")),
            "authors": [_clean(author.get("name")) for author in (item.get("authors") or [])[:6]],
            "year": _clean(item.get("pubdate"))[:4],
            "venue": _clean(item.get("source")),
            "doi": doi,
            "url": "https://pubmed.ncbi.nlm.nih.gov/%s/" % uid,
            "summary": "",
            "source": "pubmed",
        })
    return rows


def _pubmed(query: str, limit: int) -> list[dict[str, Any]]:
    common = {"tool": "voidai", "db": "pubmed", "retmode": "json"}
    email = os.environ.get("VOIDAI_PUBMED_EMAIL")
    if email:
        common["email"] = email
    found = _json("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?"
                  + urllib.parse.urlencode(dict(common, term=query, retmax=limit)))
    ids = _pubmed_ids(found)[:limit]
    if not ids:
        return []
    summary = _json("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?"
                    + urllib.parse.urlencode(dict(common, id=",".join(ids))))
    return _parse_pubmed_summary(summary, ids)


def _parse_uspto_odp(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for item in payload.get("patentFileWrapperDataBag") or payload.get("results") or []:
        meta = item.get("applicationMetaData") or {}
        app_number = _clean(item.get("applicationNumberText") or item.get("applicationNumber"))
        patent_number = _clean(meta.get("patentNumber"))
        publication = _clean(meta.get("earliestPublicationNumber")).replace(" ", "").replace("-", "")
        inventors = []
        for inventor in meta.get("inventorBag") or []:
            name = _clean(inventor.get("inventorNameText"))
            if not name:
                name = _clean("%s %s" % (inventor.get("firstName") or "", inventor.get("lastName") or ""))
            if name:
                inventors.append(name)
        publication_dates = meta.get("publicationDateBag") or []
        date = _clean(
            (publication_dates[0] if publication_dates else "")
            or meta.get("earliestPublicationDate")
            or meta.get("grantDate")
            or meta.get("filingDate")
        )
        if publication:
            url = "https://patents.google.com/patent/%s/en" % publication
        elif patent_number:
            url = "https://patents.google.com/patent/US%s/en" % patent_number
        elif app_number:
            url = "https://data.uspto.gov/api/v1/patent/applications/%s" % app_number
        else:
            url = ""
        rows.append({
            "title": _clean(meta.get("inventionTitle") or item.get("title")),
            "authors": inventors,
            "year": date[:4],
            "venue": "USPTO application",
            "doi": "",
            "patent_id": patent_number or app_number,
            "url": url,
            "summary": "",
            "source": "uspto-odp",
        })
    return rows


def _uspto_odp(query: str, limit: int) -> list[dict[str, Any]]:
    key = os.environ.get("USPTO_ODP_API_KEY") or os.environ.get("PATENTSVIEW_API_KEY")
    if not key:
        raise ScholarshipError("live patent search requires USPTO_ODP_API_KEY")
    payload = _json(
        "https://api.uspto.gov/api/v1/patent/applications/search",
        headers={"X-API-Key": key},
        data={"q": query, "pagination": {"offset": 0, "limit": limit}},
    )
    return _parse_uspto_odp(payload)


def links(query: str, kind: str = "papers") -> list[dict[str, str]]:
    text = str(query or "").strip()
    quoted = urllib.parse.quote_plus(text)
    if kind == "patents":
        return [
            {"label": "Google Patents", "url": "https://patents.google.com/?q=" + quoted},
            {"label": "USPTO Patent Public Search", "url": "https://ppubs.uspto.gov/pubwebapp/"},
            {"label": "Espacenet", "url": "https://worldwide.espacenet.com/patent/search?q=" + quoted},
            {"label": "WIPO PATENTSCOPE", "url": "https://patentscope.wipo.int/search/en/result.jsf?query=" + quoted},
        ]
    return [
        {"label": "OpenAlex", "url": "https://openalex.org/works?search=" + quoted},
        {"label": "arXiv", "url": "https://arxiv.org/search/?query=" + quoted + "&searchtype=all"},
        {"label": "PubMed", "url": "https://pubmed.ncbi.nlm.nih.gov/?term=" + quoted},
        {"label": "Crossref", "url": "https://search.crossref.org/?q=" + quoted},
        {"label": "Semantic Scholar", "url": "https://www.semanticscholar.org/search?q=" + quoted},
    ]


def search_papers(query, limit=DEFAULT_LIMIT, source="openalex") -> dict[str, Any]:
    text = _query(query)
    size = _limit(limit)
    name = str(source or "openalex").lower()
    if name not in PAPER_SOURCES:
        raise ScholarshipError("unknown paper source")
    try:
        if name == "openalex":
            rows = _openalex(text, size)
        elif name == "arxiv":
            rows = _arxiv(text, size)
        elif name == "pubmed":
            rows = _pubmed(text, size)
        else:
            rows = _crossref(text, size)
        error = ""
    except ScholarshipError as exc:
        rows = []
        error = config.redact(str(exc))
    for row in rows:
        row["url"] = _https(row.get("url"))
    return {
        "ok": not error,
        "version": VERSION,
        "query": text,
        "source": name,
        "results": rows,
        "links": links(text, "papers"),
        "error": error,
        "disclosure": DISCLOSURE,
    }


def search_patents(query, limit=DEFAULT_LIMIT) -> dict[str, Any]:
    text = _query(query)
    size = _limit(limit)
    local = knowledge_packs.search(text, limit=size, pack="patents")
    rows = list(local.get("results") or [])
    notice = ""
    live = False
    try:
        live_rows = _uspto_odp(text, size)
        if live_rows:
            seen = {item.get("title") for item in rows}
            rows = live_rows + [item for item in rows if item.get("title") not in seen]
            live = True
    except ScholarshipError as exc:
        notice = config.redact(str(exc))
    return {
        "ok": bool(rows),
        "version": VERSION,
        "query": text,
        "source": "uspto-odp+local" if live else "local",
        "results": rows,
        "links": links(text, "patents"),
        "notice": notice,
        "disclosure": (
            "Patent documents record claims, not independent scientific validation. "
            "Live patent search requires USPTO_ODP_API_KEY. Check jurisdiction, "
            "legal status, and current terms. " + DISCLOSURE
        ),
    }


def search_pack(query, pack, limit=DEFAULT_LIMIT) -> dict[str, Any]:
    text = _query(query)
    result = knowledge_packs.search(text, limit=_limit(limit), pack=pack)
    return {
        "ok": bool(result.get("results")),
        "version": VERSION,
        "query": text,
        "pack": pack,
        "results": result.get("results") or [],
        "disclosure": result.get("disclosure") or knowledge_packs.DISCLOSURE,
    }


def search_science(query, limit=DEFAULT_LIMIT) -> dict[str, Any]:
    return search_pack(query, "science", limit)


def search_pseudoscience(query, limit=DEFAULT_LIMIT) -> dict[str, Any]:
    return search_pack(query, "pseudoscience", limit)


def coverage() -> dict[str, Any]:
    data = knowledge_packs.coverage()
    return {
        "ok": True,
        "version": VERSION,
        "local": data,
        "live": {
            "openalex": {"url": "https://api.openalex.org/works", "key_required": False, "configured": True},
            "arxiv": {"url": "https://export.arxiv.org/api/query", "key_required": False, "configured": True},
            "pubmed": {"url": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils", "key_required": False, "configured": True},
            "crossref": {"url": "https://api.crossref.org/works", "key_required": False, "configured": True},
            "uspto_odp": {
                "url": "https://api.uspto.gov/api/v1/patent/applications/search",
                "key_required": True,
                "configured": bool(os.environ.get("USPTO_ODP_API_KEY") or os.environ.get("PATENTSVIEW_API_KEY")),
            },
        },
        "disclosure": DISCLOSURE,
    }


def audit() -> dict[str, Any]:
    pack_audit = knowledge_packs.audit()
    issues = list(pack_audit.get("issues") or [])
    for name in PAPER_SOURCES:
        if name not in ("openalex", "arxiv", "pubmed", "crossref"):
            issues.append("unknown paper source: %s" % name)
    for host in ALLOWED_HOSTS:
        if not host or "." not in host:
            issues.append("invalid allowed host: %s" % host)
    if MAX_BYTES <= 0 or TIMEOUT <= 0:
        issues.append("invalid request bounds")
    return {
        "ok": not issues,
        "version": VERSION,
        "packs": pack_audit.get("packs", 0),
        "entries": pack_audit.get("entries", 0),
        "issues": issues,
        "disclosure": DISCLOSURE,
    }


def text(query=None, kind="papers", source="openalex", limit=DEFAULT_LIMIT) -> str:
    if not query:
        data = coverage()
        lines = [
            "VOIDAI SCHOLARSHIP 0.1",
            "- local packs: %d entries" % data["local"]["entries"],
        ]
        for name, row in sorted(data["live"].items()):
            lines.append("- live %s: %s%s" % (
                name, "configured" if row["configured"] else "not configured",
                " (key required)" if row["key_required"] else "",
            ))
        lines.extend([
            "",
            "Usage: voidai papers QUERY [--source openalex|arxiv|pubmed|crossref]",
            "       voidai patents QUERY",
            "       voidai academics QUERY",
            "       voidai claims QUERY",
            "",
            DISCLOSURE,
        ])
        return "\n".join(lines)
    if kind == "patents":
        result = search_patents(query, limit)
    elif kind == "science":
        result = search_science(query, limit)
    elif kind == "pseudoscience":
        result = search_pseudoscience(query, limit)
    else:
        result = search_papers(query, limit, source)
    lines = ["VOIDAI SCHOLARSHIP 0.1", "- query: %s" % result["query"], "- source: %s" % result.get("source", result.get("pack", ""))]
    if result.get("error"):
        lines.append("- error: %s" % result["error"])
    if result.get("notice"):
        lines.append("- notice: %s" % result["notice"])
    if not result.get("results"):
        lines.append("- no results")
        if kind == "pseudoscience":
            lines.append("- try the history/culture catalogs: voidai sacred QUERY, voidai atlas QUERY, voidai codex QUERY")
    for item in result.get("results") or []:
        lines.append("- %s" % item.get("title"))
        authors = item.get("authors") or []
        if authors:
            lines.append("  %s" % ", ".join(authors[:6]))
        meta = " ".join(str(part) for part in (item.get("year"), item.get("venue")) if part)
        if meta:
            lines.append("  %s" % meta)
        if item.get("summary"):
            lines.append("  %s" % item["summary"])
        if item.get("status"):
            lines.append("  status: %s" % item["status"])
        if item.get("url"):
            lines.append("  %s" % item["url"])
        if item.get("boundary"):
            lines.append("  boundary: %s" % item["boundary"])
    for link in result.get("links") or []:
        lines.append("- %s: %s" % (link["label"], link["url"]))
    lines.extend(["", result.get("disclosure", DISCLOSURE)])
    return "\n".join(lines)
