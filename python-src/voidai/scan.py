"""Aggregate bounded knowledge scan for VOIDAI.

The scan composes every local catalog into one coverage report: atlas, earth,
sacred sites, temples, portals, codex, books, knowledge, mindscape, substrate,
metrics, and longevity. It is a local index, not live search, omniscience, or a
complete global inventory.
"""

from __future__ import annotations

from typing import Any

from . import atlas, books, codex, earth, knowledge, longevity, metrics, mindscape, sacred, substrate

SCAN_VERSION = "1.0"

DISCLOSURE = (
    "Aggregate bounded knowledge scan. It composes the local atlas, Earth index, "
    "sacred sites, temple audit, portal audit, codex, books, knowledge, "
    "mindscape, substrate, metrics, and longevity catalogs. It is not live "
    "search, not omniscience, and not a complete list of every temple, portal, "
    "place, or historical record on Earth. No verified temple key, real portal, "
    "consciousness unlock, immortality method, or resurrection proof is claimed."
)

TEMPLE_QUERY_WORDS = {
    "temple", "temples", "shrine", "shrines", "sacred", "site", "sites",
    "portal", "portals", "gate", "gates", "gateway", "gateways", "key", "keys",
    "earth", "world", "everywhere", "global", "scan", "all",
}


def _temple_names() -> list[str]:
    return [item["title"] for item in earth.ENTRIES if item.get("temple")]


def _portals() -> list[dict[str, str]]:
    rows = []
    for item in sacred.ENTRIES:
        text = " ".join([item["title"], " ".join(item.get("keywords") or ())]).lower()
        if "portal" in text or "gateway" in text:
            rows.append({"source": "sacred", "id": item["id"], "title": item["title"]})
    for item in atlas.ENTRIES:
        if item.get("category") == "portals":
            rows.append({"source": item.get("source", "atlas"), "id": item["id"], "title": item["title"]})
    seen = set()
    unique = []
    for item in rows:
        key = (item["source"], item["id"])
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def scan() -> dict[str, Any]:
    atlas_data = atlas.scan()
    earth_data = earth.scan()
    sacred_data = sacred.coverage()
    codex_data = codex.scan()
    books_data = books.coverage()
    knowledge_data = knowledge.coverage()
    mindscape_data = mindscape.coverage()
    substrate_data = substrate.scan()
    metrics_data = metrics.scan()
    longevity_data = longevity.scan()
    temples = _temple_names()
    portals = _portals()

    return {
        "ok": True,
        "version": SCAN_VERSION,
        "atlas": {
            "entries": atlas_data["count"],
            "word_keys": atlas_data["word_keys"],
            "sources": atlas_data["sources"],
            "categories": atlas_data["categories"],
        },
        "earth": {
            "entries": earth_data["count"],
            "continents": earth_data["continents"],
            "oceans": earth_data["oceans"],
            "regions": earth_data["regions"],
            "systems": earth_data["systems"],
            "sacred_sites": earth_data["sacred_sites"],
            "temples": earth_data["temples"],
            "temple_key_mentions": earth_data["temple_key_mentions"],
            "coverage": earth_data["coverage"],
        },
        "sacred": {
            "entries": sacred_data["entries"],
            "categories": sacred_data["counts"],
        },
        "temples": {
            "count": len(temples),
            "names": temples,
            "verified_keys": [],
            "verified_portals": [],
            "coverage": "bounded; 26 major temple entries, not every temple on Earth",
        },
        "portals": {
            "count": len(portals),
            "entries": portals,
            "verified_portals": [],
            "coverage": "bounded; architectural and symbolic portal entries, no real gateway",
        },
        "codex": {
            "entries": codex_data["count"],
            "claims": codex_data["claims"],
        },
        "books": {
            "books": books_data["books"],
            "domains": len(books_data["domains"]),
        },
        "knowledge": {
            "entries": knowledge_data["entries"],
            "domains": len(knowledge_data["domains"]),
        },
        "mindscape": {
            "entries": mindscape_data["entries"],
            "categories": mindscape_data["counts"],
        },
        "substrate": {
            "entries": substrate_data["total"],
            "statuses": substrate_data["statuses"],
        },
        "metrics": {
            "keys": metrics_data["keys"],
        },
        "longevity": {
            "entries": longevity_data["count"],
            "claims": longevity_data["claims"],
        },
        "totals": {
            "atlas_entries": atlas_data["count"],
            "atlas_word_keys": atlas_data["word_keys"],
            "earth_entries": earth_data["count"],
            "sacred_sites": earth_data["sacred_sites"],
            "temples": len(temples),
            "portal_entries": len(portals),
            "verified_temple_keys": 0,
            "verified_portals": 0,
            "verified_immortality": 0,
            "verified_resurrection": 0,
            "secret_keys": 0,
        },
        "coverage": "bounded local index; not live search and not a complete global inventory",
        "disclosure": DISCLOSURE,
    }


