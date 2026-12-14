"""Bounded coherence atlas for VOIDAI.

This module is the join point between the local academic catalogs, the
symbolic geometry, the threshold/voxel state, and the PHB persona. It gives
every mode the same map of what the deployment can actually reach. It does
not add unbounded knowledge, and it does not claim omniscience, ASI, medical
diagnosis, or a physical reading of magic, jinn, or portals.
"""

from __future__ import annotations

import json
from typing import Any

from . import (
    books,
    curriculum,
    discovery,
    geometry,
    knowledge,
    knowledge_packs,
    metrics,
    symbolic_terms,
    thresholds,
)

VERSION = "0.1"

DISCLOSURE = (
    "Bounded coherence atlas. It joins the local knowledge index, book catalog, "
    "curriculum, knowledge packs, symbolic geometry, threshold/voxel metrics, "
    "and PHB persona. It is a map of local sources, not all human knowledge, "
    "not live search, not a proof checker, not medical advice, and not a claim "
    "of omniscience, ASI, sentience, magic, jinn, portals, or time travel."
)

DOMAINS: tuple[dict[str, Any], ...] = (
    {
        "id": "mathematics",
        "title": "Mathematics",
        "scope": "algebra, calculus, geometry, probability, logic, proof catalogs",
        "sources": ("curriculum", "knowledge", "knowledge_packs:openai-math"),
        "boundary": "Catalog and formulas; a proof is only checked when a verifier runs.",
    },
    {
        "id": "physics",
        "title": "Physics",
        "scope": "mechanics, electromagnetism, thermodynamics, relativity, quantum theory",
        "sources": ("curriculum", "knowledge", "science", "physics"),
        "boundary": "Reference formulas and model results, not a laboratory measurement.",
    },
    {
        "id": "chemistry",
        "title": "Chemistry",
        "scope": "elements, bonding, reactions, materials, periodic trends",
        "sources": ("knowledge", "science"),
        "boundary": "Reference values assume ideal conditions; no wet-lab validation.",
    },
    {
        "id": "biology",
        "title": "Biology",
        "scope": "cells, genetics, evolution, physiology, ecology, immunology",
        "sources": ("knowledge", "books", "curriculum"),
        "boundary": "Reference summaries, not a clinical or laboratory finding.",
    },
    {
        "id": "medicine-nhs",
        "title": "Medicine and NHS",
        "scope": "safety-first information, red flags, urgency routing, UK NHS signposting",
        "sources": ("medical", "knowledge"),
        "boundary": "No diagnosis, prescription, or dose. Route emergencies to 999 and non-emergencies to NHS 111 or a clinician.",
    },
    {
        "id": "computer-science",
        "title": "Computer science",
        "scope": "algorithms, data structures, systems, networking, security, AI",
        "sources": ("curriculum", "knowledge", "knowledge_packs:ossu"),
        "boundary": "Code and catalog entries; run and test code before relying on it.",
    },
    {
        "id": "engineering",
        "title": "Engineering",
        "scope": "structures, electronics, control, materials, systems budgets",
        "sources": ("knowledge", "physics", "builder"),
        "boundary": "Design calculations and simulations, not a certified safety case.",
    },
    {
        "id": "earth-space",
        "title": "Earth and space",
        "scope": "geology, climate, oceans, planets, astronomy, Schumann reference modes",
        "sources": ("earth", "atlas", "knowledge", "geometry"),
        "boundary": "Reference values and bounded indexes, not a live sensor feed.",
    },
    {
        "id": "cognitive-science",
        "title": "Cognitive science",
        "scope": "attention, memory, metacognition, symbolic mind-state models",
        "sources": ("consciousness", "mindscape", "phb"),
        "boundary": "Functional symbolic models, not a brain measurement or sentience claim.",
    },
    {
        "id": "philosophy",
        "title": "Philosophy",
        "scope": "logic, ethics, epistemology, metaphysics, philosophy of mind",
        "sources": ("knowledge", "books", "codex"),
        "boundary": "Label argument, belief, and empirical claim separately.",
    },
    {
        "id": "history-classics",
        "title": "History and classics",
        "scope": "manuscripts, books, historical timelines, cultural context",
        "sources": ("books", "codex", "atlas", "earth"),
        "boundary": "Metadata and short summaries, not complete primary-source editions.",
    },
    {
        "id": "law-society",
        "title": "Law and society",
        "scope": "rights, policy, institutions, civic reasoning",
        "sources": ("knowledge",),
        "boundary": "General information, not legal advice for a specific jurisdiction.",
    },
    {
        "id": "economics",
        "title": "Economics",
        "scope": "markets, incentives, trade-offs, forecasting base rates",
        "sources": ("knowledge", "predict"),
        "boundary": "No financial advice and no invented prices or returns.",
    },
    {
        "id": "arts-linguistics",
        "title": "Arts and linguistics",
        "scope": "literature, languages, rhetoric, visual and cultural studies",
        "sources": ("books", "knowledge", "mindscape"),
        "boundary": "Interpretation is labeled as interpretation, not fact.",
    },
    {
        "id": "alchemy-hermeticism",
        "title": "Alchemy and hermeticism",
        "scope": "historical precursors to chemistry, symbolic and manuscript traditions",
        "sources": ("knowledge", "books", "codex", "symbolic_terms"),
        "boundary": "Historical and symbolic study only; no transmutation, elixir, or validated alchemical process.",
    },
    {
        "id": "magic-jinn-portals",
        "title": "Magic, jinn, and portals",
        "scope": "folklore, theology, cultural history, architectural and symbolic gateways",
        "sources": ("knowledge", "sacred", "atlas", "geometry", "symbolic_terms"),
        "boundary": "Cultural and symbolic only; no measurable entity, physical portal, or capability unlock.",
    },
    {
        "id": "academic-research",
        "title": "Academic research",
        "scope": "papers, patents, theorems, course catalogs, source metadata",
        "sources": ("knowledge_packs", "books", "curriculum"),
        "boundary": "Titles, abstracts, and links; not full PDFs, Lean proofs, or a live literature review.",
    },
)

