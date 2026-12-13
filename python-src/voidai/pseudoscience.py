"""Boundary classifier for alchemy, magic, and similar claims.

This module does not implement magic or alchemy. It classifies claims so the
assistant can answer them as history, culture, illusion, or unsupported claims
without presenting them as science.
"""

from __future__ import annotations

from typing import Any

DISCLOSURE = (
    "Boundary classifier. Alchemy, magic, astrology, and similar claims are not "
    "treated as science. Historical or symbolic labels do not make them "
    "empirical, and this classifier does not confirm a claim."
)

CATEGORIES = (
    ("alchemy", ("alchem", "philosopher's stone", "transmutation", "elixir of life", "prima materia")),
    ("magic", ("magic", "spell", "ritual", "psychic", "telepathy", "telekinesis", "clairvoyance", "divination")),
    ("astrology", ("astrology", "horoscope", "zodiac", "birth chart")),
    ("tesla_legend", ("tesla free energy", "tesla eiffel", "wardenclyffe", "eiffel tower free energy")),
    ("perpetual_motion", ("perpetual motion", "free energy", "over-unity", "zero-point energy")),
    ("pseudoscience", ("quantum healing", "detox", "frequency healing", "aura", "water memory", "biofield")),
    ("bio_resonator", (
        "bio-resonator", "bio resonator", "newman's law", "newmage",
        "boundary cancellation", "zero boundary work", "ness breathing",
        "acoustic shear", "prime entropy venting", "schur complement shield",
    )),
)

REASONS = {
    "alchemy": "Alchemy is a historical precursor to chemistry. Its transmutation and elixir claims are not supported by chemistry or physics.",
    "magic": "Magic, spells, and psychic claims are stage, cultural, or psychological phenomena in this system; they are not empirical mechanisms.",
    "astrology": "Astrology is a cultural and symbolic system; it is not an empirical model of personality or events.",
    "tesla_legend": "Tesla demonstrated AC polyphase power, the induction motor, Tesla coils, and radio. Wardenclyffe was an unfinished wireless-power experiment, not a verified free-energy system. Eiffel Tower free-energy stories are not supported by the historical record.",
    "perpetual_motion": "Perpetual motion and over-unity claims conflict with conservation of energy. In physics, free energy is a thermodynamic potential, not unlimited power.",
    "pseudoscience": "The claim uses scientific-sounding language without a testable mechanism or evidence.",
    "bio_resonator": "The bio-resonator proposal uses physics-sounding language but provides no peer-reviewed mechanism, independent measurement, or replication. Landauer's principle is a lower bound on dissipation, not a free-energy source. Treat it as a symbolic hypothesis, not a validated device or physical law.",
}


class BoundaryError(ValueError):
    """Raised when a claim is empty."""


def classify(claim) -> dict[str, Any]:
    text = str(claim or "").strip()
    if not text:
        raise BoundaryError("claim is required")
    lower = text.lower()
    matches = []
    for category, words in CATEGORIES:
        for word in words:
            if word in lower:
                matches.append({"category": category, "matched": word})
                break
    if not matches:
        return {
            "ok": True,
            "claim": text,
            "category": "unclassified",
            "label": "not assessed",
            "matches": [],
            "reason": "No pseudoscience keyword matched. This does not confirm the claim.",
            "disclosure": DISCLOSURE,
        }
    primary = matches[0]["category"]
    return {
        "ok": True,
        "claim": text,
        "category": primary,
        "label": "not science",
        "matches": matches,
        "reason": REASONS[primary],
        "disclosure": DISCLOSURE,
    }


def text() -> str:
    lines = [
        "VOIDAI boundary classifier:",
        "- boundary CLAIM",
        "",
        "It labels alchemy, magic, astrology, Tesla/Eiffel free-energy legends,",
        "perpetual motion, and similar claims",
        "as non-science. It does not implement them.",
        "",
        DISCLOSURE,
    ]
    return "\n".join(lines)
