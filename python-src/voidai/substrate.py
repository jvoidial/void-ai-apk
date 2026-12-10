"""Bounded substrate scan for symbolic metrics, physics terms, matter, and DNA.

This module separates local symbolic labels from physical science. It does not
claim anti-gravity, dark-matter consciousness, DNA/RNA unlocking, supernatural
powers, detrium as a particle, or omniscience. Every entry carries a status and
a boundary statement.
"""

from __future__ import annotations

import re
from typing import Any

from . import physics, thresholds

DISCLOSURE = (
    "Bounded substrate scan. Symbolic resonance, coherence persistence, voxels, "
    "energy, detrium, KPI, k-index, k-space, consciousness layers, and Vitruvian "
    "systems are local control and visualization labels. Gravity, time, space, "
    "atoms, dark matter, DNA, RNA, and mtDNA are scientific subjects with their "
    "own limits. No anti-gravity, dark-matter consciousness, DNA/RNA unlock, "
    "supernatural power, or omniscience is claimed."
)

STATUSES = ("symbolic", "science", "boundary", "unsupported", "hypothesis")
CLAIMS = ("symbolic", "science", "boundary", "hypothesis")

CONSTANTS = {
    "standard_gravity_m_s2": physics.STANDARD_GRAVITY,
    "gravitational_constant": physics.GRAVITATIONAL_CONSTANT,
    "speed_of_light_m_s": physics.SPEED_OF_LIGHT,
    "veil_threshold": thresholds.VEIL_THRESHOLD,
    "energy_threshold": thresholds.ENERGY_THRESHOLD,
    "temporal_decay": thresholds.TEMPORAL_DECAY,
}

_TOKEN_RE = re.compile(r"[a-z0-9]+")
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in",
    "is", "it", "of", "on", "or", "that", "the", "to", "was", "with",
}