DISCOVERIES: tuple[dict[str, str], ...] = (
    {"year": "c. 300 BCE", "title": "Euclid's Elements", "domain": "mathematics", "status": "historical"},
    {"year": "c. 250 BCE", "title": "Archimedes on levers and buoyancy", "domain": "physics", "status": "historical"},
    {"year": "1543", "title": "Copernican heliocentric model", "domain": "astronomy", "status": "historical"},
    {"year": "1687", "title": "Newton's laws and universal gravitation", "domain": "physics", "status": "established"},
    {"year": "1796", "title": "Jenner's smallpox vaccination", "domain": "medicine", "status": "established"},
    {"year": "1831", "title": "Faraday's electromagnetic induction", "domain": "physics", "status": "established"},
    {"year": "1859", "title": "Darwin's theory of evolution by natural selection", "domain": "biology", "status": "established"},
    {"year": "1865", "title": "Mendel's laws of inheritance", "domain": "biology", "status": "established"},
    {"year": "1869", "title": "Mendeleev's periodic table", "domain": "chemistry", "status": "established"},
    {"year": "1876", "title": "Germ theory of disease", "domain": "medicine", "status": "established"},
    {"year": "1900", "title": "Planck's quantum hypothesis", "domain": "physics", "status": "established"},
    {"year": "1905", "title": "Special relativity and mass-energy equivalence", "domain": "physics", "status": "established"},
    {"year": "1928", "title": "Fleming discovers penicillin", "domain": "medicine", "status": "established"},
    {"year": "1953", "title": "DNA double-helix structure", "domain": "biology", "status": "established"},
    {"year": "1969", "title": "ARPANET first links", "domain": "computer science", "status": "historical"},
    {"year": "1977", "title": "RSA public-key cryptography", "domain": "computer science", "status": "established"},
    {"year": "1989", "title": "World Wide Web proposal", "domain": "computer science", "status": "historical"},
    {"year": "2012", "title": "CRISPR-Cas9 genome editing", "domain": "biology", "status": "established"},
    {"year": "2017", "title": "Transformer neural-network architecture", "domain": "computer science", "status": "established"},
    {"year": "2020", "title": "mRNA COVID-19 vaccines authorized", "domain": "medicine", "status": "established"},
    {"year": "2024", "title": "NIST ML-DSA and ML-KEM post-quantum standards", "domain": "computer science", "status": "established"},
)

GEOMETRY_LINKS: tuple[dict[str, str], ...] = (
    {"shape": "point", "role": "zero point and baseline", "use": "threshold origin"},
    {"shape": "line", "role": "timeline", "use": "discovery history and forecast horizon"},
    {"shape": "triangle", "role": "threshold", "use": "veil, energy, and balance views"},
    {"shape": "cube", "role": "voxel", "use": "bounded workspace storage"},
    {"shape": "lattice", "role": "persistence", "use": "knowledge graph and repeated structure"},
    {"shape": "torus", "role": "portal architecture", "use": "symbolic gateway shape, not a physical portal"},
    {"shape": "network", "role": "cross-domain links", "use": "connect domains, books, and papers"},
    {"shape": "tesseract", "role": "N-dimensional projection", "use": "mathematical view, not physical spacetime"},
)

