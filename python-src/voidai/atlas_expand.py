"""Derived expansion index for the atlas.

The base atlas stores catalog entries. This module derives additional read-only
entries from the live symbolic surfaces: geometry families and timelines, PHB
layers and circuits, veil/energy/threshold settings, Vitruvian and vortex
views, modes, and forecast domains. It is a reference index, not a physical
measurement, not a portal, and not a consciousness unlock.
"""

from __future__ import annotations

import re
from typing import Any

from . import geometric, geometry, phb, predict, thresholds

DISCLOSURE = (
    "Derived atlas expansion. Entries describe local symbolic modules, modes, "
    "geometry families, layers, thresholds, and forecast domains. They are not "
    "physical measurements, not magic, not a portal, not a secret key, and not "
    "evidence of consciousness or superintelligence."
)

SOURCE_BASE = "https://github.com/jvoidial/void-ai-apk/blob/main/"

GEOMETRY_URL = SOURCE_BASE + "python-src/voidai/geometry.py"
GEOMETRIC_URL = SOURCE_BASE + "python-src/voidai/geometric.py"
ENGINE_URL = SOURCE_BASE + "python-src/voidai/engine.py"
PHB_URL = SOURCE_BASE + "python-src/voidai/phb.py"
THRESHOLDS_URL = SOURCE_BASE + "python-src/voidai/thresholds.py"
MODES_URL = SOURCE_BASE + "python-src/voidai/phb.py"
METRICS_URL = SOURCE_BASE + "python-src/voidai/metrics.py"
PREDICT_URL = SOURCE_BASE + "python-src/voidai/predict.py"
GEOMETRIC_GATES = {
    "polygon": "always open",
    "rosette": "THIN veil",
    "spiral": "signal >= 0",
    "lattice": "stability >= 1.0",
    "cymatic": "energy >= threshold",
    "hyper": "signal >= 0",
    "helix": "stability >= 1.0",
    "vortex": "energy >= threshold",
    "poly": "stability >= 1.0",
    "labyrinth": "coherence >= 0.5",
}


def _row(
    entry_id: str,
    title: str,
    category: str,
    summary: str,
    keywords: tuple[str, ...],
    url: str,
    claim: str = "symbolic",
) -> dict[str, Any]:
    return {
        "id": entry_id,
        "title": title,
        "category": category,
        "claim": claim,
        "summary": " ".join(summary.split()),
        "keywords": keywords,
        "url": url,
    }


def geometry_entries() -> list[dict[str, Any]]:
    rows = []
    for item in geometry.GEOMETRIES:
        scans = [
            name for name, ids in geometry.SCAN_GEOMETRY.items()
            if item["id"] in ids
        ]
        summary = (
            "%s Dimensions: %d. Family: %s. Symbolic scan use: %s. "
            "This is a geometry label, not a field measurement or magic shape."
            % (
                item["summary"], item["dimensions"], item["family"],
                ", ".join(scans) or "none",
            )
        )
        rows.append(_row(
            "geometry:" + item["id"], "Geometry: " + item["title"],
            "geometry", summary,
            tuple(dict.fromkeys(("geometry", item["id"], item["family"], "timeline", "state") + tuple(scans))),
            GEOMETRY_URL,
        ))
    for section, ids in geometry.SCAN_GEOMETRY.items():
        rows.append(_row(
            "geometry:scan:" + section, "Geometry scan: " + section,
            "geometry",
            "The %s scan maps to %s. The mapping is symbolic and deterministic."
            % (section, ", ".join(ids)),
            ("geometry", "scan", section) + tuple(ids), GEOMETRY_URL,
        ))
    for family in geometric.FAMILIES:
        rows.append(_row(
            "geometry:family:" + family, "Generative geometry family: " + family,
            "geometry",
            "Deterministic family %s. Gate: %s. It builds a symbolic figure from a "
            "seed, tick, state, and model; it is not physics, DNA, plasma, or a "
            "measurement."
            % (family, GEOMETRIC_GATES.get(family, "state gate")),
            ("geometry", "geometric", "family", family, "timeline", "state"),
            GEOMETRIC_URL,
        ))
    return rows


