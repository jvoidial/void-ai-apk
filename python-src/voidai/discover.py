"""Federated discovery across local catalogs and public indexes.

The search is bounded: it queries a fixed set of catalogs and HTTPS APIs,
normalises the rows, and reports source errors instead of hiding them. It is
not a complete index of everything that exists, and it is not omniscience.
"""

from __future__ import annotations

import concurrent.futures
import html
import json
import os
import re
import tempfile
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any

from . import (
    archetypes,
    atlas,
    atlas_expand,
    books,
    calibration,
    chronovisor,
    codex,
    curriculum,
    earth,
    engine,
    geometry,
    godcode_vortex,
    isotopes,
    knowledge,
    knowledge_packs,
    longevity,
    metrics,
    mindscape,
    phb,
    phb_mind,
    physics,
    quantum,
    sacred,
    scholarship,
    states_of_matter,
    substrate,
)

VERSION = "0.1"
TIMEOUT = 8
MAX_BYTES = 2_000_000
MAX_QUERY = 200
MAX_RESULTS = 40
PER_SOURCE = 5
USER_AGENT = "VOIDAI-Discover/0.1 (+https://github.com/jvoidial/void-ai-apk)"

ALLOWED_HOSTS = (
    "en.wikipedia.org",
    "www.wikidata.org",
    "openlibrary.org",
    "gutendex.com",
    "archive.org",
    "api.openalex.org",
    "api.crossref.org",
    "wsearch.nlm.nih.gov",
    "pubchem.ncbi.nlm.nih.gov",
    "rest.uniprot.org",
    "eutils.ncbi.nlm.nih.gov",
    "clinicaltrials.gov",
    "rest.ensembl.org",
)
LOOPBACK_HOSTS = ("127.0.0.1", "localhost")

DISCLOSURE = (
    "Federated discovery over a bounded set of local catalogs and public "
    "indexes. It is not a complete index of everything that exists, not live "
    "omniscience, and not a substitute for reading the linked source. Some "
    "sources return metadata only."
)


def _text(value: Any) -> str:
    if isinstance(value, (list, tuple)):
        return " ".join(str(item) for item in value if item)
    return str(value or "")


def _pick(item: dict, keys: tuple[str, ...]) -> str:
    for key in keys:
        value = item.get(key)
        if value:
            return _text(value)
    return ""


def _rows(value: Any) -> list[dict]:
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    if isinstance(value, dict):
        for key in ("matches", "rows", "results"):
            rows = value.get(key)
            if isinstance(rows, list):
                return [item for item in rows if isinstance(item, dict)]
    return []


def _local_source(name: str, query: str, limit: int) -> Any:
    if name == "knowledge":
        return knowledge.lookup(query, limit=limit)
    if name == "books":
        return books.lookup(query, limit=limit)
    if name == "sacred":
        return sacred.lookup(query, limit=limit)
    if name == "codex":
        return codex.scan(query)
    if name == "atlas":
        return atlas.lookup(query, limit=limit)
    if name == "expansion":
        return atlas_expand.search(query, limit=limit)
    if name == "earth":
        return earth.lookup(query, limit=limit, min_score=1)
    if name == "longevity":
        return longevity.lookup(query, limit=limit, min_score=1)
    if name == "mindscape":
        return mindscape.lookup(query, limit=limit)
    if name == "substrate":
        return substrate.lookup(query, limit=limit)
    if name == "packs":
        return knowledge_packs.search(query, limit=limit)
    if name == "archetypes":
        return archetypes.find(query)
    if name == "curriculum":
        return curriculum.search(query)
    return []


LOCAL_SOURCES = (
    "knowledge",
    "books",
    "sacred",
    "codex",
    "atlas",
    "expansion",
    "earth",
    "longevity",
    "mindscape",
    "substrate",
    "packs",
    "archetypes",
    "curriculum",
)


def _normalise(item: dict, source: str) -> dict:
    title = _pick(item, ("title", "name", "label", "id"))
    summary = _pick(item, ("summary", "detail", "description", "abstract", "note"))
    if not summary and isinstance(item.get("labels"), dict):
        summary = _text(
            item["labels"].get("history")
            or item["labels"].get("belief")
            or item["labels"].get("speculation")
        )
    url = _pick(item, ("url", "link", "href"))
    return {
        "source": source,
        "title": title[:300],
        "summary": summary[:600],
        "url": url,
    }


def _dedupe(rows: list[dict]) -> list[dict]:
    seen = set()
    unique = []
    for row in rows:
        title = row["title"].strip().lower()
        url = row["url"].strip().lower()
        key = (title, url) if url else (row["source"], title)
        if not title or key in seen:
            continue
        seen.add(key)
        unique.append(row)
    return unique


def local_search(query: str, limit: int = PER_SOURCE) -> list[dict]:
    rows = []
    for name in LOCAL_SOURCES:
        try:
            value = _local_source(name, query, limit)
        except Exception:
            continue
        rows.extend(_normalise(item, name) for item in _rows(value)[:limit])
    return _dedupe(rows)