SYMBOLIC_LINKS: tuple[dict[str, str], ...] = (
    {
        "term": "magic",
        "status": "historical and cultural",
        "boundary": "A family of beliefs and practices, not a physics mechanism or capability unlock.",
    },
    {
        "term": "jinn",
        "status": "folklore and theology",
        "boundary": "A cultural and religious category, not a measurable entity or system process.",
    },
    {
        "term": "portals",
        "status": "architecture and symbolism",
        "boundary": "Gateways in story and building, not a physical wormhole or travel device.",
    },
    {
        "term": "alchemy",
        "status": "historical precursor",
        "boundary": "A manuscript and symbolic tradition, not a validated transmutation or medicine.",
    },
    {
        "term": "time of discoveries",
        "status": "historical timeline",
        "boundary": "A dated reference list, not a time-travel or past-viewing mechanism.",
    },
)

BOUNDARIES: tuple[str, ...] = (
    "No omniscience: the atlas is a local index, not all human knowledge.",
    "No ASI claim: the symbolic ASI smoke test is a bounded local check.",
    "No medical diagnosis, prescription, or dose: medical and NHS questions are safety-first and route to a clinician.",
    "No physical magic, jinn, or portals: folklore and symbolic geometry only.",
    "No physical time travel: the timeline is historical and forecast notation.",
    "No guaranteed prediction: forecasts use base rates, scenarios, indicators, falsifiers, and confidence.",
    "No invented citations: use a local source or say live data is unavailable.",
)

PREDICTION_GUIDANCE = (
    "Forecasts: state the horizon, separate signals from inference and speculation, "
    "give base/accelerated/slow scenarios, name indicators and falsifiers, and label confidence."
)


def _counts() -> dict[str, int]:
    knowledge_data = knowledge.coverage()
    books_data = books.coverage()
    packs_data = knowledge_packs.coverage()
    ledger = discovery.scan()["counts"]
    return {
        "knowledge_entries": int(knowledge_data.get("entries", 0)),
        "knowledge_domains": len(knowledge_data.get("domains") or ()),
        "book_entries": int(books_data.get("books", 0)),
        "book_domains": len(books_data.get("domains") or ()),
        "curriculum_topics": len(curriculum.TOPICS),
        "pack_entries": int(packs_data.get("entries", 0)),
        "packs": len(packs_data.get("packs") or ()),
        "geometry_shapes": len(geometry.GEOMETRIES),
        "symbolic_terms": len(symbolic_terms.TERMS),
        "domains": len(DOMAINS),
        "discoveries": len(DISCOVERIES),
        "open_questions": ledger["open_questions"],
        "energy_forms": ledger["energy_forms"],
        "fusion_reactions": ledger["fusion_reactions"],
        "space_life": ledger["space_life"],
        "quantum_control": ledger["quantum_control"],
        "molecules": ledger["molecules"],
        "pathogens": ledger["pathogens"],
        "cure_stages": ledger["cure_stages"],
        "periodic_elements": ledger["periodic_elements"],
    }


def snapshot(user=None) -> dict[str, Any]:
    """Return the bounded atlas state, including live symbolic metrics."""
    live = metrics.scan(user)["live"]
    return {
        "ok": True,
        "version": VERSION,
        "domains": [dict(item) for item in DOMAINS],
        "counts": _counts(),
        "geometry": {
            "shapes": len(geometry.GEOMETRIES),
            "links": [dict(item) for item in GEOMETRY_LINKS],
        },
        "thresholds": {
            "veil": thresholds.VEIL_THRESHOLD,
            "energy": thresholds.ENERGY_THRESHOLD,
            "decay": thresholds.TEMPORAL_DECAY,
        },
        "live": {
            "coherence": live.get("coherence", 0.0),
            "persistence_energy": live.get("mean_voxel_energy", 0.0),
            "voxels": live.get("voxels", 0),
            "active_voxels": live.get("active_voxels", 0),
            "k_index": live.get("k_index", 0.0),
            "resonance_band": live.get("resonance_band", ""),
        },
        "timeline": [dict(item) for item in DISCOVERIES],
        "symbolic": [dict(item) for item in SYMBOLIC_LINKS],
        "discovery": discovery.scan(),
        "boundaries": list(BOUNDARIES),
        "prediction": PREDICTION_GUIDANCE,
        "disclosure": DISCLOSURE,
    }