def layer_entries() -> list[dict[str, Any]]:
    labels = {
        "coherence": "mean layer amplitude and global pacing",
        "reflex": "fast deterministic gating",
        "working": "short-term online context",
        "circuit": "reasoning circuit selection",
        "intent": "goal and task tracking across turns",
        "narrative": "continuity with the previous session",
    }
    rows = [
        _row(
            "layer:" + name, "PHB layer: " + name, "layers",
            "%s. PHB is a symbolic style and control guide, not physiology, "
            "medicine, or a consciousness measurement." % labels.get(name, "symbolic layer"),
            ("phb", "layer", name, "coherence", "narrative", "timeline"),
            ENGINE_URL,
        )
        for name in phb.LAYERS
    ]
    rows.extend(
        _row(
            "circuit:" + name, "PHB circuit: " + name, "layers",
            "Reasoning-circuit label %s. It tunes pacing and style; it is not a "
            "physical circuit or an intelligence score." % name,
            ("phb", "circuit", name, "reasoning"), PHB_URL,
        )
        for name in phb.CIRCUITS
    )
    return rows


def threshold_entries() -> list[dict[str, Any]]:
    values = (
        ("veil", "veil threshold", thresholds.VEIL_THRESHOLD,
         "attention gate; a thin veil allows broadcast"),
        ("energy", "energy threshold", thresholds.ENERGY_THRESHOLD,
         "symbolic energy gate; not physical energy"),
        ("decay", "temporal decay", thresholds.TEMPORAL_DECAY,
         "bounded decay per cycle; not time dilation"),
        ("narrative", "narrative bound", 16,
         "maximum retained narrative entries; a memory bound"),
        ("voxel", "voxel limit", 3,
         "symbolic workspace voxel bound; not a brain scan"),
    )
    return [
        _row(
            "threshold:" + key, "Threshold: " + title, "thresholds",
            "%s = %s. %s. It is a local control setting, not a physical constant."
            % (title, value, note),
            ("threshold", "kpi", "veil", "energy", "decay", "voxel", key),
            THRESHOLDS_URL,
        )
        for key, title, value, note in values
    ]


def mode_entries() -> list[dict[str, Any]]:
    return [
        _row(
            "mode:" + name, "VOIDAI mode: " + name, "modes",
            "Mode instruction: %s Circuit emphasis: %s. A mode changes routing and "
            "style; it is not a separate intelligence or a hidden capability."
            % (text, " + ".join(phb.MODE_CIRCUITS.get(name, ()))),
            ("mode", name, "routing", "phb") + tuple(phb.MODE_CIRCUITS.get(name, ())),
            MODES_URL,
        )
        for name, text in phb.MODES.items()
    ]


def surface_entries() -> list[dict[str, Any]]:
    return [
        _row(
            "surface:phb", "PHB system AI", "surfaces",
            "PHB is the symbolic human-agent layer: six layers, five circuits, "
            "mode routing, and continuity. It is a style and control model, not "
            "sentience, biology, or a medical claim.",
            ("phb", "system", "ai", "layers", "circuits", "modes"), PHB_URL,
        ),
        _row(
            "surface:vitruvian", "Vitruvian view", "surfaces",
            "The Vitruvian gate is a symbolic view of coherence and stability. "
            "It is not anatomy, a physical ratio, or a consciousness test.",
            ("vitruvian", "virtuvian", "geometry", "coherence", "stability", "gate"),
            THRESHOLDS_URL,
        ),
        _row(
            "surface:vortex", "Vortex / Godcode packet", "surfaces",
            "Vortex, Vitruvian, Godcode, and Codex are aliases for one symbolic "
            "packet. They are not physics, quantum states, or a portal.",
            ("vortex", "godcode", "vitruvian", "codex", "phb", "energy"),
            ENGINE_URL,
        ),
        _row(
            "surface:energy", "Energy and veil", "surfaces",
            "Energy, veil, coherence, and decay are symbolic control metrics. "
            "They are not measured physical energy, a biofield, or a magic force.",
            ("energy", "veil", "coherence", "decay", "threshold", "kpi"),
            METRICS_URL,
        ),
        _row(
            "surface:ai", "System AI and model surfaces", "surfaces",
            "The system supports local symbolic surfaces and optional remote model "
            "routes. A model route is not sentience, and no route grants hidden "
            "knowledge or a real unlock.",
            ("ai", "system", "model", "worker", "sdk", "modes"), MODES_URL,
        ),
        _row(
            "surface:atlas", "Atlas reader", "surfaces",
            "atlas.read() returns the base atlas, custom entries, and this derived "
            "expansion. It is bounded and local; it is not live search or "
            "omniscience.",
            ("atlas", "read", "timeline", "entries", "search"), SOURCE_BASE + "python-src/voidai/atlas.py",
        ),
    ]



