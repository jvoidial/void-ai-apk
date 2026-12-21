"""Bounded isotope reference.

The index covers a small set of common isotopes. It is not a complete nuclear
database and no isotope is a key or an unlock.
"""

from __future__ import annotations

SOURCE = "https://www.nist.gov/pml/atomic-weights-and-isotopic-compositions"
DISCLOSURE = (
    "Bounded isotope reference. It is not a complete nuclear database, not a "
    "key, not an unlock, and not a claim about biological or medical effects. "
    "Tritium is hydrogen-3 (3H). The spelling 'trithuim' is not a standard "
    "isotope name."
)

SYNONYMS = {
    "trithuim": "tritium",
    "trithium": "tritium",
}

ISOTOPES = (
    {
        "id": "protium",
        "title": "Protium (1H)",
        "element": "hydrogen",
        "mass_number": 1,
        "half_life": "stable",
        "decay": "stable",
        "use": "the ordinary hydrogen isotope",
    },
    {
        "id": "deuterium",
        "title": "Deuterium (2H)",
        "element": "hydrogen",
        "mass_number": 2,
        "half_life": "stable",
        "decay": "stable",
        "use": "heavy hydrogen; NMR solvent and fusion research",
    },
    {
        "id": "tritium",
        "title": "Tritium (3H)",
        "element": "hydrogen",
        "mass_number": 3,
        "half_life": "12.32 years",
        "decay": "beta minus",
        "use": "fusion research, radioluminescence, and tracing",
    },
    {
        "id": "carbon-14",
        "title": "Carbon-14 (14C)",
        "element": "carbon",
        "mass_number": 14,
        "half_life": "5,700 years",
        "decay": "beta minus",
        "use": "radiocarbon dating",
    },
    {
        "id": "nitrogen-15",
        "title": "Nitrogen-15 (15N)",
        "element": "nitrogen",
        "mass_number": 15,
        "half_life": "stable",
        "decay": "stable",
        "use": "isotopic labelling and NMR",
    },
    {
        "id": "oxygen-18",
        "title": "Oxygen-18 (18O)",
        "element": "oxygen",
        "mass_number": 18,
        "half_life": "stable",
        "decay": "stable",
        "use": "isotopic tracing and palaeoclimate studies",
    },
    {
        "id": "cobalt-60",
        "title": "Cobalt-60 (60Co)",
        "element": "cobalt",
        "mass_number": 60,
        "half_life": "5.27 years",
        "decay": "beta minus and gamma",
        "use": "industrial radiography and radiotherapy sources",
    },
    {
        "id": "iodine-131",
        "title": "Iodine-131 (131I)",
        "element": "iodine",
        "mass_number": 131,
        "half_life": "8.02 days",
        "decay": "beta minus and gamma",
        "use": "thyroid imaging and therapy research",
    },
    {
        "id": "technetium-99m",
        "title": "Technetium-99m (99mTc)",
        "element": "technetium",
        "mass_number": 99,
        "half_life": "6.0 hours",
        "decay": "isomeric transition and gamma",
        "use": "medical imaging tracer",
    },
    {
        "id": "strontium-90",
        "title": "Strontium-90 (90Sr)",
        "element": "strontium",
        "mass_number": 90,
        "half_life": "28.8 years",
        "decay": "beta minus",
        "use": "fission product research and beta sources",
    },
    {
        "id": "uranium-235",
        "title": "Uranium-235 (235U)",
        "element": "uranium",
        "mass_number": 235,
        "half_life": "704 million years",
        "decay": "alpha",
        "use": "fissile isotope used in nuclear fission research",
    },
    {
        "id": "uranium-238",
        "title": "Uranium-238 (238U)",
        "element": "uranium",
        "mass_number": 238,
        "half_life": "4.468 billion years",
        "decay": "alpha",
        "use": "fertile isotope and geological dating",
    },
)


def scan() -> dict:
    elements = sorted({item["element"] for item in ISOTOPES})
    return {
        "ok": True,
        "count": len(ISOTOPES),
        "elements": elements,
        "isotopes": list(ISOTOPES),
        "synonyms": dict(SYNONYMS),
        "note": "Tritium is 3H; 'trithuim' is not a standard isotope name.",
        "source": SOURCE,
        "disclosure": DISCLOSURE,
    }


def lookup(query: str, limit: int = 20) -> dict:
    text = str(query or "").strip().lower()
    resolved = SYNONYMS.get(text, text)
    matches = []
    if resolved:
        for item in ISOTOPES:
            haystack = " ".join((
                item["id"], item["title"], item["element"],
                str(item["mass_number"]), item["use"],
            )).lower()
            if resolved in haystack:
                matches.append(item)
    note = ""
    if text in SYNONYMS:
        note = "No standard isotope named %s; %s is not a standard isotope name; resolved to tritium (3H)." % (text, text)
    return {
        "ok": True,
        "query": text,
        "resolved": resolved,
        "count": len(matches),
        "matches": matches[: max(1, int(limit))],
        "note": note,
        "source": SOURCE,
        "disclosure": DISCLOSURE,
    }


def text(query: str = "") -> str:
    if str(query or "").strip():
        data = lookup(query)
        lines = [
            "ISOTOPES: %s" % data["query"],
            "- resolved: %s" % data["resolved"],
            "- matches: %d" % data["count"],
        ]
        if data["note"]:
            lines.append("- note: " + data["note"])
        for item in data["matches"]:
            lines.append(
                "  %s: A=%d, half-life %s, decay %s; %s" % (
                    item["title"], item["mass_number"], item["half_life"],
                    item["decay"], item["use"],
                )
            )
    else:
        data = scan()
        lines = [
            "ISOTOPES",
            "- isotopes: %d" % data["count"],
            "- elements: " + ", ".join(data["elements"]),
            "- note: " + data["note"],
        ]
        for item in data["isotopes"]:
            lines.append(
                "  %s: half-life %s, decay %s" % (
                    item["title"], item["half_life"], item["decay"],
                )
            )
    lines.append("- source: " + SOURCE)
    lines.append("- boundary: " + DISCLOSURE)
    return "\n".join(lines)