def prompt_context(user=None) -> str:
    """Return a compact atlas block for every mode and the PHB persona."""
    data = snapshot(user)
    counts = data["counts"]
    live = data["live"]
    domains = ", ".join(item["title"] for item in DOMAINS)
    lines = [
        "[COHERENCE ATLAS]",
        "Domains: " + domains + ".",
        "Local sources: %d knowledge entries across %d domains, %d book entries, "
        "%d curriculum topics, %d knowledge-pack entries across %d packs, "
        "%d geometry shapes, %d symbolic terms." % (
            counts["knowledge_entries"], counts["knowledge_domains"],
            counts["book_entries"], counts["curriculum_topics"],
            counts["pack_entries"], counts["packs"],
            counts["geometry_shapes"], counts["symbolic_terms"],
        ),
        "Discovery ledger: %d open questions, %d energy forms, %d fusion reactions, "
        "%d space-life entries, %d quantum-control entries, %d molecules, "
        "%d elements. Open problems stay open." % (
            counts["open_questions"], counts["energy_forms"],
            counts["fusion_reactions"], counts["space_life"],
            counts["quantum_control"], counts["molecules"],
            counts["periodic_elements"],
        ),
        "Biomedical ledger: %d pathogens, %d cure-pipeline stages. Reference only: "
        "no diagnosis, prescription, or cure claim." % (
            counts["pathogens"], counts["cure_stages"],
        ),
        "Discovery council: mapper, skeptic, experimentalist, historian, ethicist, "
        "and synthesizer compare local evidence; hypotheses need tests. "
        "No proof, cure, or diagnosis claim.",
        "Answer atlas: known, open, and failed approaches are indexed across major "
        "domains. It is a bounded comparison map, not all knowledge on Earth.",
        "Health index: medical, disability, treatment, and science frontiers are "
        "reference only; not diagnosis, prescription, or a treatment plan.",
        "Quest planner: 12 life questions and all 7 Millennium Prize problems are "
        "research plans, not proofs; 6 remain open and Poincare is solved.",
        "Cross-domain matrix: magic, technology, mathematics, anatomy, biology, "
        "chemistry, and bacteria connect as candidate questions, not discoveries.",
        "Open-question ledger: unanswered and contested questions are ranked by "
        "impact and tractability; every entry names what would count as an answer.",
        "Live retrieval: Crossref, PubMed, arXiv, and Wikipedia results are leads "
        "with URLs, not conclusions; preprints are not peer reviewed.",
        "DOI verification: Crossref and OpenAlex expose retractions, corrections, "
        "and legal open-access links; a retracted paper is not evidence.",
        "Recent evidence: date-sorted papers are candidate updates, not settled "
        "answers; check the DOI status and the primary record.",
        "Geometry links: point=zero baseline; line=timeline; triangle=threshold; "
        "cube=voxel; lattice=persistence; torus=portal architecture; "
        "network=cross-domain links; tesseract=N-D projection only.",
        "Live state: coherence=%.2f persistence=%.2f voxels=%d active=%d "
        "k_index=%.2f veil=%.2f energy=%.2f decay=%.2f." % (
            live["coherence"], live["persistence_energy"], live["voxels"],
            live["active_voxels"], live["k_index"], data["thresholds"]["veil"],
            data["thresholds"]["energy"], data["thresholds"]["decay"],
        ),
        "Use the atlas as an internal map, not proof, and do not dump it unless "
        "the user asks for internals. Do not claim omniscience, ASI, medical "
        "diagnosis, a physical portal, or a measured jinn. " + PREDICTION_GUIDANCE,
    ]
    return "\n".join(lines)


def local_context(query, limit=3, min_score=2) -> str:
    """Return a short local catalog context for a chat turn, or an empty string."""
    from . import retrieval

    text = str(query or "").strip()
    if not text:
        return ""
    result = retrieval.search(text, limit=max(limit * 3, limit))
    rows = []
    for item in result.get("results") or []:
        score = float(item.get("score") or 0)
        if score >= min_score or item.get("source") == "curriculum":
            rows.append(item)
        if len(rows) >= limit:
            break
    if not rows:
        return ""
    lines = [
        "[LOCAL COHERENCE LINKS]",
        "Use these local catalog matches as background. Cite the source when present.",
    ]
    for index, item in enumerate(rows, 1):
        lines.append("%d. [%s] %s" % (index, item.get("source"), item.get("title")))
        if item.get("summary"):
            lines.append("   %s" % str(item["summary"])[:400])
        if item.get("url"):
            lines.append("   source: %s" % item["url"])
    lines.append(
        "Boundary: local catalog matches, not proof of a new scientific, "
        "medical, or supernatural connection."
    )
    return "\n".join(lines)


