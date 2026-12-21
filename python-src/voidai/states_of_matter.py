"""Bounded index of physical states of matter.

The list follows the public Wikipedia list at SOURCE and is deliberately
bounded. It is a reference index, not a claim to have produced a new phase.
"""

from __future__ import annotations

SOURCE = "https://en.wikipedia.org/wiki/List_of_states_of_matter"
LICENSE = "CC BY-SA 4.0 (Wikipedia source)"
DISCLOSURE = (
    "Bounded index of physical states of matter. It is not a complete list, "
    "not a new phase, not an energy, veil, or consciousness state, and not a "
    "claim of laboratory synthesis."
)

STATES = (
    {
        "id": "solid",
        "title": "Solid",
        "category": "classical",
        "summary": "Holds a definite shape and volume; particles are close together.",
    },
    {
        "id": "amorphous-solid",
        "title": "Amorphous solid",
        "category": "classical",
        "summary": "A solid with no far-range order in atomic positions.",
    },
    {
        "id": "crystalline-solid",
        "title": "Crystalline solid",
        "category": "classical",
        "summary": "Atoms, molecules, or ions packed in a regular repeating order.",
    },
    {
        "id": "quasicrystal",
        "title": "Quasicrystal",
        "category": "classical",
        "summary": "Long-range order without a repeating pattern.",
    },
    {
        "id": "semicrystalline",
        "title": "Semicrystalline solid",
        "category": "classical",
        "summary": "Regular packing with substantial local disorder, common in polymers.",
    },
    {
        "id": "liquid",
        "title": "Liquid",
        "category": "classical",
        "summary": "Nearly incompressible fluid; conforms to its container at constant volume.",
    },
    {
        "id": "gas",
        "title": "Gas",
        "category": "classical",
        "summary": "Compressible fluid that expands to fill its container.",
    },
    {
        "id": "liquid-crystal",
        "title": "Liquid crystal",
        "category": "classical",
        "summary": "Flows like a liquid while retaining long-range orientational order.",
    },
    {
        "id": "plastic-crystal",
        "title": "Plastic crystal",
        "category": "classical",
        "summary": "A molecular solid with positional order and rotational freedom.",
    },
    {
        "id": "supercritical-fluid",
        "title": "Supercritical fluid",
        "category": "classical",
        "summary": "Above the critical point, liquid and gas distinctions disappear.",
    },
    {
        "id": "plasma",
        "title": "Plasma",
        "category": "high-energy",
        "summary": "Ionised gas with free electrons and ions, often electrically conductive.",
    },
    {
        "id": "bose-einstein-condensate",
        "title": "Bose-Einstein condensate",
        "category": "condensate",
        "summary": "Bosons occupy the lowest quantum state at very low temperature.",
    },
    {
        "id": "fermionic-condensate",
        "title": "Fermionic condensate",
        "category": "condensate",
        "summary": "Paired fermions condense into a superfluid-like state.",
    },
    {
        "id": "superfluid",
        "title": "Superfluid",
        "category": "condensate",
        "summary": "A fluid that flows without viscosity below a critical temperature.",
    },
    {
        "id": "supersolid",
        "title": "Supersolid",
        "category": "condensate",
        "summary": "A rigid solid that can also flow without friction.",
    },
    {
        "id": "superconductor",
        "title": "Superconductor",
        "category": "condensate",
        "summary": "Zero electrical resistance and expulsion of magnetic field below a critical temperature.",
    },
    {
        "id": "ferromagnet",
        "title": "Ferromagnet",
        "category": "magnetic",
        "summary": "Spontaneous magnetisation with aligned magnetic moments.",
    },
    {
        "id": "antiferromagnet",
        "title": "Antiferromagnet",
        "category": "magnetic",
        "summary": "Neighbouring spins are antiparallel with no net magnetisation.",
    },
    {
        "id": "ferrimagnet",
        "title": "Ferrimagnet",
        "category": "magnetic",
        "summary": "Local moments partially cancel, leaving a net magnetisation.",
    },
    {
        "id": "spin-glass",
        "title": "Spin glass",
        "category": "magnetic",
        "summary": "Disordered magnetic moments frozen into a random configuration.",
    },
    {
        "id": "quantum-spin-liquid",
        "title": "Quantum spin liquid",
        "category": "magnetic",
        "summary": "Interacting quantum spins remain disordered at very low temperature.",
    },
    {
        "id": "quantum-hall",
        "title": "Quantum Hall state",
        "category": "topological",
        "summary": "A topological state with quantised Hall resistance.",
    },
    {
        "id": "topological-insulator",
        "title": "Topological insulator",
        "category": "topological",
        "summary": "Insulating interior with conducting surface states.",
    },
    {
        "id": "weyl-semimetal",
        "title": "Weyl semimetal",
        "category": "topological",
        "summary": "A topological semimetal with Weyl points in its band structure.",
    },
    {
        "id": "time-crystal",
        "title": "Time crystal",
        "category": "other",
        "summary": "A quantum phase with periodic motion in its lowest-energy state.",
    },
    {
        "id": "wigner-crystal",
        "title": "Wigner crystal",
        "category": "other",
        "summary": "A crystalline phase of low-density electrons.",
    },
    {
        "id": "hexatic",
        "title": "Hexatic state",
        "category": "other",
        "summary": "A two-dimensional phase between solid and isotropic liquid.",
    },
    {
        "id": "chain-melted",
        "title": "Chain-melted state",
        "category": "other",
        "summary": "A high-pressure metal phase with both solid and liquid properties.",
    },
    {
        "id": "degenerate-matter",
        "title": "Degenerate matter",
        "category": "high-energy",
        "summary": "Matter supported by Pauli exclusion at very high pressure.",
    },
    {
        "id": "quark-matter",
        "title": "Quark matter",
        "category": "high-energy",
        "summary": "A hypothetical phase whose degrees of freedom include quarks and gluons.",
    },
    {
        "id": "quark-gluon-plasma",
        "title": "Quark-gluon plasma",
        "category": "high-energy",
        "summary": "A hot phase of deconfined quarks and gluons.",
    },
    {
        "id": "color-glass-condensate",
        "title": "Color-glass condensate",
        "category": "high-energy",
        "summary": "A proposed low-momentum gluon state in high-energy collisions.",
    },
)