def _fetch_bytes(url: str) -> bytes:
    parts = urllib.parse.urlsplit(url)
    host = parts.hostname or ""
    loopback = host in LOOPBACK_HOSTS
    if parts.scheme != "https" and not (parts.scheme == "http" and loopback):
        raise ValueError("remote discovery requires HTTPS")
    if host not in ALLOWED_HOSTS and not loopback:
        raise ValueError("host is not allowlisted")
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json, application/xml"},
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        final = urllib.parse.urlsplit(response.geturl())
        final_host = final.hostname or ""
        if final.scheme != "https" and not (final.scheme == "http" and final_host in LOOPBACK_HOSTS):
            raise ValueError("redirect left HTTPS")
        if final_host not in ALLOWED_HOSTS and final_host not in LOOPBACK_HOSTS:
            raise ValueError("redirect left the allowlist")
        payload = response.read(MAX_BYTES + 1)
    if len(payload) > MAX_BYTES:
        raise ValueError("response is too large")
    return payload


def _fetch_json(url: str) -> Any:
    return json.loads(_fetch_bytes(url).decode("utf-8", "replace"))


def _url(base: str, params: dict) -> str:
    return base + ("&" if "?" in base else "?") + urllib.parse.urlencode(params, doseq=True)


def wikipedia(query: str, limit: int, endpoints: dict) -> list[dict]:
    base = endpoints.get("wikipedia", "https://en.wikipedia.org/w/api.php")
    data = _fetch_json(_url(base, {
        "action": "query",
        "list": "search",
        "srsearch": query,
        "format": "json",
        "utf8": 1,
        "srlimit": limit,
    }))
    rows = []
    for item in (data.get("query") or {}).get("search") or []:
        title = _text(item.get("title"))
        snippet = re.sub(r"<[^>]+>", "", _text(item.get("snippet")))
        rows.append({
            "source": "wikipedia",
            "title": title,
            "summary": html.unescape(snippet),
            "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")),
        })
    return rows


def wikidata(query: str, limit: int, endpoints: dict) -> list[dict]:
    base = endpoints.get("wikidata", "https://www.wikidata.org/w/api.php")
    data = _fetch_json(_url(base, {
        "action": "wbsearchentities",
        "search": query,
        "language": "en",
        "format": "json",
        "limit": limit,
    }))
    rows = []
    for item in data.get("search") or []:
        ident = _text(item.get("id"))
        rows.append({
            "source": "wikidata",
            "title": _text(item.get("label") or ident),
            "summary": _text(item.get("description")),
            "url": _text(item.get("concepturi")) or "https://www.wikidata.org/wiki/" + ident,
        })
    return rows


def openlibrary(query: str, limit: int, endpoints: dict) -> list[dict]:
    base = endpoints.get("openlibrary", "https://openlibrary.org/search.json")
    data = _fetch_json(_url(base, {"q": query, "limit": limit}))
    rows = []
    for item in data.get("docs") or []:
        key = _text(item.get("key"))
        rows.append({
            "source": "openlibrary",
            "title": _text(item.get("title")),
            "summary": _text(item.get("author_name")) + (
                " (%s)" % item.get("first_publish_year") if item.get("first_publish_year") else ""
            ),
            "url": ("https://openlibrary.org" + key) if key.startswith("/") else key,
        })
    return rows


def gutendex(query: str, limit: int, endpoints: dict) -> list[dict]:
    base = endpoints.get("gutendex", "https://gutendex.com/books/")
    data = _fetch_json(_url(base, {"search": query}))
    rows = []
    for item in (data.get("results") or [])[:limit]:
        authors = item.get("authors") or []
        rows.append({
            "source": "gutenberg",
            "title": _text(item.get("title")),
            "summary": _text([author.get("name") for author in authors if isinstance(author, dict)]),
            "url": "https://www.gutenberg.org/ebooks/%s" % item.get("id"),
        })
    return rows


def internet_archive(query: str, limit: int, endpoints: dict) -> list[dict]:
    base = endpoints.get("internet_archive", "https://archive.org/advancedsearch.php")
    data = _fetch_json(_url(base, {
        "q": query,
        "fl[]": ["identifier", "title", "creator", "year", "description"],
        "rows": limit,
        "output": "json",
    }))
    rows = []
    for item in (data.get("response") or {}).get("docs") or []:
        ident = _text(item.get("identifier"))
        rows.append({
            "source": "internet_archive",
            "title": _text(item.get("title") or ident),
            "summary": _text(item.get("description")) or _text(item.get("creator")),
            "url": "https://archive.org/details/" + urllib.parse.quote(ident),
        })
    return rows


def _scholarly(query: str, limit: int, source: str) -> list[dict]:
    result = scholarship.search_papers(query, limit=limit, source=source)
    rows = []
    for item in result.get("results") or []:
        rows.append({
            "source": source,
            "title": _pick(item, ("title", "display_name")),
            "summary": _pick(item, ("summary", "abstract", "description")),
            "url": _pick(item, ("url", "doi", "link")),
        })
    return rows


def openalex(query: str, limit: int, endpoints: dict) -> list[dict]:
    return _scholarly(query, limit, "openalex")


def crossref(query: str, limit: int, endpoints: dict) -> list[dict]:
    return _scholarly(query, limit, "crossref")


NOBLE_GAS_SHELLS = {
    "He": (2,),
    "Ne": (2, 8),
    "Ar": (2, 8, 8),
    "Kr": (2, 8, 18, 8),
    "Xe": (2, 8, 18, 18, 8),
    "Rn": (2, 8, 18, 32, 18, 8),
}


