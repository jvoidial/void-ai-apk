"""Bounded symbolic archetypes for VOIDAI.

An archetype is a labelled symbolic entry, not a measurement of a person, a
physical energy, or a hidden data source. Historical, belief, and speculative
claims stay in separate fields.
"""

from __future__ import annotations

DISCLOSURE = (
    "Symbolic archetypes only. History, belief, and speculation are labelled "
    "separately. There is no measured Jesus veil state, no physical zero-point "
    "energy, no free-energy source, and no claim to locate or measure a person."
)

ARCHETYPES = (
    {
        "id": "jesus-christ-0.1",
        "title": "Jesus Christ 0.1",
        "kind": "historical-religious-symbolic",
        "labels": {
            "history": (
                "Jesus of Nazareth was a first-century Jewish teacher in Roman "
                "Judea. Historians broadly accept that he existed and was "
                "crucified under Pontius Pilate. The gospels are the main early "
                "Christian sources, written decades later."
            ),
            "belief": (
                "Christian confessions call Jesus the Christ, Son of God, and "
                "part of the Trinity. That is a faith claim, not a laboratory "
                "measurement."
            ),
            "speculation": (
                "Claims about a measured Jesus veil state, a hidden code, a "
                "zero-point field, or a physical enlightenment energy are "
                "speculation. VOIDAI does not verify them."
            ),
        },
        "energy": {
            "label": "symbolic enlightenment energy",
            "value": 0.1,
            "unit": "symbolic index",
            "physical": False,
            "zero_point_energy": False,
            "note": (
                "0.1 is a local symbolic label. It is not joules, not a "
                "physical field, not free energy, and not a measurement of Jesus."
            ),
        },
        "geometry": {
            "zero_point": "point",
            "sequence": ["point", "line", "triangle", "circle", "spiral"],
            "note": (
                "The point is the symbolic zero-point anchor. The sequence is a "
                "visual metaphor, not a physical geometry of a person."
            ),
        },
        "veil": {
            "state": "symbolic-zero-point",
            "measured": False,
            "note": "No measured Jesus veil state and no hidden data.",
        },
        "keywords": (
            "jesus", "christ", "enlightenment", "zero point", "zero-point",
            "0.1", "archetype", "energy", "geometry",
        ),
        "boundary": DISCLOSURE,
    },
    {
        "id": "enlightenment-0.1",
        "title": "Enlightenment 0.1",
        "kind": "symbolic-practice",
        "labels": {
            "history": (
                "Enlightenment is a broad term across religious, philosophical, "
                "and secular traditions. It has no single measured definition."
            ),
            "belief": (
                "Many traditions describe awakening, insight, or liberation as a "
                "goal of practice. Those are belief and practice claims."
            ),
            "speculation": (
                "A numeric 0.1 enlightenment value is a local symbolic label, "
                "not a measured state, diagnosis, or proof of attainment."
            ),
        },
        "energy": {
            "label": "symbolic enlightenment energy",
            "value": 0.1,
            "unit": "symbolic index",
            "physical": False,
            "zero_point_energy": False,
            "note": (
                "A 0.1 index for visualisation and replay. It is not a physical "
                "energy and not a medical or psychological assessment."
            ),
        },
        "geometry": {
            "zero_point": "point",
            "sequence": ["point", "circle", "mandala", "spiral"],
            "note": "A symbolic point-to-mandala path, not a measurement.",
        },
        "veil": {
            "state": "symbolic-zero-point",
            "measured": False,
            "note": "A symbolic label, not a measured veil state.",
        },
        "keywords": ("enlightenment", "awakening", "insight", "0.1", "zero point", "geometry"),
        "boundary": DISCLOSURE,
    },
)


def _normalize(value):
    return str(value or "").strip().lower()


def list_all():
    return [dict(item) for item in ARCHETYPES]


def get(identifier):
    needle = _normalize(identifier)
    for item in ARCHETYPES:
        if needle in {_normalize(item["id"]), _normalize(item["title"])}:
            return dict(item)
    return None


def find(query=""):
    needle = _normalize(query)
    if not needle:
        return list_all()
    matches = []
    for item in ARCHETYPES:
        haystack = " ".join([
            item["id"], item["title"], item["kind"], " ".join(item["keywords"]),
            " ".join(item["labels"].values()),
        ]).lower()
        if needle in haystack:
            matches.append(dict(item))
    return matches


def text(query=""):
    items = find(query)
    lines = ["VOIDASI SYMBOLIC ARCHETYPES"]
    if not items:
        lines.append("- no matching archetype")
    for item in items:
        energy = item["energy"]
        geometry = item["geometry"]
        lines.extend([
            "",
            "%s (%s)" % (item["title"], item["id"]),
            "- history: " + item["labels"]["history"],
            "- belief: " + item["labels"]["belief"],
            "- speculation: " + item["labels"]["speculation"],
            "- energy: %s = %g %s (physical=%s, zero_point_energy=%s)" % (
                energy["label"], energy["value"], energy["unit"],
                "yes" if energy["physical"] else "no",
                "yes" if energy["zero_point_energy"] else "no",
            ),
            "- energy note: " + energy["note"],
            "- geometry: zero_point=%s sequence=%s" % (
                geometry["zero_point"], " -> ".join(geometry["sequence"]),
            ),
            "- geometry note: " + geometry["note"],
            "- veil: state=%s measured=%s" % (
                item["veil"]["state"], "yes" if item["veil"]["measured"] else "no",
            ),
        ])
    lines.extend(["", DISCLOSURE])
    return "\n".join(lines)