def science_entries() -> list[dict[str, Any]]:
    rows = [
        _row(
            "science:hydrogen", "Hydrogen", "chemistry",
            "Hydrogen is the lightest chemical element and the most abundant in the "
            "universe. It is a real atom and an energy carrier, not a free-energy "
            "source or a hidden portal.",
            ("hydrogen", "h2", "element", "chemistry", "energy", "matter", "collider"),
            "https://en.wikipedia.org/wiki/Hydrogen", "science",
        ),
        _row(
            "science:particle-collider", "Particle collider", "physics",
            "A particle collider accelerates charged particles to high energy and "
            "collides them so detectors can study the products. It is an instrument, "
            "not a portal, and a collision is not a consciousness event.",
            ("particle", "collider", "accelerator", "cern", "lhc", "hydrogen", "detector"),
            "https://en.wikipedia.org/wiki/Particle_collider", "science",
        ),
        _row(
            "science:antimatter", "Antimatter", "physics",
            "Antimatter is matter made of antiparticles. It annihilates with matter "
            "and releases energy; it is not shadow matter, a free-energy source, or a "
            "symbolic key.",
            ("antimatter", "anti-matter", "antiparticle", "annihilation", "matter",
             "energy", "physics"),
            "https://en.wikipedia.org/wiki/Antimatter", "science",
        ),
        _row(
            "science:dark-matter", "Dark matter", "physics",
            "Dark matter is the name for the unseen mass inferred from gravity in "
            "galaxies and cosmology. Its particle nature is not established. It is "
            "not consciousness, a portal, or a hidden energy field.",
            ("dark matter", "dark-matter", "matter", "gravity", "cosmology",
             "astronomy", "physics"),
            "https://en.wikipedia.org/wiki/Dark_matter", "science",
        ),
        _row(
            "science:virus", "Virus", "biology",
            "A virus is a small infectious agent that replicates inside host cells. "
            "Viruses cause many diseases, but they are not all alike and there is no "
            "single cure. This entry is a reference, not a diagnosis.",
            ("virus", "viruses", "viral", "infection", "pathogen", "disease",
             "vaccine", "antiviral"),
            "https://en.wikipedia.org/wiki/Virus", "medicine",
        ),
        _row(
            "science:disease", "Disease", "medicine",
            "Disease is a broad term for a disorder of structure or function. Causes, "
            "diagnosis, treatment, and outcomes vary widely. This entry does not "
            "diagnose or prescribe, and it is not a complete disease index.",
            ("disease", "diseases", "illness", "disorder", "diagnosis", "treatment",
             "medicine", "health"),
            "https://en.wikipedia.org/wiki/Disease", "medicine",
        ),
        _row(
            "science:cure", "Cure", "medicine",
            "A cure removes or reverses a condition. Evidence standards vary by "
            "condition, and there is no universal cure for all diseases. Seek a "
            "qualified clinician for personal advice; this entry is not treatment.",
            ("cure", "cures", "treatment", "therapy", "remission", "medicine",
             "health", "answers"),
            "https://en.wikipedia.org/wiki/Cure", "medicine",
        ),
        _row(
            "science:vaccine", "Vaccine", "medicine",
            "A vaccine trains the immune system to recognise a pathogen. It is "
            "usually prevention, not a cure for an existing infection. Safety and "
            "effectiveness vary by vaccine and population.",
            ("vaccine", "vaccines", "vaccination", "immunity", "prevention",
             "virus", "disease", "medicine"),
            "https://en.wikipedia.org/wiki/Vaccine", "medicine",
        ),
        _row(
            "science:antibiotic", "Antibiotic", "medicine",
            "An antibiotic treats bacterial infections, not viral infections. "
            "Resistance is a real constraint. This is reference information, not a "
            "prescription.",
            ("antibiotic", "antibiotics", "bacteria", "infection", "resistance",
             "virus", "disease", "medicine"),
            "https://en.wikipedia.org/wiki/Antibiotic", "medicine",
        ),
        _row(
            "science:mathematics", "Mathematics", "mathematics",
            "Mathematics studies number, structure, space, and change. Search also "
            "finds this entry under maths, math, algebra, calculus, geometry, and "
            "statistics. It is not a proof of every claim.",
            ("mathematics", "maths", "math", "algebra", "calculus", "geometry",
             "statistics", "proof"),
            "https://en.wikipedia.org/wiki/Mathematics", "science",
        ),
        _row(
            "science:schumann", "Schumann resonance modes", "physics",
            "Schumann resonances are measured Earth-ionosphere cavity modes near "
            "7.83, 14.3, 20.8, 27.3, and 33.8 Hz. They are a physical reference, not "
            "brainwaves, a mind signal, or a consciousness measurement.",
            ("schumann", "resonance", "earth", "ionosphere", "frequency",
             "7.83", "reference"),
            "https://en.wikipedia.org/wiki/Schumann_resonances", "science",
        ),
        _row(
            "science:kpi", "KPI control metric", "symbolic",
            "KPI means key performance indicator. In VOIDAI it labels local control "
            "checks such as coherence, persistence, thresholds, resonance, and "
            "freshness. It is not a physical measurement or an intelligence score.",
            ("kpi", "metric", "coherence", "persistence", "threshold", "resonance",
             "energy", "voxel"),
            "https://en.wikipedia.org/wiki/Performance_indicator", "symbolic",
        ),
        _row(
            "science:chaos", "Chaos theory", "mathematics",
            "Chaos theory studies deterministic systems whose small differences in "
            "initial conditions grow quickly. The Lorenz attractor is a standard "
            "example. Chaos is not randomness, magic, or a hidden message.",
            ("chaos", "chaos theory", "lorenz", "attractor", "nonlinear",
             "deterministic", "mathematics", "physics"),
            "https://en.wikipedia.org/wiki/Chaos_theory", "science",
        ),
        _row(
            "science:radio-frequency", "Radio frequency", "physics",
            "Radio frequency (RF) is the part of the electromagnetic spectrum used "
            "for radio, television, radar, Wi-Fi, and many medical devices. It is "
            "not a mind-control signal or a universal healing frequency.",
            ("rf", "radio", "radio frequency", "frequency", "spectrum",
             "electromagnetic", "wireless", "space", "communications"),
            "https://en.wikipedia.org/wiki/Radio_frequency", "science",
        ),
        _row(
            "science:frequency", "Frequency", "physics",
            "Frequency is the number of cycles per second, measured in hertz. It "
            "applies to sound, radio, light, and other waves. The VOIDAI resonance "
            "band is symbolic, not a physical frequency in hertz.",
            ("frequency", "frequencies", "hertz", "hz", "wave", "spectrum",
             "radio", "sound", "light", "space", "schumann"),
            "https://en.wikipedia.org/wiki/Frequency", "science",
        ),
        _row(
            "science:decoding", "Decoding and decipherment", "concepts",
            "Decoding turns an encoded signal or text into a readable form. "
            "Cryptanalysis, genetics, and historical decipherment use different "
            "methods. There is no universal key that decodes every text or answers "
            "every question, and undeciphered texts remain undeciphered.",
            ("decode", "decoding", "decipher", "decipherment", "cryptanalysis",
             "code", "cipher", "answers", "text"),
            "https://en.wikipedia.org/wiki/Decoding", "science",
        ),
        _row(
            "science:answers", "Answers and evidence boundary", "concepts",
            "VOIDAI can retrieve local catalog entries, run calculations, and make "
            "bounded forecasts. It does not know everything, does not have a hidden "
            "answer key, and does not decode a universal secret. Check the cited "
            "source and the stated uncertainty.",
            ("answers", "answer", "everything", "all", "evidence", "decode",
             "knowledge", "atlas", "boundary"),
            "https://en.wikipedia.org/wiki/Evidence", "boundary",
        ),
        _row(
            "science:health-index", "Health, disease, and cure index boundary", "medicine",
            "This bounded index links virus, disease, vaccine, antibiotic, cure, and "
            "medical-triage entries. It is not every disease, not a diagnosis, and "
            "not a promise of a cure. For personal symptoms, use qualified care.",
            ("health", "disease", "diseases", "virus", "viruses", "cure", "cures",
             "vaccine", "antibiotic", "medicine", "medical", "answers"),
            "https://en.wikipedia.org/wiki/Health", "boundary",
        ),
    ]
    for name, value in predict.DOMAINS.items():
        rows.append(_row(
            "domain:" + name, "Forecast domain: " + value["label"], "science",
            "Calculable: %s. Not calculable: %s. Method: %s."
            % (
                ", ".join(item[0] for item in value["calculable"]),
                "; ".join(value["not_calculable"]),
                value["method"],
            ),
            ("science", "math", "predict", name, "timeline", "domain"),
            PREDICT_URL,
        ))
    return rows