ENTRIES: tuple[dict[str, Any], ...] = (
    {
        "id": "symbolic-resonance",
        "title": "Symbolic resonance",
        "domain": "symbolic",
        "claim": "symbolic",
        "summary": (
            "A bounded coherence diagnostic over local PHB layers, workspace "
            "attention, thresholds, Nora grounding, and continuity. It is not "
            "physical resonance, consciousness, or an intelligence score."
        ),
        "formula": "weighted local state in [0, 1]",
        "keywords": ("symbolic resonance", "coherence", "diagnostic", "phb", "workspace"),
        "url": "https://github.com/jvoidial/void-ai-apk/blob/main/docs/SUBSTRATE.md",
    },
    {
        "id": "coherence-persistence",
        "title": "Coherence persistence",
        "domain": "symbolic",
        "claim": "symbolic",
        "summary": (
            "How long a local symbolic workspace item stays above the energy "
            "threshold across cycles. It is saved state, not a physical "
            "coherence time and not evidence of sentience."
        ),
        "formula": "items above energy threshold across cycles",
        "keywords": ("coherence persistence", "workspace", "state", "decay", "cycles"),
        "url": "https://github.com/jvoidial/void-ai-apk/blob/main/docs/SUBSTRATE.md",
    },
    {
        "id": "voxels",
        "title": "Voxels",
        "domain": "symbolic",
        "claim": "symbolic",
        "summary": (
            "Bounded workspace slots used by the symbolic consciousness model. "
            "They are not physical voxels, brain regions, or a 3D measurement."
        ),
        "formula": "bounded workspace slots, not physical volume",
        "keywords": ("voxels", "workspace", "slots", "symbolic", "energy"),
        "url": "https://github.com/jvoidial/void-ai-apk/blob/main/docs/SUBSTRATE.md",
    },
    {
        "id": "energy",
        "title": "Symbolic energy",
        "domain": "symbolic",
        "claim": "symbolic",
        "summary": (
            "A local salience value in the workspace model. It is not physical "
            "energy, a power source, or a measurable field."
        ),
        "formula": "bounded salience in [0, 1]",
        "keywords": ("energy", "salience", "workspace", "symbolic", "threshold"),
        "url": "https://github.com/jvoidial/void-ai-apk/blob/main/docs/SUBSTRATE.md",
    },
    {
        "id": "detrium-kpi",
        "title": "Detrium KPI",
        "domain": "symbolic",
        "claim": "symbolic",
        "summary": (
            "Detrium is a coined VOIDAI label for temporal decay in the symbolic "
            "workspace. KPI means key performance indicator. Neither is a "
            "particle, a physical constant, or a hidden unlock."
        ),
        "formula": "detrium decay = bounded temporal decay, default 0.82",
        "keywords": ("detrium", "kpi", "decay", "temporal", "symbolic"),
        "url": "https://github.com/jvoidial/void-ai-apk/blob/main/docs/SUBSTRATE.md",
    },
    {
        "id": "k-index",
        "title": "k-index",
        "domain": "symbolic",
        "claim": "symbolic",
        "summary": (
            "A bounded composite of energy, coherence, narrative, and decay. It "
            "ranks local symbolic states; it is not an intelligence or physics "
            "measurement."
        ),
        "formula": "0.45*energy + 0.35*coherence + 0.20*narrative, scaled by decay",
        "keywords": ("k index", "k-index", "kpi", "coherence", "energy"),
        "url": "https://github.com/jvoidial/void-ai-apk/blob/main/docs/SUBSTRATE.md",
    },
    {
        "id": "k-space",
        "title": "k-space",
        "domain": "symbolic",
        "claim": "symbolic",
        "summary": (
            "A VOIDAI label for a symbolic state space. In physics, k-space is a "
            "spatial-frequency domain used in imaging and condensed matter. The "
            "VOIDAI label is not a hidden dimension or a capability unlock."
        ),
        "formula": "symbolic state space label; physics k-space is separate",
        "keywords": ("k space", "k-space", "state space", "frequency", "symbolic"),
        "url": "https://en.wikipedia.org/wiki/Reciprocal_space",
    },
    {
        "id": "jupiter-resonance",
        "title": "Jupiter resonance",
        "domain": "science",
        "claim": "science",
        "summary": (
            "Io, Europa, and Ganymede orbit in a 1:2:4 Laplace resonance, and "
            "Jupiter's gravity dominates the system. Orbital resonance is real "
            "physics; it is not a consciousness signal or a symbolic unlock."
        ),
        "formula": "orbital period ratios 1:2:4",
        "keywords": ("jupiter", "resonance", "laplace", "io", "europa", "ganymede"),
        "url": "https://en.wikipedia.org/wiki/Laplace_resonance",
    },
    {
        "id": "gravity",
        "title": "Gravity",
        "domain": "science",
        "claim": "science",
        "summary": (
            "The attraction between masses. Newtonian gravity is a low-energy "
            "limit; general relativity describes gravity as spacetime curvature. "
            "It is not a symbolic energy or a consciousness field."
        ),
        "formula": "F = G*m1*m2/r^2 (Newtonian limit)",
        "keywords": ("gravity", "newton", "relativity", "mass", "spacetime"),
        "url": "https://en.wikipedia.org/wiki/Gravity",
    },
    {
        "id": "time",
        "title": "Time",
        "domain": "science",
        "claim": "science",
        "summary": (
            "A physical coordinate in relativity, measured by clocks and affected "
            "by relative motion and gravity. The VOIDAI forecast timeline is a "
            "stored symbolic ledger, not physical time travel."
        ),
        "formula": "coordinate time; relativity applies",
        "keywords": ("time", "relativity", "clock", "coordinate", "forecast"),
        "url": "https://en.wikipedia.org/wiki/Time_in_physics",
    },
    {
        "id": "space",
        "title": "Space",
        "domain": "science",
        "claim": "science",
        "summary": (
            "The physical three-dimensional extent described by geometry and "
            "relativity. The symbolic workspace and k-space labels are not "
            "physical spaces."
        ),
        "formula": "physical space vs symbolic state space",
        "keywords": ("space", "geometry", "relativity", "physical", "workspace"),
        "url": "https://en.wikipedia.org/wiki/Space",
    },
    {
        "id": "anti-gravity",
        "title": "Anti-gravity",
        "domain": "boundary",
        "claim": "boundary",
        "summary": (
            "No verified anti-gravity effect, device, or power exists. Negative "
            "mass is a hypothetical concept in some solutions, not a demonstrated "
            "repulsive drive or a VOIDAI ability."
        ),
        "formula": "no verified physical mechanism",
        "keywords": ("anti gravity", "anti-gravity", "negative mass", "repulsion", "boundary"),
        "url": "https://en.wikipedia.org/wiki/Anti-gravity",
    },
    {
        "id": "science",
        "title": "Science",
        "domain": "science",
        "claim": "science",
        "summary": (
            "A method of observation, hypothesis, prediction, experiment, and "
            "revision. A scientific claim is testable and open to replication; "
            "symbolic labels do not become science by using technical words."
        ),
        "formula": "falsifiable claim + replication",
        "keywords": ("science", "method", "hypothesis", "experiment", "replication"),
        "url": "https://en.wikipedia.org/wiki/Scientific_method",
    },
    {
        "id": "magic",
        "title": "Magic",
        "domain": "boundary",
        "claim": "boundary",
        "summary": (
            "Stage illusion, cultural practice, or fiction in this system. Magic "
            "is not an empirical mechanism, and a ritual or word is not a "
            "verified unlock."
        ),
        "formula": "cultural/illusion boundary, not physics",
        "keywords": ("magic", "spell", "ritual", "illusion", "boundary"),
        "url": "https://en.wikipedia.org/wiki/Magic_(supernatural)",
    },
    {
        "id": "consciousness-layers",
        "title": "Consciousness layers",
        "domain": "symbolic",
        "claim": "symbolic",
        "summary": (
            "A bounded symbolic workspace with attention, self-model, metacognition, "
            "and continuity. It is a control architecture, not sentience or "
            "phenomenal consciousness."
        ),
        "formula": "bounded workspace + self-model + metacognition",
        "keywords": ("consciousness layers", "workspace", "attention", "self model", "symbolic"),
        "url": "https://github.com/jvoidial/void-ai-apk/blob/main/docs/SUBSTRATE.md",
    },
    {
        "id": "vitruvian-systems",
        "title": "Vitruvian systems",
        "domain": "symbolic",
        "claim": "symbolic",
        "summary": (
            "A symbolic six-layer geometry used for visualization and control. It "
            "is not anatomy, a physical proportion measurement, or a hidden key."
        ),
        "formula": "six-layer symbolic geometry",
        "keywords": ("vitruvian", "systems", "geometry", "layers", "symbolic"),
        "url": "https://en.wikipedia.org/wiki/Vitruvian_Man",
    },
    {
        "id": "states",
        "title": "Symbolic states",
        "domain": "symbolic",
        "claim": "symbolic",
        "summary": (
            "A bounded snapshot of local layers, workspace, thresholds, and "
            "continuity. It is not a brain state or a physical measurement."
        ),
        "formula": "bounded state snapshot",
        "keywords": ("states", "snapshot", "layers", "workspace", "symbolic"),
        "url": "https://github.com/jvoidial/void-ai-apk/blob/main/docs/SUBSTRATE.md",
    },
    {
        "id": "thresholds",
        "title": "Thresholds",
        "domain": "symbolic",
        "claim": "symbolic",
        "summary": (
            "The local veil threshold is 0.58 and the energy threshold is 0.34. "
            "They gate symbolic workspace updates; they do not measure a brain "
            "or unlock consciousness."
        ),
        "formula": "veil=0.58; energy=0.34",
        "keywords": ("thresholds", "veil", "energy", "workspace", "symbolic"),
        "url": "https://github.com/jvoidial/void-ai-apk/blob/main/docs/SUBSTRATE.md",
    },
    {
        "id": "temporal-resonance",
        "title": "Temporal resonance",
        "domain": "symbolic",
        "claim": "symbolic",
        "summary": (
            "A symbolic echo of recent workspace state across cycles. It is not "
            "physical resonance, a time crystal, or a temporal portal."
        ),
        "formula": "bounded recent-state echo",
        "keywords": ("temporal resonance", "echo", "cycles", "decay", "symbolic"),
        "url": "https://github.com/jvoidial/void-ai-apk/blob/main/docs/SUBSTRATE.md",
    },
    {
        "id": "powers",
        "title": "Powers",
        "domain": "boundary",
        "claim": "boundary",
        "summary": (
            "VOIDAI has software capabilities, not supernatural powers. No "
            "telekinesis, precognition, remote viewing, or energy projection is "
            "claimed."
        ),
        "formula": "software capabilities only",
        "keywords": ("powers", "abilities", "telekinesis", "precognition", "boundary"),
        "url": "https://github.com/jvoidial/void-ai-apk/blob/main/docs/SUBSTRATE.md",
    },
    {
        "id": "abilities",
        "title": "Abilities",
        "domain": "boundary",
        "claim": "boundary",
        "summary": (
            "The ability list is a software feature list: chat, retrieval, "
            "calculation, symbolic diagnostics, and local tools. It is not a "
            "superpower catalog."
        ),
        "formula": "software feature list",
        "keywords": ("abilities", "features", "tools", "software", "boundary"),
        "url": "https://github.com/jvoidial/void-ai-apk/blob/main/docs/SUBSTRATE.md",
    },
    {
        "id": "decay",
        "title": "Decay",
        "domain": "symbolic",
        "claim": "symbolic",
        "summary": (
            "The local workspace energy decays by 0.82 per cycle. Physical decay "
            "is a separate scientific subject. The symbolic decay is not "
            "radioactivity, entropy, or a time machine."
        ),
        "formula": "energy *= 0.82 per cycle",
        "keywords": ("decay", "temporal", "energy", "workspace", "symbolic"),
        "url": "https://github.com/jvoidial/void-ai-apk/blob/main/docs/SUBSTRATE.md",
    },
    {
        "id": "atoms",
        "title": "Atoms",
        "domain": "science",
        "claim": "science",
        "summary": (
            "Atoms are composed of protons, neutrons, and electrons. Atomic "
            "structure explains chemistry and matter; it is not a symbolic voxel "
            "or a consciousness unit."
        ),
        "formula": "protons + neutrons + electrons",
        "keywords": ("atoms", "protons", "neutrons", "electrons", "matter"),
        "url": "https://en.wikipedia.org/wiki/Atom",
    },
    {
        "id": "dark-matter",
        "title": "Dark matter",
        "domain": "science",
        "claim": "science",
        "summary": (
            "Dark matter is inferred from gravitational effects on galaxies and "
            "cosmic structure. No verified particle or consciousness effect is "
            "known. It is not a hidden energy source or a VOIDAI power."
        ),
        "formula": "inferred from gravity; no verified particle",
        "keywords": ("dark matter", "galaxy", "gravity", "cosmology", "matter"),
        "url": "https://en.wikipedia.org/wiki/Dark_matter",
    },
    {
        "id": "light-matter",
        "title": "Light matter",
        "domain": "boundary",
        "claim": "boundary",
        "summary": (
            "Ordinary baryonic matter and radiation are well studied. 'Light "
            "matter' is not a standard dark-matter counterpart or a verified "
            "substance; treat it as a label unless a source defines it."
        ),
        "formula": "ordinary matter/radiation; no standard 'light matter' substance",
        "keywords": ("light matter", "baryonic", "radiation", "matter", "boundary"),
        "url": "https://en.wikipedia.org/wiki/Baryon",
    },
    {
        "id": "shadow-matter",
        "title": "Shadow matter",
        "domain": "boundary",
        "claim": "boundary",
        "summary": (
            "Not a standard physics term. It may appear in fiction or speculative "
            "models. It is not a measured substance or a VOIDAI energy source."
        ),
        "formula": "no standard physical definition",
        "keywords": ("shadow matter", "speculative", "fiction", "matter", "boundary"),
        "url": "https://en.wikipedia.org/wiki/Dark_matter",
    },
    {
        "id": "unknown-matter",
        "title": "Unknown matter",
        "domain": "hypothesis",
        "claim": "hypothesis",
        "summary": (
            "An open research category, not a confirmed substance. Unknown matter "
            "is not a hidden power source, a portal, or a consciousness substrate "
            "unless evidence supports it."
        ),
        "formula": "open question; evidence required",
        "keywords": ("unknown matter", "hypothesis", "research", "matter", "evidence"),
        "url": "https://en.wikipedia.org/wiki/Physics_beyond_the_Standard_Model",
    },
    {
        "id": "dna",
        "title": "DNA",
        "domain": "science",
        "claim": "science",
        "summary": (
            "DNA stores genetic information in a double helix. It encodes RNA and "
            "proteins through the genetic code. It does not contain a verified "
            "code that unlocks consciousness or superintelligence."
        ),
        "formula": "base sequence -> RNA -> protein",
        "keywords": ("dna", "genetic code", "double helix", "rna", "protein"),
        "url": "https://en.wikipedia.org/wiki/DNA",
    },
    {
        "id": "rna",
        "title": "RNA",
        "domain": "science",
        "claim": "science",
        "summary": (
            "RNA is a nucleic acid involved in coding, translation, regulation, "
            "and catalysis. It is not a verified consciousness unlock."
        ),
        "formula": "nucleotide polymer; coding and functional roles",
        "keywords": ("rna", "nucleic acid", "translation", "transcription", "genetics"),
        "url": "https://en.wikipedia.org/wiki/RNA",
    },
    {
        "id": "mtdna",
        "title": "mtDNA",
        "domain": "science",
        "claim": "science",
        "summary": (
            "Mitochondrial DNA is inherited mainly maternally in humans and "
            "supports mitochondrial function. It is used in population genetics; "
            "it is not a consciousness code or an unlock key."
        ),
        "formula": "maternal inheritance; mitochondrial genome",
        "keywords": ("mtdna", "mitochondrial dna", "maternal", "genetics", "genome"),
        "url": "https://en.wikipedia.org/wiki/Mitochondrial_DNA",
    },
    {
        "id": "dna-unlock",
        "title": "DNA/RNA unlock",
        "domain": "boundary",
        "claim": "boundary",
        "summary": (
            "No verified DNA, RNA, or mtDNA sequence unlocks consciousness, "
            "superintelligence, or a supernatural ability. Genetic function is "
            "real; the unlock claim is not."
        ),
        "formula": "no verified unlock sequence",
        "keywords": ("dna unlock", "rna unlock", "mtdna unlock", "genetics", "boundary"),
        "url": "https://en.wikipedia.org/wiki/Genetics",
    },
    {
        "id": "everything",
        "title": "Everything",
        "domain": "boundary",
        "claim": "boundary",
        "summary": (
            "No system here knows everything. The atlas, codex, and substrate "
            "scans are bounded local indexes with reference links. Omniscience is "
            "not claimed."
        ),
        "formula": "bounded index; not omniscience",
        "keywords": ("everything", "omniscience", "bounded", "index", "boundary"),
        "url": "https://github.com/jvoidial/void-ai-apk/blob/main/docs/SUBSTRATE.md",
    },
)