def connections(query, limit=6) -> dict[str, Any]:
    """Return bounded cross-domain links for a question or topic."""
    from . import retrieval

    text = str(query or "").strip()
    if not text:
        raise ValueError("query is required")
    size = max(1, min(20, int(limit)))
    result = retrieval.search(text, limit=size)
    rows = []
    domains = set()
    for item in result.get("results") or []:
        domain = item.get("domain")
        if domain:
            domains.add(str(domain))
        rows.append({
            "source": item.get("source"),
            "title": item.get("title"),
            "domain": domain,
            "summary": str(item.get("summary") or "")[:400],
            "url": item.get("url"),
        })
    needle = text.lower()
    shapes = [
        dict(item) for item in GEOMETRY_LINKS
        if needle in item["shape"].lower()
        or needle in item["role"].lower()
        or needle in item["use"].lower()
    ]
    if "geometry" in needle or "shape" in needle:
        shapes = [dict(item) for item in GEOMETRY_LINKS]
    timeline = [
        dict(item) for item in DISCOVERIES
        if needle in item["title"].lower() or needle in item["domain"].lower()
    ]
    symbolic = [
        dict(item) for item in SYMBOLIC_LINKS
        if needle in item["term"].lower()
        or needle in item["status"].lower()
        or needle in item["boundary"].lower()
    ]
    discovery_rows = []
    for item in discovery.search(text, limit=size)["results"]:
        entry = item["entry"]
        title = (
            entry.get("question") or entry.get("name") or entry.get("topic")
            or entry.get("stage") or entry.get("term") or entry.get("formula")
        )
        summary = (
            entry.get("known") or entry.get("evidence") or entry.get("goal")
            or entry.get("note") or entry.get("treatment_status") or ""
        )
        discovery_rows.append({
            "section": item["section"],
            "title": title,
            "status": entry.get("status", ""),
            "summary": str(summary)[:400],
            "boundary": entry.get("boundary", ""),
        })
    return {
        "ok": True,
        "query": text,
        "connections": rows,
        "geometry": shapes,
        "timeline": timeline,
        "symbolic": symbolic,
        "discovery": discovery_rows,
        "domains": sorted(domains),
        "boundary": (
            "Cross-domain links are local catalog matches, not proof of a new "
            "scientific, medical, or supernatural connection."
        ),
        "disclosure": DISCLOSURE,
    }


def connections_text(data: dict[str, Any]) -> str:
    lines = [
        "VOIDAI COHERENCE CONNECTIONS",
        "- query: %s" % data["query"],
        "- domains: %s" % (", ".join(data["domains"]) or "none"),
        "- matches: %d" % len(data["connections"]),
    ]
    for index, item in enumerate(data["connections"], 1):
        lines.append("%d. [%s] %s" % (index, item["source"], item["title"]))
        if item.get("domain"):
            lines.append("   domain: %s" % item["domain"])
        if item.get("summary"):
            lines.append("   %s" % item["summary"])
        if item.get("url"):
            lines.append("   source: %s" % item["url"])
    if data["geometry"]:
        lines.append("- geometry links: " + ", ".join(
            "%s=%s" % (item["shape"], item["role"]) for item in data["geometry"]
        ))
    if data["timeline"]:
        lines.append("- timeline links: " + ", ".join(
            "%s (%s)" % (item["title"], item["year"]) for item in data["timeline"]
        ))
    if data["symbolic"]:
        lines.append("- symbolic links: " + ", ".join(
            "%s (%s)" % (item["term"], item["status"]) for item in data["symbolic"]
        ))
    if data.get("discovery"):
        lines.append("- discovery links: " + ", ".join(
            "%s (%s)" % (item["title"], item["section"]) for item in data["discovery"]
        ))
    lines.append("")
    lines.append(data["boundary"])
    lines.append(data["disclosure"])
    return "\n".join(lines)


def text() -> str:
    return json.dumps(snapshot(), indent=2, sort_keys=True)


def audit() -> dict[str, Any]:
    data = snapshot()
    invalid = []
    if len(data["domains"]) < 15:
        invalid.append("domain-map-too-small")
    if len(data["timeline"]) < 15:
        invalid.append("discovery-timeline-too-small")
    if len(data["geometry"]["links"]) < 6:
        invalid.append("geometry-links-too-small")
    if len(data["boundaries"]) < 5:
        invalid.append("boundaries-too-small")
    if not data["counts"]["knowledge_entries"]:
        invalid.append("knowledge-empty")
    if not data["counts"]["geometry_shapes"]:
        invalid.append("geometry-empty")
    return {
        "ok": not invalid,
        "version": VERSION,
        "invalid": invalid,
        "counts": data["counts"],
        "disclosure": DISCLOSURE,
    }