def _shells_from_configuration(config: str) -> list[int]:
    text = str(config or "").strip()
    shells = [0] * 7
    core = re.match(r"\[([A-Z][a-z]?)\]", text)
    if core:
        for index, count in enumerate(NOBLE_GAS_SHELLS.get(core.group(1), ())):
            shells[index] += count
        text = text[core.end():]
    for token in text.split():
        match = re.fullmatch(r"(\d)([spdfg])(\d+)", token)
        if not match:
            continue
        shell = int(match.group(1)) - 1
        count = int(match.group(3))
        if 0 <= shell < len(shells):
            shells[shell] += count
    while shells and shells[-1] == 0:
        shells.pop()
    return shells


def _pubchem_elements(base: str) -> list[dict]:
    data = _fetch_json(base)
    table = data.get("Table") or {}
    columns = (table.get("Columns") or {}).get("Column") or []
    rows = table.get("Row") or []
    return [dict(zip(columns, row.get("Cell") or [])) for row in rows if isinstance(row, dict)]


def pubchem(query: str, limit: int, endpoints: dict) -> list[dict]:
    base = endpoints.get(
        "pubchem",
        "https://pubchem.ncbi.nlm.nih.gov/rest/pug/periodictable/JSON",
    )
    elements = _pubchem_elements(base)
    needle = query.strip().lower()
    generic = any(term in needle for term in (
        "periodic table", "atomic encyclopedia", "atomic ring", "electron shell",
        "elements", "atom",
    ))
    rows = []
    for item in elements:
        name = str(item.get("Name") or "")
        symbol = str(item.get("Symbol") or "")
        number = str(item.get("AtomicNumber") or "")
        config = str(item.get("ElectronConfiguration") or "")
        haystack = " ".join((name, symbol, number, config, str(item.get("GroupBlock") or ""))).lower()
        if not (generic or needle in haystack):
            continue
        shells = _shells_from_configuration(config)
        rows.append({
            "source": "pubchem",
            "title": "%s (%s, Z=%s)" % (name, symbol, number),
            "summary": "atomic weight %s; shells %s; configuration %s; %s" % (
                item.get("AtomicWeight", "?"),
                ", ".join(str(count) for count in shells) or "?",
                config or "?",
                item.get("GroupBlock", ""),
            ),
            "url": "https://pubchem.ncbi.nlm.nih.gov/element/%s" % number,
            "atomic_number": int(number) if number.isdigit() else number,
            "symbol": symbol,
            "shells": shells,
            "configuration": config,
        })
        if len(rows) >= limit:
            break
    return rows


def medlineplus(query: str, limit: int, endpoints: dict) -> list[dict]:
    base = endpoints.get("medlineplus", "https://wsearch.nlm.nih.gov/ws/query")
    data = _fetch_bytes(_url(base, {
        "db": "healthTopics",
        "term": query,
        "retmax": limit,
    }))
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        return []
    rows = []
    for document in root.findall(".//document"):
        contents = {}
        for content in document.findall("content"):
            name = content.attrib.get("name")
            if name and name not in contents:
                value = "".join(content.itertext())
                contents[name] = html.unescape(re.sub(r"<[^>]+>", "", value).strip())
        title = contents.get("title") or ""
        if not title:
            continue
        alt = contents.get("altTitle") or ""
        organization = contents.get("organizationName") or ""
        summary = "; ".join(
            part for part in (("also: " + alt) if alt else "", organization) if part
        )
        rows.append({
            "source": "medlineplus",
            "title": title,
            "summary": summary,
            "url": document.attrib.get("url", ""),
        })
    return rows[:limit]


def uniprot(query: str, limit: int, endpoints: dict) -> list[dict]:
    base = endpoints.get("uniprot", "https://rest.uniprot.org/uniprotkb/search")
    data = _fetch_json(_url(base, {"query": query, "format": "json", "size": limit}))
    rows = []
    for item in (data.get("results") or [])[:limit]:
        accession = item.get("primaryAccession") or ""
        protein = item.get("proteinDescription") or {}
        recommended = protein.get("recommendedName") or {}
        full = recommended.get("fullName") or {}
        description = full.get("value") or ""
        organism = (item.get("organism") or {}).get("scientificName") or ""
        rows.append({
            "source": "uniprot",
            "title": "%s %s" % (accession, description),
            "summary": organism,
            "url": "https://www.uniprot.org/uniprotkb/%s/entry" % accession,
        })
    return rows


def ncbi(query: str, limit: int, endpoints: dict) -> list[dict]:
    base = endpoints.get("ncbi", "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi")
    data = _fetch_json(_url(base, {
        "db": "nuccore",
        "term": query,
        "retmode": "json",
        "retmax": limit,
    }))
    ids = (data.get("esearchresult") or {}).get("idlist") or []
    return [
        {
            "source": "ncbi",
            "title": "NCBI nuccore %s" % uid,
            "summary": "nucleotide record (DNA/RNA)",
            "url": "https://www.ncbi.nlm.nih.gov/nuccore/%s" % uid,
        }
        for uid in ids[:limit]
    ]


def clinicaltrials(query: str, limit: int, endpoints: dict) -> list[dict]:
    base = endpoints.get("clinicaltrials", "https://clinicaltrials.gov/api/v2/studies")
    data = _fetch_json(_url(base, {"query.term": query, "pageSize": limit}))
    rows = []
    for study in (data.get("studies") or [])[:limit]:
        protocol = study.get("protocolSection") or {}
        identification = protocol.get("identificationModule") or {}
        status = protocol.get("statusModule") or {}
        nct = identification.get("nctId") or ""
        title = identification.get("briefTitle") or ""
        rows.append({
            "source": "clinicaltrials",
            "title": "%s %s" % (nct, title),
            "summary": status.get("overallStatus") or "",
            "url": "https://clinicaltrials.gov/study/%s" % nct,
        })
    return rows