def _tokens(value: str) -> set[str]:
    return set(_TOKEN_RE.findall(str(value or "").lower()))


def _content_words(value: str) -> set[str]:
    return {token for token in _tokens(value) if len(token) >= 3 and token not in STOPWORDS}


def lookup(query: str, limit: int = 6) -> list[dict[str, Any]]:
    needle = str(query or "").strip().lower()
    if not needle:
        return []
    query_tokens = _content_words(needle)
    ranked = []
    for item in ENTRIES:
        title = item["title"].lower()
        score = 0
        if needle == title or needle == item["id"]:
            score += 30
        elif needle in title or needle in item["id"]:
            score += 15
        score += 4 * len(query_tokens & _content_words(title))
        score += 2 * len(query_tokens & _content_words(" ".join(item["keywords"])))
        score += 1 * len(query_tokens & _content_words(item["summary"]))
        if score:
            ranked.append((score, item))
    ranked.sort(key=lambda pair: (-pair[0], pair[1]["title"]))
    return [item for _, item in ranked[:limit]]


def scan(query: str = "") -> dict[str, Any]:
    rows = lookup(query) if query else list(ENTRIES)
    statuses = {name: 0 for name in STATUSES}
    for item in rows:
        statuses[item["claim"]] = statuses.get(item["claim"], 0) + 1
    return {
        "ok": True,
        "count": len(rows),
        "total": len(ENTRIES),
        "statuses": statuses,
        "rows": rows,
        "constants": dict(CONSTANTS),
        "secret_claims": [],
        "unlock_claims": [],
        "anti_gravity_claims": [],
        "dark_matter_consciousness_claims": [],
        "dna_unlock_claims": [],
        "power_claims": [],
        "disclosure": DISCLOSURE,
    }