def audit() -> dict[str, Any]:
    data = scan()
    invalid = []
    if data["atlas"]["entries"] < 400:
        invalid.append("atlas-too-small")
    if data["earth"]["temples"] != data["temples"]["count"]:
        invalid.append("temple-count-mismatch")
    if data["portals"]["count"] < 1:
        invalid.append("portal-audit-empty")
    for key in (
        "verified_temple_keys", "verified_portals", "verified_immortality",
        "verified_resurrection", "secret_keys",
    ):
        if data["totals"].get(key):
            invalid.append(key)
    for module in ("atlas", "earth", "codex", "books", "knowledge", "mindscape", "substrate", "metrics", "longevity"):
        if not data.get(module):
            invalid.append("missing-" + module)
    return {
        "ok": not invalid,
        "version": SCAN_VERSION,
        "invalid": invalid,
        "totals": data["totals"],
        "disclosure": DISCLOSURE,
    }


def context(text: str, limit: int = 8) -> str:
    lowered = str(text or "").lower()
    if not any(word in lowered for word in ("scan", "atlas", "everything", "all knowledge", "temple", "temples", "portal", "portals", "everywhere", "sacred site", "sacred sites", "longevity", "immortality", "resurrection", "jesus")):
        return ""
    data = scan()
    lines = [
        "[SCAN] bounded aggregate knowledge scan: %d atlas entries, %d word keys, %d Earth entries, %d sacred sites, %d temple entries, %d portal entries"
        % (
            data["atlas"]["entries"], data["atlas"]["word_keys"],
            data["earth"]["entries"], data["earth"]["sacred_sites"],
            data["temples"]["count"], data["portals"]["count"],
        )
    ]
    if any(word in lowered for word in ("temple", "temples", "sacred", "everywhere")):
        names = data["temples"]["names"]
        lines.append("temples: " + ", ".join(names[:12]) + (" ..." if len(names) > 12 else ""))
    if any(word in lowered for word in ("portal", "portals", "gate", "gateway")):
        lines.append("portals: " + ", ".join(item["title"] for item in data["portals"]["entries"]))
    if "longevity" in lowered or "immortality" in lowered or "resurrection" in lowered or "jesus" in lowered:
        lines.append("longevity/history entries: %d; verified immortality=0; verified resurrection=0" % data["longevity"]["entries"])
    lines.append(
        "boundary: local index, not live search or a complete global inventory. "
        "No verified temple key, real portal, consciousness unlock, immortality "
        "method, or resurrection proof. 0 verified temple keys; 0 verified portals."
    )
    return "\n".join(lines)


def text(query: str = "") -> str:
    data = scan()
    lines = ["VOIDAI AGGREGATE KNOWLEDGE SCAN"]
    lines.append("version: %s" % data["version"])
    lines.append("coverage: %s" % data["coverage"])
    lines.append("")
    lines.append("ATLAS: %d entries, %d word keys" % (data["atlas"]["entries"], data["atlas"]["word_keys"]))
    for name, count in sorted(data["atlas"]["sources"].items()):
        lines.append("  - %s: %d" % (name, count))
    lines.append("EARTH: %d entries; %d continents, %d oceans, %d regions, %d systems, %d sacred sites" % (
        data["earth"]["entries"], data["earth"]["continents"], data["earth"]["oceans"],
        data["earth"]["regions"], data["earth"]["systems"], data["earth"]["sacred_sites"],
    ))
    lines.append("TEMPLES: %d audited; 0 verified keys" % data["temples"]["count"])
    for name in data["temples"]["names"]:
        lines.append("  - %s" % name)
    lines.append("PORTALS: %d audited; 0 verified portals" % data["portals"]["count"])
    for item in data["portals"]["entries"]:
        lines.append("  - %s [%s:%s]" % (item["title"], item["source"], item["id"]))
    lines.append("CODEX: %d entries" % data["codex"]["entries"])
    lines.append("BOOKS: %d books across %d domains" % (data["books"]["books"], data["books"]["domains"]))
    lines.append("KNOWLEDGE: %d entries across %d domains" % (data["knowledge"]["entries"], data["knowledge"]["domains"]))
    lines.append("MINDSCAPE: %d entries" % data["mindscape"]["entries"])
    lines.append("SUBSTRATE: %d entries" % data["substrate"]["entries"])
    lines.append("METRICS: %d symbolic keys" % data["metrics"]["keys"])
    lines.append("LONGEVITY: %d entries; 0 verified immortality; 0 verified resurrection" % data["longevity"]["entries"])
    lines.append("")
    lines.append("verified temple keys: 0")
    lines.append("verified portals: 0")
    lines.append("verified immortality: 0")
    lines.append("verified resurrection: 0")
    lines.append("secret keys: 0")
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)


def audit_text(report: dict[str, Any] | None = None) -> str:
    data = report if isinstance(report, dict) else audit()
    lines = [
        "VOIDAI AGGREGATE SCAN AUDIT",
        "- version: %s" % data.get("version", SCAN_VERSION),
        "- ok: %s" % ("yes" if data.get("ok") else "no"),
        "- invalid: %s" % (", ".join(data.get("invalid") or []) or "none"),
    ]
    for name, value in sorted((data.get("totals") or {}).items()):
        lines.append("- %s: %s" % (name, value))
    lines.append("PASS" if data.get("ok") else "FAIL")
    lines.append(data.get("disclosure", DISCLOSURE))
    return "\n".join(lines)