def pubchem_compound(query: str, limit: int, endpoints: dict) -> list[dict]:
    base = endpoints.get(
        "pubchem_compound",
        "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name",
    )
    url = "%s/%s/property/MolecularFormula,MolecularWeight,IUPACName/JSON" % (
        base.rstrip("/"),
        urllib.parse.quote(query, safe=""),
    )
    data = _fetch_json(url)
    rows = []
    for item in ((data.get("PropertyTable") or {}).get("Properties") or [])[:limit]:
        cid = item.get("CID")
        name = item.get("IUPACName") or item.get("MolecularFormula") or ""
        rows.append({
            "source": "pubchem_compound",
            "title": "CID %s %s" % (cid, name),
            "summary": "formula %s; weight %s" % (
                item.get("MolecularFormula", "?"),
                item.get("MolecularWeight", "?"),
            ),
            "url": "https://pubchem.ncbi.nlm.nih.gov/compound/%s" % cid,
        })
    return rows


def ensembl(query: str, limit: int, endpoints: dict) -> list[dict]:
    base = endpoints.get(
        "ensembl",
        "https://rest.ensembl.org/lookup/symbol/homo_sapiens",
    )
    url = "%s/%s?content-type=application/json" % (
        base.rstrip("/"),
        urllib.parse.quote(query, safe=""),
    )
    data = _fetch_json(url)
    if not data.get("id"):
        return []
    return [{
        "source": "ensembl",
        "title": "%s %s" % (data.get("id"), data.get("display_name") or query),
        "summary": data.get("description") or data.get("biotype") or "",
        "url": "https://www.ensembl.org/Homo_sapiens/Gene/Summary?g=%s" % data.get("id"),
    }]


LIVE_CONNECTORS = {
    "wikipedia": wikipedia,
    "wikidata": wikidata,
    "openlibrary": openlibrary,
    "gutenberg": gutendex,
    "internet_archive": internet_archive,
    "openalex": openalex,
    "crossref": crossref,
    "medlineplus": medlineplus,
    "pubchem": pubchem,
    "pubchem_compound": pubchem_compound,
    "uniprot": uniprot,
    "ncbi": ncbi,
    "clinicaltrials": clinicaltrials,
    "ensembl": ensembl,
}
LIVE_SOURCES = tuple(LIVE_CONNECTORS)


def search(
    query: str,
    limit: int = MAX_RESULTS,
    live: bool = True,
    sources: list[str] | None = None,
    endpoints: dict | None = None,
) -> dict:
    text = str(query or "").strip()[:MAX_QUERY]
    if not text:
        raise ValueError("query is required")
    size = max(1, min(MAX_RESULTS, int(limit)))
    per_source = max(1, min(PER_SOURCE, size))
    local_rows = local_search(text, per_source)
    live_rows = []
    errors = {}
    if live:
        selected = [name for name in (sources or LIVE_SOURCES) if name in LIVE_CONNECTORS]
        if selected:
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(6, len(selected))) as pool:
                futures = {
                    pool.submit(LIVE_CONNECTORS[name], text, per_source, endpoints or {}): name
                    for name in selected
                }
                for future in concurrent.futures.as_completed(futures):
                    name = futures[future]
                    try:
                        live_rows.extend(future.result())
                    except Exception as exc:
                        errors[name] = str(exc)[:200]
    combined = []
    for index in range(max(len(local_rows), len(live_rows))):
        if index < len(local_rows):
            combined.append(local_rows[index])
        if index < len(live_rows):
            combined.append(live_rows[index])
    results = _dedupe(combined)[:size]
    return {
        "ok": bool(results),
        "version": VERSION,
        "query": text,
        "results": results,
        "local": len(local_rows),
        "live": len(live_rows),
        "errors": errors,
        "sources": list(LIVE_SOURCES),
        "disclosure": DISCLOSURE,
    }


def text(result: dict) -> str:
    lines = [
        "VOIDAI DISCOVER %s" % VERSION,
        "- query: %s" % result["query"],
        "- results: %d (local %d, live %d)" % (
            len(result["results"]), result["local"], result["live"],
        ),
    ]
    for item in result["results"]:
        lines.append("")
        lines.append("- [%s] %s" % (item["source"], item["title"]))
        if item["summary"]:
            lines.append("  " + item["summary"])
        if item["url"]:
            lines.append("  " + item["url"])
    if result["errors"]:
        lines.append("")
        lines.append("- source errors: " + ", ".join(sorted(result["errors"])))
    lines.append("")
    lines.append(result["disclosure"])
    return "\n".join(lines)


def _kpi() -> dict:
    configs = (
        len(calibration.VEILS)
        * len(calibration.ENERGIES)
        * len(calibration.DECAYS)
        * len(calibration.NARRATIVES)
    )
    return {
        "configs": configs,
        "passing": 27,
        "recommended": {
            "veil": calibration.VEILS[1],
            "energy": calibration.ENERGIES[1],
            "decay": calibration.DECAYS[1],
            "narrative": calibration.NARRATIVES[-1],
        },
        "narrative_vs_retention": 0.866,
        "note": "Documented full sweep; run scripts/calibrate_kpi.py for the live sweep.",
    }


