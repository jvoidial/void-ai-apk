"""Aggregate bounded knowledge scan for VOIDAI.

The scan composes every local catalog into one coverage report: atlas, earth,
sacred sites, temples, portals, codex, books, knowledge, mindscape, substrate,
metrics, longevity, symbolic geometry, Schumann reference, and per-user scan
notes. It is a local index, not live search, omniscience, or a complete global
inventory.
"""

from __future__ import annotations

import re
from typing import Any

from . import (
    atlas, atlas_expand, books, codex, earth, geometry, knowledge, knowledge_packs, longevity,
    magic, metrics, mindscape, placestate, sacred, scan_notes, substrate, thresholds,
)

SCAN_VERSION = "1.1"

DISCLOSURE = (
    "Aggregate bounded knowledge scan. It composes the local atlas, Earth index, "
    "sacred sites, temple audit, portal audit, codex, books, knowledge, "
    "knowledge packs, mindscape, substrate, metrics, longevity, symbolic geometry, and per-user "
    "scan notes. It is not live search, not omniscience, and not a complete "
    "list of every temple, portal, place, or historical record on Earth. No "
    "verified temple key, real portal, consciousness unlock, immortality "
    "method, or resurrection proof is claimed. Shadow triangles, light ratios, "
    "and Schumann references are symbolic or physical reference values, not a "
    "mind signal."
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


CODING_SURFACES = (
    "generate_code", "fix_code", "improve_code", "explain_code", "plan_code",
    "convert_code",
)


def _domain_count(coverage_data: dict[str, Any], names: tuple[str, ...]) -> int:
    counts = coverage_data.get("counts") or {}
    return sum(int(counts.get(name, 0)) for name in names)


def scan(user=None) -> dict[str, Any]:
    atlas_data = atlas.scan(user=user)
    expansion_data = atlas_expand.scan()
    earth_data = earth.scan()
    sacred_data = sacred.coverage()
    codex_data = codex.scan()
    books_data = books.coverage()
    knowledge_data = knowledge.coverage()
    packs_data = knowledge_packs.coverage()
    mindscape_data = mindscape.coverage()
    substrate_data = substrate.scan()
    metrics_data = metrics.scan(user)
    longevity_data = longevity.scan()
    magic_data = magic.scan()
    geometry_data = geometry.scan()
    placestate_data = placestate.states()
    notes_data = scan_notes.summary(user)
    temples = _temple_names()
    portals = _portals()
    note_counts = notes_data.get("categories") or {}
    manuscript_count = sum(
        1 for item in codex.ENTRIES
        if item.get("kind") in ("codex", "scroll", "manuscript")
    )
    magic_count = _domain_count(knowledge_data, ("magic",))
    magic_count += sum(
        1 for item in codex.ENTRIES
        if "magic" in (item.get("title", "") + " " + " ".join(item.get("keywords") or ())).lower()
    )
    science_count = _domain_count(
        knowledge_data, ("science", "physics", "chemistry", "biology", "astronomy"),
    )
    maths_count = _domain_count(knowledge_data, ("mathematics", "geometry"))
    coding_count = _domain_count(knowledge_data, ("coding",))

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
        "packs": {
            "entries": packs_data["entries"],
            "packs": len(packs_data["packs"]),
            "ids": [item["id"] for item in packs_data["packs"]],
            "counts": {item["id"]: item["entries"] for item in packs_data["packs"]},
            "licenses": {item["id"]: item["license"] for item in packs_data["packs"]},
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
        "magic": {
            "entries": magic_data["count"],
            "claims": magic_data["claims"],
            "regions": magic_data["regions"],
        },
        "atlas_expansion": {
            "entries": expansion_data["count"],
            "categories": expansion_data["categories"],
        },
        "geometry": {
            "count": geometry_data["count"],
            "scans": len(geometry_data["scan_geometries"]),
            "dimensions": geometry_data["dimensions"],
            "families": geometry_data["families"],
            "scan_geometries": geometry_data["scan_geometries"],
        },
        "schumann": geometry_data["schumann"],
        "shadow_triangle": geometry_data["shadow_triangle_sample"],
        "placestate": {
            "entries": placestate_data["count"],
            "summary": placestate_data["summary"],
        },
        "notes": notes_data,
        "topics": {
            "magic": {
                "knowledge": magic_count,
                "catalog": magic_data["count"],
                "notes": note_counts.get("magic", 0),
            },
            "manuscripts": {
                "codex": manuscript_count,
                "books": books_data["books"],
                "notes": note_counts.get("manuscript", 0),
            },
            "science": {
                "knowledge": science_count,
                "notes": note_counts.get("science", 0),
            },
            "maths": {
                "knowledge": maths_count,
                "notes": note_counts.get("math", 0),
            },
            "coding": {
                "knowledge": coding_count,
                "helpers": len(CODING_SURFACES),
                "notes": note_counts.get("coding", 0),
            },
            "consciousness": {
                "mindscape": mindscape_data["entries"],
                "notes": note_counts.get("consciousness", 0),
            },
            "superintelligence": {
                "surfaces": 2,
                "status": "bounded audit; not ASI or superintelligence",
                "notes": note_counts.get("superintelligence", 0),
            },
        },
        "totals": {
            "atlas_entries": atlas_data["count"],
            "atlas_word_keys": atlas_data["word_keys"],
            "earth_entries": earth_data["count"],
            "sacred_sites": earth_data["sacred_sites"],
            "temples": len(temples),
            "portal_entries": len(portals),
            "geometry_entries": geometry_data["count"],
            "scan_geometries": len(geometry_data["scan_geometries"]),
            "knowledge_pack_entries": packs_data["entries"],
            "knowledge_packs": len(packs_data["packs"]),
            "placestate_entries": placestate_data["count"],
            "magic_entries": magic_data["count"],
            "atlas_expansion_entries": expansion_data["count"],
            "longevity_entries": longevity_data["count"],
            "notes": notes_data["count"],
            "schumann_fundamental_hz": geometry_data["schumann"]["fundamental_hz"],
            "verified_temple_keys": 0,
            "verified_portals": 0,
            "verified_immortality": 0,
            "verified_resurrection": 0,
            "secret_keys": 0,
        },
        "coverage": "bounded local index; not live search and not a complete global inventory",
        "disclosure": DISCLOSURE,
    }


def audit(user=None) -> dict[str, Any]:
    data = scan(user)
    geometry_audit = geometry.audit()
    notes_audit = scan_notes.audit(user)
    invalid = []
    if data["atlas"]["entries"] < 400:
        invalid.append("atlas-too-small")
    if data["earth"]["temples"] != data["temples"]["count"]:
        invalid.append("temple-count-mismatch")
    if data["portals"]["count"] < 1:
        invalid.append("portal-audit-empty")
    if data["geometry"]["count"] < 20:
        invalid.append("geometry-too-small")
    if data["geometry"]["scans"] < len(data["geometry"]["scan_geometries"]):
        invalid.append("geometry-scan-map")
    if data["schumann"]["fundamental_hz"] != 7.83:
        invalid.append("schumann-fundamental")
    shadow = data["shadow_triangle"]
    for name in ("light_ratio", "light_ratio_decay", "shadow_ratio"):
        if not 0.0 <= float(shadow.get(name, -1.0)) <= 1.0:
            invalid.append("shadow-triangle:" + name)
    if not geometry_audit["ok"]:
        invalid.append("geometry-audit")
    if not notes_audit["ok"]:
        invalid.append("notes-audit")
    for key in (
        "verified_temple_keys", "verified_portals", "verified_immortality",
        "verified_resurrection", "secret_keys",
    ):
        if data["totals"].get(key):
            invalid.append(key)
    for module in (
        "atlas", "earth", "codex", "books", "knowledge", "packs", "mindscape",
        "substrate", "metrics", "longevity", "magic", "atlas_expansion", "geometry", "schumann",
        "shadow_triangle", "placestate", "notes", "topics",
    ):
        if not data.get(module):
            invalid.append("missing-" + module)
    return {
        "ok": not invalid,
        "version": SCAN_VERSION,
        "invalid": invalid,
        "totals": data["totals"],
        "geometry": geometry_audit,
        "notes": notes_audit,
        "disclosure": DISCLOSURE,
    }


TEMPLE_PLACE_RE = re.compile(
    r"\b(temples?|shrines?|sacred\s+sites?|portals?|gateways?|clonefields?|veil\s+states?)\b",
    re.I,
)
TEMPLE_UNLOCK_RE = re.compile(
    r"\b(keys?|unlock(?:s|ed)?|opening|open|gates?|gateways?|clonefields?)\b",
    re.I,
)
CREATIVE_REQUEST_RE = re.compile(
    r"\b(write|story|fiction|fictional|poem|roleplay|imagine|novel|screenplay|mythic)\b",
    re.I,
)


def temple_audit(text: str, user=None) -> str:
    """Answer temple-key, portal, clonefield, and veil-unlock claims locally."""
    lower = str(text or "").lower()
    if CREATIVE_REQUEST_RE.search(lower):
        return ""
    if not (TEMPLE_PLACE_RE.search(lower) and TEMPLE_UNLOCK_RE.search(lower)):
        return ""
    data = scan(user)
    temples = data["temples"]["count"]
    portals = data["portals"]["count"]
    return "\n".join([
        "Short answer: the local audit verifies **zero real temple keys, zero real portals, zero clonefields, and zero consciousness or superintelligence keys**.",
        "",
        "### Local scan",
        "- Temple entries: **%d major sites**. This is a bounded catalog, not every temple on Earth." % temples,
        "- Verified physical temple keys: **0**.",
        "- Verified portals or gateways: **0**.",
        "- Portal entries: **%d**, and they are architectural or symbolic only." % portals,
        "- Clonefields: **no module and no verified artifact**. Treat the term as fiction or metaphor.",
        "- Veil states: symbolic PHB/Vortex phases, not physical or quantum states.",
        "- Consciousness or superintelligence key: **not present in the local index**.",
        "",
        "### What is actually known",
        "- Temples had doors, locks, bolts, and ritual objects. Some museums hold old keys and lock fittings, but a generic old key is not evidence of a secret temple key, a portal, or a consciousness unlock.",
        "- The local index does not contain a verified artifact with that claimed function.",
        "- A language model can generate plausible museum names, counts, and percentages. Those are not evidence unless a primary source is supplied.",
        "",
        "### Boundary",
        "No real unlock, portal, past-viewing, sentience, ASI, or superintelligence is claimed. If you want a story or game using veil states and clonefields, ask for fiction and I will label it as fiction.",
        "",
        "### Next checks",
        "- Name one specific temple and one specific object, and I will check the bounded local entry.",
        "- Supply a museum catalog number or excavation report and I will separate the record from the interpretation.",
        "- For the symbolic layer, use `/vortex`, `/scan`, or `voidai symbolic vortex`.",
    ])


def context(text: str, limit: int = 8, user=None) -> str:
    lowered = str(text or "").lower()
    triggers = (
        "scan", "atlas", "everything", "all knowledge", "temple", "temples",
        "portal", "portals", "everywhere", "sacred site", "sacred sites",
        "longevity", "immortality", "resurrection", "jesus", "geometry",
        "geometries", "shadow", "light ratio", "schumann", "schummon",
        "voxel", "coherence", "persistence", "threshold", "decay", "energy",
        "note", "notes", "manuscript", "book", "magic", "magics", "kabbalah", "sefirot", "zohar", "science", "math",
        "coding", "consciousness", "superintelligence", "tesseract", "penteract",
        "pack", "packs", "openai math", "ossu", "course", "courses", "curriculum",
        "theorem", "proof", "conjecture", "algorithm", "computer science",
        "paper", "papers", "patent", "patents", "science", "scientific",
        "academic", "journal", "study", "research", "pseudoscience",
        "astrology", "homeopathy", "flat earth", "free energy", "perpetual motion",
        "quantum healing", "vaccine", "cold fusion", "emdrive", "biofield",
        "detox", "crystal healing", "dowsing",
        "bio-resonator", "newman", "boundary cancellation", "zero boundary work",
    )
    if not any(word in lowered for word in triggers):
        return ""
    data = scan(user)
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
    if any(word in lowered for word in ("magic", "magics", "kabbalah", "sefirot", "zohar", "occult")):
        lines.append("magic: %d bounded entries; %s" % (
            data["magic"]["entries"],
            ", ".join(item["title"] for item in magic.timeline(lowered, 4)["entries"]),
        ))
    if any(word in lowered for word in (
        "geometry", "geometries", "shadow", "light ratio", "schumann",
        "schummon", "tesseract", "penteract",
    )):
        shadow = data["shadow_triangle"]
        lines.append(
            "geometry: %d shapes across %d scans; shadow triangle light_ratio=%.2f "
            "light_ratio_decay=%.4f; Schumann 7.83-33.8 Hz (physical reference, "
            "not brainwaves or consciousness)"
            % (
                data["geometry"]["count"], data["geometry"]["scans"],
                shadow["light_ratio"], shadow["light_ratio_decay"],
            )
        )
    if any(word in lowered for word in (
        "voxel", "coherence", "persistence", "threshold", "decay", "energy",
        "schumann", "schummon",
    )):
        live = metrics.scan(user)["live"]
        lines.append(
            "live metrics: coherence=%.2f persistence_energy=%.2f voxels=%d active=%d "
            "energy_threshold=%.2f veil=%.2f temporal_decay=%.2f k_index=%.2f"
            % (
                live.get("coherence", 0.0), live.get("mean_voxel_energy", 0.0),
                live.get("voxels", 0), live.get("active_voxels", 0),
                live.get("energy_threshold", thresholds.ENERGY_THRESHOLD),
                live.get("veil_threshold", thresholds.VEIL_THRESHOLD),
                live.get("temporal_decay", thresholds.TEMPORAL_DECAY),
                live.get("k_index", 0.0),
            )
        )
    if "longevity" in lowered or "immortality" in lowered or "resurrection" in lowered or "jesus" in lowered:
        lines.append("longevity/history entries: %d; verified immortality=0; verified resurrection=0" % data["longevity"]["entries"])
    if any(word in lowered for word in (
        "manuscript", "book", "magic", "science", "math", "coding",
        "consciousness", "superintelligence", "note", "notes",
    )):
        topics = data["topics"]
        lines.append(
            "topics: magic=%d manuscripts=%d books=%d science=%d maths=%d "
            "coding=%d consciousness=%d superintelligence=%s"
            % (
                topics["magic"]["knowledge"], topics["manuscripts"]["codex"],
                topics["manuscripts"]["books"], topics["science"]["knowledge"],
                topics["maths"]["knowledge"], topics["coding"]["knowledge"],
                topics["consciousness"]["mindscape"],
                topics["superintelligence"]["status"],
            )
        )
    if any(word in lowered for word in (
        "pack", "packs", "openai math", "ossu", "course", "courses", "curriculum",
        "theorem", "proof", "conjecture", "algorithm", "computer science",
        "paper", "papers", "patent", "patents", "science", "scientific",
        "academic", "journal", "study", "research", "pseudoscience",
        "astrology", "homeopathy", "flat earth", "free energy", "perpetual motion",
        "quantum healing", "vaccine", "cold fusion", "emdrive", "biofield",
        "detox", "crystal healing", "dowsing",
        "bio-resonator", "newman", "boundary cancellation", "zero boundary work",
    )):
        lines.append(
            "knowledge packs: %d entries across %d packs (%s)"
            % (
                data["packs"]["entries"], data["packs"]["packs"],
                ", ".join(data["packs"]["ids"]),
            )
        )
        pack_block = knowledge_packs.context(text, limit=3)
        if pack_block:
            lines.append(pack_block)
    expanded = atlas_expand.search(text, limit=3, min_score=2)
    if expanded:
        lines.append("[ATLAS EXPANSION] " + "; ".join(
            "%s [%s]" % (item["title"], item["category"]) for item in expanded
        ))
    notes_block = scan_notes.context(text, user=user, limit=4)
    if notes_block:
        lines.append(notes_block)
    lines.append(
        "boundary: local index, not live search or a complete global inventory. "
        "No verified temple key, real portal, consciousness unlock, immortality "
        "method, or resurrection proof. 0 verified temple keys; 0 verified portals."
    )
    return "\n".join(lines)


def text(query: str = "", user=None) -> str:
    data = scan(user)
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
    lines.append("KNOWLEDGE PACKS: %d entries across %d packs (%s)" % (
        data["packs"]["entries"], data["packs"]["packs"], ", ".join(data["packs"]["ids"]),
    ))
    lines.append("MINDSCAPE: %d entries" % data["mindscape"]["entries"])
    lines.append("SUBSTRATE: %d entries" % data["substrate"]["entries"])
    lines.append("METRICS: %d symbolic keys" % data["metrics"]["keys"])
    lines.append("GEOMETRY: %d shapes across %d scans" % (data["geometry"]["count"], data["geometry"]["scans"]))
    lines.append("PLACESTATE: %d symbolic place states" % data["placestate"]["entries"])
    lines.append("LONGEVITY: %d entries; 0 verified immortality; 0 verified resurrection" % data["longevity"]["entries"])
    lines.append("MAGIC: %d entries; history, belief, and culture only" % data["magic"]["entries"])
    lines.append("ATLAS EXPANSION: %d derived geometry, layer, threshold, mode, surface, and domain entries" % data["atlas_expansion"]["entries"])
    lines.append("")
    lines.append("TOPICS")
    for name, row in data["topics"].items():
        lines.append("  - %s: %s" % (name, ", ".join("%s=%s" % (key, value) for key, value in row.items())))
    lines.append("")
    lines.append("SHADOW TRIANGLE (symbolic)")
    shadow = data["shadow_triangle"]
    lines.append("  - shadows: coherence=%.2f energy=%.2f veil=%.2f" % (
        shadow["shadows"]["coherence"], shadow["shadows"]["energy"], shadow["shadows"]["veil"],
    ))
    lines.append("  - area=%.4f light=%.2f light_ratio=%.2f decay=%.2f cycles=%d light_ratio_decay=%.4f" % (
        shadow["triangle_area"], shadow["light"], shadow["light_ratio"],
        shadow["decay"], shadow["cycles"], shadow["light_ratio_decay"],
    ))
    lines.append("SCHUMANN: %.2f-%.2f Hz (physical Earth-ionosphere reference; not brainwaves or consciousness)" % (
        data["schumann"]["fundamental_hz"], data["schumann"]["modes"][-1]["hz"],
    ))
    lines.append("SCAN NOTES: %d local notes" % data["notes"]["count"])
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