def scan() -> dict:
    categories: dict[str, int] = {}
    for item in STATES:
        categories[item["category"]] = categories.get(item["category"], 0) + 1
    return {
        "ok": True,
        "count": len(STATES),
        "categories": categories,
        "states": list(STATES),
        "source": SOURCE,
        "license": LICENSE,
        "disclosure": DISCLOSURE,
    }


def lookup(query: str, limit: int = 20) -> dict:
    text = str(query or "").strip().lower()
    matches = []
    if text:
        for item in STATES:
            haystack = " ".join((
                item["id"], item["title"], item["category"], item["summary"],
            )).lower()
            if text in haystack:
                matches.append(item)
    return {
        "ok": True,
        "query": text,
        "count": len(matches),
        "matches": matches[: max(1, int(limit))],
        "source": SOURCE,
        "license": LICENSE,
        "disclosure": DISCLOSURE,
    }


def text(query: str = "") -> str:
    if str(query or "").strip():
        data = lookup(query)
        lines = [
            "STATES OF MATTER: %s" % data["query"],
            "- matches: %d" % data["count"],
        ]
        for item in data["matches"]:
            lines.append("  [%s] %s: %s" % (
                item["category"], item["title"], item["summary"],
            ))
    else:
        data = scan()
        lines = [
            "STATES OF MATTER",
            "- states: %d" % data["count"],
            "- categories: " + ", ".join(
                "%s=%d" % (key, value)
                for key, value in sorted(data["categories"].items())
            ),
        ]
        for item in data["states"]:
            lines.append("  [%s] %s: %s" % (
                item["category"], item["title"], item["summary"],
            ))
    lines.append("- source: " + SOURCE)
    lines.append("- license: " + LICENSE)
    lines.append("- boundary: " + DISCLOSURE)
    return "\n".join(lines)