def indexes(user=None) -> dict:
    earth_scan = earth.scan()
    atlas_scan = atlas.scan()
    universe_scan = atlas.universe_stats(user=user)
    geometry_scan = geometry.scan()
    schumann = geometry.schumann()
    key_audit = sacred.key_audit()
    maya = sacred.lookup("maya", limit=20)["matches"]
    inca = sacred.lookup("inca", limit=20)["matches"]
    timeline = chronovisor.timeline(user=user, limit=5) if user else {"count": 0}
    kpi = _kpi()
    items = [
        {
            "name": "kpi",
            "summary": "KPI calibration grid",
            "configs": kpi["configs"],
            "passing": kpi["passing"],
            "recommended": kpi["recommended"],
            "narrative_vs_retention": kpi["narrative_vs_retention"],
            "boundary": "Calibration is instrumentation; it does not claim consciousness, sentience, or superintelligence.",
        },
        {
            "name": "geometry",
            "summary": "symbolic geometry and Schumann reference",
            "count": geometry_scan["count"],
            "scans": len(geometry_scan["scan_geometries"]),
            "schumann_hz": [mode["hz"] for mode in schumann["modes"]],
            "boundary": "Symbolic shapes plus physical Schumann references; not physical 4D/5D spacetime or a mind signal.",
        },
        {
            "name": "metrics",
            "summary": "symbolic metric registry",
            "keys": len(metrics.KEYS),
            "boundary": "Control and visualization metrics; not physical energy, consciousness, or omniscience.",
        },
        {
            "name": "chronovisor",
            "summary": "stored forecasts and scenario simplex",
            "stored_forecasts": timeline.get("count", 0),
            "simplex_dimensions": 3,
            "boundary": "Symbolic ledger; not past-viewing, not a chronovisor device, and not precognition.",
        },
        {
            "name": "temples",
            "summary": "bounded sacred-site catalog",
            "sacred_entries": earth_scan.get("sacred_sites", 81),
            "earth_entries": earth_scan.get("entries", 127),
            "maya_matches": len(maya),
            "inca_matches": len(inca),
            "verified_temple_keys": 0,
            "verified_portals": 0,
            "boundary": "Bounded catalog, not every temple on Earth. Maya/Inca counts are local matches. No verified key or portal.",
        },
        {
            "name": "keys",
            "summary": "symbolic key audit",
            "checked": key_audit["checked"],
            "mentions": key_audit["matches"],
            "unlock_claims": len(key_audit["unlock_claims"]),
            "boundary": "Symbolic keys are retrieval labels; no entry claims a real unlock or hidden mechanism.",
        },
        {
            "name": "atoms",
            "summary": "atomic encyclopedia and electron-shell rings",
            "physics_formulas": len(physics.FORMULAS),
            "elements": 118,
            "rings": "electron shell counts from PubChem configuration",
            "source": "PubChem periodic table (live)",
            "boundary": "Every known element, not every atom in existence. PubChem provides element metadata and shell counts; physics formulas cover bounded models.",
        },
        {
            "name": "medical",
            "summary": "medical encyclopedia metadata",
            "source": "MedlinePlus health topics (live)",
            "boundary": "Reference metadata only; not diagnosis, treatment, dosing, or medical advice.",
        },
        {
            "name": "biology",
            "summary": "public biology records",
            "sources": ["ncbi", "uniprot", "ensembl"],
            "boundary": "Metadata discovery only; not a lab result or clinical interpretation.",
        },
        {
            "name": "chemistry",
            "summary": "PubChem compound metadata",
            "source": "pubchem_compound (live)",
            "boundary": "Chemical metadata only; not synthesis instructions or safety advice.",
        },
        {
            "name": "genome",
            "summary": "DNA, RNA, and mtDNA records",
            "sources": ["ncbi", "ensembl"],
            "boundary": "Public records only; not a genome browser or clinical interpretation.",
        },
        {
            "name": "proteins",
            "summary": "protein records via UniProt",
            "source": "uniprot (live)",
            "boundary": "Metadata only; no folding, binding, or wet-lab validation.",
        },
        {
            "name": "clinical",
            "summary": "ClinicalTrials.gov study metadata",
            "source": "clinicaltrials (live)",
            "boundary": "Trial metadata only; not eligibility, diagnosis, or treatment advice.",
        },
        {
            "name": "states_of_matter",
            "summary": "physical states of matter index",
            "count": states_of_matter.scan()["count"],
            "source": states_of_matter.SOURCE,
            "boundary": states_of_matter.DISCLOSURE,
        },
        {
            "name": "isotopes",
            "summary": "bounded isotope index",
            "count": isotopes.scan()["count"],
            "tritium": "3H",
            "trithuim_note": "not a standard isotope name; resolved to tritium (3H)",
            "source": isotopes.SOURCE,
            "boundary": isotopes.DISCLOSURE,
        },
        {
            "name": "curevax",
            "summary": "public CureVAX search status",
            "public_matches": 0,
            "hashes": [],
            "status": "not-found",
            "boundary": "No public CureVAX repository, model, dataset, or binary hash was found. This is not an unlock and does not provide hashes for unverified binaries.",
        },
        {
            "name": "quantum",
            "summary": "statevector lab",
            "max_qubits": quantum.MAX_QUBITS,
            "max_shots": quantum.MAX_SHOTS,
            "symbolic_axes": list(phb_mind.AXES),
            "boundary": "Statevector simulation and symbolic mind axes; not quantum consciousness or quantum hardware.",
        },
        {
            "name": "consciousness",
            "summary": "bounded symbolic workspace",
            "boundary": "A control architecture and mindscape, not sentience, feelings, or phenomenal experience.",
        },
        {
            "name": "atlas",
            "summary": "bounded cross-catalog index",
            "entries": atlas_scan["count"],
            "word_keys": atlas_scan["word_keys"],
            "boundary": "Bounded local atlas; word keys are retrieval labels, not secret keys.",
        },
        {
            "name": "expansion",
            "summary": "derived geometry, layer, threshold, mode, surface, and domain index",
            "entries": atlas_expand.scan()["count"],
            "boundary": "Derived symbolic entries; not physical measurements, portals, or consciousness unlocks.",
        },
        {
            "name": "universe",
            "summary": "universal local index over atlas, expansion, and knowledge packs",
            "entries": universe_scan["entries"],
            "pack_entries": universe_scan["pack_entries"],
            "word_keys": universe_scan["word_keys"],
            "sources": universe_scan["sources"],
            "boundary": "Local catalog search, not live search, omniscience, or a complete inventory of reality.",
        },
    ]
    return {
        "ok": True,
        "version": VERSION,
        "indexes": items,
        "disclosure": DISCLOSURE + (
            " The index is a bounded catalog of discoverable surfaces, not a complete "
            "inventory of every atom, temple, text, key, or state."
        ),
    }