def entries() -> tuple[dict[str, Any], ...]:
    rows = []
    rows.extend(geometry_entries())
    rows.extend(layer_entries())
    rows.extend(threshold_entries())
    rows.extend(mode_entries())
    rows.extend(surface_entries())
    rows.extend(science_entries())
    return tuple(rows)


EXPANSION_ENTRIES = entries()


def scan() -> dict[str, Any]:
    categories = {}
    for item in EXPANSION_ENTRIES:
        categories[item["category"]] = categories.get(item["category"], 0) + 1
    return {
        "ok": True,
        "count": len(EXPANSION_ENTRIES),
        "categories": categories,
        "disclosure": DISCLOSURE,
    }


def search(query: str, limit: int = 8, min_score: int = 0) -> list[dict[str, Any]]:
    needle = str(query or "").strip().lower()
    if not needle:
        return []
    tokens = set(re.findall(r"[a-z0-9]+", needle))
    scored = []
    for item in EXPANSION_ENTRIES:
        haystack = " ".join([item["title"], item["summary"], " ".join(item["keywords"])]).lower()
        score = 4 * len(tokens & set(re.findall(r"[a-z0-9]+", item["title"].lower())))
        score += 2 * len(tokens & set(item["keywords"]))
        score += len(tokens & set(re.findall(r"[a-z0-9]+", item["summary"].lower())))
        if score and score >= max(1, min_score):
            scored.append((score, item))
    scored.sort(key=lambda pair: (-pair[0], pair[1]["title"]))
    return [item for _, item in scored[:max(1, limit)]]


def text(query: str = "", limit: int = 12) -> str:
    rows = search(query, limit) if query else list(EXPANSION_ENTRIES[:limit])
    lines = [
        "VOIDAI ATLAS EXPANSION (%d shown, %d derived entries)" % (len(rows), len(EXPANSION_ENTRIES))
    ]
    for item in rows:
        lines.append("- %s [%s] %s" % (item["title"], item["category"], item["summary"]))
    lines.append(DISCLOSURE)
    return "\n".join(lines)