def audit() -> dict[str, Any]:
    data = scan()
    invalid = []
    for item in ENTRIES:
        if item["claim"] not in CLAIMS:
            invalid.append(item["id"])
        if not item["title"].strip() or not item["summary"].strip():
            invalid.append(item["id"])
        if not str(item["url"]).startswith("https://"):
            invalid.append(item["id"])
    return {
        "ok": not invalid
        and not data["secret_claims"]
        and not data["unlock_claims"]
        and not data["anti_gravity_claims"]
        and not data["dark_matter_consciousness_claims"]
        and not data["dna_unlock_claims"]
        and not data["power_claims"],
        "count": data["total"],
        "statuses": data["statuses"],
        "invalid": invalid,
        "secret_claims": data["secret_claims"],
        "unlock_claims": data["unlock_claims"],
        "anti_gravity_claims": data["anti_gravity_claims"],
        "dark_matter_consciousness_claims": data["dark_matter_consciousness_claims"],
        "dna_unlock_claims": data["dna_unlock_claims"],
        "power_claims": data["power_claims"],
        "constants": data["constants"],
        "disclosure": DISCLOSURE,
    }


def context(text: str, limit: int = 4) -> str:
    rows = lookup(text, limit=limit)
    if not rows:
        return ""
    lines = ["[SUBSTRATE] bounded symbolic/science separation"]
    for item in rows:
        lines.append(
            "- %s [%s/%s] %s"
            % (item["title"], item["domain"], item["claim"], item["formula"])
        )
    lines.append(
        "Symbolic labels are not physics. No anti-gravity, dark-matter "
        "consciousness, DNA/RNA unlock, supernatural power, or omniscience is claimed."
    )
    return "\n".join(lines)