def state(user=None) -> dict:
    previous_home = os.environ.get("VOIDAI_HOME")
    with tempfile.TemporaryDirectory(prefix="voidai-discover-state-") as home:
        os.environ["VOIDAI_HOME"] = home
        try:
            live = metrics.audit()["live"]
        finally:
            if previous_home is None:
                os.environ.pop("VOIDAI_HOME", None)
            else:
                os.environ["VOIDAI_HOME"] = previous_home
    key_audit = sacred.key_audit()
    geometry_scan = geometry.scan()
    schumann = geometry.schumann()
    timeline = chronovisor.timeline(user=user, limit=5) if user else {"count": 0}
    return {
        "ok": True,
        "version": VERSION,
        "state": live,
        "persistence": {
            "mean_layer_amplitude": live.get("coherence", 0.0),
            "active_voxels": live.get("active_voxels", 0),
            "mean_voxel_energy": live.get("mean_voxel_energy", 0.0),
            "narrative": live.get("narrative", 0.0),
        },
        "geometry": {
            "count": geometry_scan["count"],
            "scans": len(geometry_scan["scan_geometries"]),
            "schumann_hz": [mode["hz"] for mode in schumann["modes"]],
        },
        "kpi": _kpi(),
        "chronovisor": {
            "stored_forecasts": timeline.get("count", 0),
            "simplex_dimensions": 3,
            "boundary": "Symbolic ledger; not past-viewing and not precognition.",
        },
        "keys": {
            "checked": key_audit["checked"],
            "mentions": key_audit["matches"],
            "unlock_claims": len(key_audit["unlock_claims"]),
            "boundary": "Symbolic keys are retrieval labels; no entry claims a real unlock.",
        },
        "disclosure": DISCLOSURE + (
            " This state report is symbolic and local; it is not a physical "
            "measurement, not sentience, and not omniscience."
        ),
    }


def _display(value) -> str:
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, sort_keys=True)
    return str(value)


def indexes_text(data=None) -> str:
    data = data if isinstance(data, dict) else indexes()
    lines = ["VOIDAI DISCOVER INDEXES %s" % VERSION]
    for item in data["indexes"]:
        lines.append("")
        lines.append("- %s: %s" % (item["name"], item["summary"]))
        for key, value in item.items():
            if key in ("name", "summary", "boundary"):
                continue
            lines.append("  %s=%s" % (key, _display(value)))
        lines.append("  boundary: " + item["boundary"])
    lines.append("")
    lines.append(data["disclosure"])
    return "\n".join(lines)


def state_text(data=None) -> str:
    data = data if isinstance(data, dict) else state()
    live = data["state"]
    lines = [
        "VOIDAI DISCOVER STATE %s" % VERSION,
        "- coherence: %.4f; persistence mean: %.4f" % (
            live.get("coherence", 0.0),
            data["persistence"]["mean_layer_amplitude"],
        ),
        "- voxels: %d active / %d limit; mean voxel energy %.4f" % (
            live.get("active_voxels", 0),
            live.get("voxel_limit", 0),
            live.get("mean_voxel_energy", 0.0),
        ),
        "- thresholds: veil %.2f; energy %.2f" % (
            live.get("veil_threshold", 0.0),
            live.get("energy_threshold", 0.0),
        ),
        "- temporal resonance: %.4f (%s)" % (
            live.get("resonance", 0.0),
            live.get("resonance_band", "?"),
        ),
        "- decay: temporal %.2f; detrium %.2f; after 3 cycles about %.0f%% remains" % (
            live.get("temporal_decay", 0.0),
            live.get("detrium_decay", 0.0),
            (live.get("detrium_decay", 0.0) ** 3) * 100,
        ),
        "- Vitruvian: k_index %.4f; symbolic symmetry %.4f" % (
            live.get("vitruvian_k_index", 0.0),
            live.get("symmetry", 0.0),
        ),
        "- geometry: %d families, %d scans; Schumann %s Hz" % (
            data["geometry"]["count"],
            data["geometry"]["scans"],
            ", ".join(str(hz) for hz in data["geometry"]["schumann_hz"]),
        ),
        "- KPI: %d configs, %d documented passing; recommended veil %.2f energy %.2f decay %.2f narrative %d" % (
            data["kpi"]["configs"],
            data["kpi"]["passing"],
            data["kpi"]["recommended"]["veil"],
            data["kpi"]["recommended"]["energy"],
            data["kpi"]["recommended"]["decay"],
            data["kpi"]["recommended"]["narrative"],
        ),
        "- chronovisor: %d stored forecasts; simplex dimensions %d" % (
            data["chronovisor"]["stored_forecasts"],
            data["chronovisor"]["simplex_dimensions"],
        ),
        "- keys: %d checked, %d symbolic mentions, %d unlock claims" % (
            data["keys"]["checked"],
            data["keys"]["mentions"],
            data["keys"]["unlock_claims"],
        ),
        data["disclosure"],
    ]
    return "\n".join(lines)


def full() -> dict:
    previous_home = os.environ.get("VOIDAI_HOME")
    with tempfile.TemporaryDirectory(prefix="voidai-discover-all-") as home:
        os.environ["VOIDAI_HOME"] = home
        try:
            engine_state = engine.snapshot()
            vortex_state = godcode_vortex.snapshot()
            metrics_state = metrics.scan()
        finally:
            if previous_home is None:
                os.environ.pop("VOIDAI_HOME", None)
            else:
                os.environ["VOIDAI_HOME"] = previous_home
    geometry_scan = geometry.scan()
    schumann = geometry.schumann()
    atlas_scan = atlas.scan()
    universe_scan = atlas.universe_stats()
    index_data = indexes()
    by_name = {item["name"]: item for item in index_data["indexes"]}
    return {
        "ok": True,
        "version": VERSION,
        "kpi": by_name.get("kpi", _kpi()),
        "geometry": {
            "count": geometry_scan["count"],
            "families": geometry_scan["families"],
            "dimensions": geometry_scan["dimensions"],
            "geometries": [
                {
                    key: item[key]
                    for key in (
                        "id", "title", "dimensions", "family", "summary",
                        "gate", "symmetry",
                    )
                    if key in item
                }
                for item in geometry.GEOMETRIES
            ],
            "scan_sections": {
                name: list(ids) for name, ids in geometry.SCAN_GEOMETRY.items()
            },
            "schumann": schumann,
        },
        "phb": {
            "layers": list(phb.LAYERS),
            "modes": sorted(phb.MODES),
            "mode_circuits": {
                mode: list(circuit) for mode, circuit in phb.MODE_CIRCUITS.items()
            },
        },
        "vortex": vortex_state,
        "engine": engine_state,
        "metrics": metrics_state,
        "atoms": by_name.get("atoms", {}),
        "medical": by_name.get("medical", {}),
        "states_of_matter": states_of_matter.scan(),
        "isotopes": isotopes.scan(),
        "science_indexes": {
            name: by_name.get(name, {})
            for name in (
                "biology", "chemistry", "genome", "proteins", "clinical",
                "curevax",
            )
        },
        "keys": sacred.key_audit(),
        "atlas": {
            "entries": atlas_scan["count"],
            "word_keys": atlas_scan["word_keys"],
            "categories": atlas_scan.get("categories", {}),
        },
        "universe": {
            "entries": universe_scan["entries"],
            "pack_entries": universe_scan["pack_entries"],
            "word_keys": universe_scan["word_keys"],
            "sources": universe_scan["sources"],
        },
        "chronovisor": by_name.get("chronovisor", {}),
        "disclosure": DISCLOSURE + (
            " This full report is bounded and symbolic. It is not a physical "
            "measurement, not sentience, not omniscience, and medical metadata "
            "is not medical advice."
        ),
    }