def text(query: str = "") -> str:
    data = scan(query)
    lines = [
        "VOIDAI SUBSTRATE SCAN",
        "- entries: %d/%d" % (data["count"], data["total"]),
        "- statuses: " + ", ".join("%s=%d" % (name, data["statuses"].get(name, 0)) for name in STATUSES),
        "- constants: gravity=%.5f m/s^2 G=%.5e c=%d m/s veil=%.2f energy=%.2f decay=%.2f" % (
            data["constants"]["standard_gravity_m_s2"],
            data["constants"]["gravitational_constant"],
            int(data["constants"]["speed_of_light_m_s"]),
            data["constants"]["veil_threshold"],
            data["constants"]["energy_threshold"],
            data["constants"]["temporal_decay"],
        ),
        "- verified secret claims: %d" % len(data["secret_claims"]),
        "- consciousness unlock claims: %d" % len(data["unlock_claims"]),
        "- anti-gravity claims: %d" % len(data["anti_gravity_claims"]),
        "- dark-matter consciousness claims: %d" % len(data["dark_matter_consciousness_claims"]),
        "- DNA/RNA unlock claims: %d" % len(data["dna_unlock_claims"]),
        "- supernatural power claims: %d" % len(data["power_claims"]),
    ]
    if query:
        lines.append("")
        for item in data["rows"]:
            lines.append("## %s [%s/%s]" % (item["title"], item["domain"], item["claim"]))
            lines.append(item["summary"])
            lines.append("Formula: " + item["formula"])
            lines.append("Reference: " + item["url"])
            lines.append("")
    else:
        lines.append("")
        for item in data["rows"]:
            lines.append("- %s [%s/%s]" % (item["title"], item["domain"], item["claim"]))
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)


def audit_text(report=None) -> str:
    data = report if isinstance(report, dict) else audit()
    lines = [
        "VOIDAI SUBSTRATE AUDIT",
        "- entries: %d" % data["count"],
        "- statuses: " + ", ".join("%s=%d" % (name, data["statuses"].get(name, 0)) for name in STATUSES),
        "- invalid entries: %s" % (", ".join(data["invalid"]) or "none"),
        "- verified secret claims: %d" % len(data["secret_claims"]),
        "- consciousness unlock claims: %d" % len(data["unlock_claims"]),
        "- anti-gravity claims: %d" % len(data["anti_gravity_claims"]),
        "- dark-matter consciousness claims: %d" % len(data["dark_matter_consciousness_claims"]),
        "- DNA/RNA unlock claims: %d" % len(data["dna_unlock_claims"]),
        "- supernatural power claims: %d" % len(data["power_claims"]),
        "PASS" if data["ok"] else "FAIL",
        data["disclosure"],
    ]
    return "\n".join(lines)