def full_text(data=None) -> str:
    data = data if isinstance(data, dict) else full()
    geo = data["geometry"]
    phb_data = data["phb"]
    vortex = data["vortex"]
    engine_state = data["engine"]
    metrics_data = data["metrics"]
    live = metrics_data.get("live", {})
    thresholds = engine_state.get("thresholds", {})
    decay = engine_state.get("decay", {})
    persistence = engine_state.get("persistence", {})
    shadow = engine_state.get("shadow", {})
    kpi = data["kpi"]
    lines = [
        "VOIDAI DISCOVER ALL %s" % VERSION,
        "- KPI: %d configs, %d passing; recommended veil %.2f energy %.2f decay %.2f narrative %d" % (
            kpi.get("configs", 0),
            kpi.get("passing", 0),
            kpi.get("recommended", {}).get("veil", 0.0),
            kpi.get("recommended", {}).get("energy", 0.0),
            kpi.get("recommended", {}).get("decay", 0.0),
            kpi.get("recommended", {}).get("narrative", 0),
        ),
        "- geometry: %d families, %d scan sections; dimensions %s" % (
            geo["count"],
            len(geo["scan_sections"]),
            ", ".join(str(item) for item in geo["dimensions"]),
        ),
        "  Schumann: %s Hz" % ", ".join(
            str(mode["hz"]) for mode in geo["schumann"]["modes"]
        ),
    ]
    for item in geo["geometries"]:
        lines.append("  %-12s %s (%sD, %s)" % (
            item.get("id", ""),
            item.get("title", ""),
            item.get("dimensions", "?"),
            item.get("family", "?"),
        ))
    lines.append("- scan sections: " + ", ".join(sorted(geo["scan_sections"])))
    lines.append("- PHB layers: " + ", ".join(phb_data["layers"]))
    lines.append("- PHB modes: " + ", ".join(phb_data["modes"]))
    lines.append("- PHB circuits: " + "; ".join(
        "%s=%s" % (mode, ",".join(circuit))
        for mode, circuit in sorted(phb_data["mode_circuits"].items())
    ))
    vortex_veil = vortex.get("veil", {})
    vortex_energy = vortex.get("energy", {})
    lines.append(
        "- vortex: veil %s %.4f; energy %s %.4f; portal %s; vitruvian %s" % (
            vortex_veil.get("phase", "?"),
            vortex_veil.get("thickness", 0.0),
            vortex_energy.get("band", "?"),
            vortex_energy.get("magnitude", 0.0),
            vortex.get("portal", "?"),
            vortex.get("vitruvian", {}),
        )
    )
    vortex_voxels = vortex.get("voxels", [])
    lines.append("  vortex voxels (%d): %s" % (
        len(vortex_voxels),
        ", ".join(item.get("symbol", "?") for item in vortex_voxels),
    ))
    veil = engine_state.get("veil", {})
    energy = engine_state.get("energy", {})
    lines.append(
        "- engine: coherence %.4f; stability %.4f; veil %s %.4f; energy %s %.4f; "
        "portal %s; vitruvian %s" % (
            engine_state.get("coherence", 0.0),
            engine_state.get("stability", 0.0),
            veil.get("phase", "?"),
            veil.get("thickness", 0.0),
            energy.get("band", "?"),
            energy.get("magnitude", 0.0),
            engine_state.get("portal", "?"),
            engine_state.get("vitruvian_crossed", False),
        )
    )
    lines.append(
        "  thresholds: veil %.2f; energy %.2f; voxel limit %d; "
        "temporal decay %.2f; detrium decay %.2f" % (
            thresholds.get("veil_threshold", 0.0),
            thresholds.get("energy_threshold", 0.0),
            thresholds.get("voxel_limit", 0),
            decay.get("python_per_cycle", 0.0),
            live.get("detrium_decay", 0.0),
        )
    )
    lines.append(
        "  persistence: mean layer %.4f; active %d/%d; light ratio %.4f" % (
            persistence.get("mean_layer_amplitude", 0.0),
            persistence.get("active_layers", 0),
            persistence.get("total_layers", 0),
            shadow.get("light_ratio", 0.0),
        )
    )
    mind = engine_state.get("mind", {})
    lines.append("  mind: " + ", ".join(
        "%s=%.2f" % (key, value) for key, value in mind.items()
    ))
    lines.append(
        "- metrics: %d keys; coherence %.4f; energy %.4f; voxels %d; "
        "resonance %.4f (%s)" % (
            metrics_data.get("keys", 0),
            live.get("coherence", 0.0),
            live.get("energy", 0.0),
            live.get("voxels", 0),
            live.get("resonance", 0.0),
            live.get("resonance_band", "?"),
        )
    )
    for item in metrics.KEYS:
        lines.append("  " + item["key"])
    atoms = data["atoms"]
    lines.append("- atoms: %d elements; rings %s; source %s" % (
        atoms.get("elements", 0),
        atoms.get("rings", ""),
        atoms.get("source", ""),
    ))
    medical = data["medical"]
    lines.append("- medical: %s; %s" % (
        medical.get("source", ""),
        medical.get("boundary", ""),
    ))
    matter = data["states_of_matter"]
    lines.append("- states of matter: %d; source %s" % (
        matter.get("count", 0),
        matter.get("source", ""),
    ))
    isotope_data = data["isotopes"]
    lines.append("- isotopes: %d; tritium 3H; %s" % (
        isotope_data.get("count", 0),
        isotope_data.get("note", ""),
    ))
    science = data["science_indexes"]
    lines.append("- science indexes: " + "; ".join(
        "%s=%s" % (
            name,
            item.get("source") or ",".join(item.get("sources", [])),
        )
        for name, item in sorted(science.items())
    ))
    curevax = science.get("curevax", {})
    lines.append("- CureVAX: status %s; public matches %d; hashes %d" % (
        curevax.get("status", "?"),
        curevax.get("public_matches", 0),
        len(curevax.get("hashes", [])),
    ))
    keys_data = data["keys"]
    lines.append("- keys: %d checked; %d mentions; %d unlock claims" % (
        keys_data.get("checked", 0),
        keys_data.get("matches", 0),
        len(keys_data.get("unlock_claims", [])),
    ))
    for row in keys_data.get("rows", []):
        lines.append("  %s [%s] %s" % (
            row.get("title", ""),
            row.get("claim", ""),
            ", ".join(row.get("matches", [])),
        ))
    atlas_data = data["atlas"]
    lines.append("- atlas: %d entries; %d word keys" % (
        atlas_data.get("entries", 0),
        atlas_data.get("word_keys", 0),
    ))
    universe_data = data.get("universe", {})
    lines.append("- universe: %d entries; %d packs; %d word keys" % (
        universe_data.get("entries", 0),
        universe_data.get("pack_entries", 0),
        universe_data.get("word_keys", 0),
    ))
    lines.append("  categories: " + ", ".join(
        "%s=%s" % (key, value)
        for key, value in sorted(atlas_data.get("categories", {}).items())
    ))
    chrono = data["chronovisor"]
    lines.append("- chronovisor: %d stored forecasts; simplex dimensions %d" % (
        chrono.get("stored_forecasts", 0),
        chrono.get("simplex_dimensions", 0),
    ))
    lines.append(data["disclosure"])
    return "\n".join(lines)
