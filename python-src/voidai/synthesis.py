"""Bounded synthesis across the local indexes, forecasts, and symbolic geometry.

The report always answers with five labelled layers: index, calculation,
forecast, mythic, and gap. It never calls a symbol a measurement, never turns a
forecast into certainty, and never claims omniscience or past-viewing.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any

from . import archetypes, atlas, engine, geometric, predict, scan

MAX_QUESTION = 4000
MAX_MATCHES = 6
TRUTH = "mixed"

DISCLOSURE = (
    "Bounded synthesis. Index entries are local metadata, calculations use stated "
    "inputs, forecasts are probabilistic, and the mythic layer is symbolic or "
    "fiction. Not omniscience, not live search, not past-viewing, not real magic, "
    "and not a located person. A gap is part of the answer."
)

ADDRESS_RE = re.compile(
    r"\b\d{1,4}\s+[A-Za-z][A-Za-z0-9' .-]{1,60}?"
    r"\b(?:road|street|avenue|lane|drive|close|court|way|place|crescent|"
    r"terrace|gardens|walk|mews|grove|hill)\b",
    re.IGNORECASE,
)
POSTCODE_RE = re.compile(r"\b[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}\b", re.IGNORECASE)


def _seed(text: str) -> int:
    return int(hashlib.sha1(text.encode("utf-8"), usedforsecurity=False).hexdigest()[:8], 16)


def _figures(text: str, user=None, limit: int = 3) -> list[dict[str, Any]]:
    state = engine.snapshot(user)
    model = geometric.load_model(user)
    families = ["rosette", "spiral", "labyrinth"] if ADDRESS_RE.search(text) else ["rosette", "spiral", "polygon"]
    rows = []
    for family in families[:limit]:
        figure = geometric.spec(family, _seed(text + family), state, model)
        rows.append({
            "family": family,
            "key": geometric.key_for(figure),
            "symmetry": figure["symmetry"],
            "ratio": figure["ratio"],
            "gate": "open" if geometric.gate_ok(family, state) else "closed",
        })
    return rows


def _matches(text: str, user=None, limit: int = MAX_MATCHES) -> list[dict[str, Any]]:
    rows = atlas.universe_lookup(text, limit=limit, user=user)
    return [
        {
            "title": row.get("title"),
            "source": row.get("source"),
            "category": row.get("category"),
            "claim": row.get("claim"),
            "summary": str(row.get("summary") or "")[:320],
            "url": row.get("url") or "",
        }
        for row in rows
    ]


def report(question, user=None) -> dict[str, Any]:
    """Build a bounded five-layer answer for any non-empty question."""
    text = str(question or "").strip()
    if not text:
        return {"ok": False, "error": "a question is required", "disclosure": DISCLOSURE}
    if len(text) > MAX_QUESTION:
        text = text[:MAX_QUESTION]

    coverage = scan.scan(user=user)
    totals = coverage.get("totals") or {}
    matches = _matches(text, user=user)
    brief = predict.brief(text)
    figures = _figures(text, user=user)
    archetype_matches = archetypes.find(text)
    archetypes_layer = [
        {
            "id": item.get("id"),
            "title": item.get("title"),
            "kind": item.get("kind"),
            "boundary": item.get("boundary"),
        }
        for item in archetype_matches[:3]
    ]

    private_address = bool(ADDRESS_RE.search(text) or POSTCODE_RE.search(text))
    gaps = list(brief.get("not_calculable") or [])
    if private_address:
        gaps.append("private-address inference (occupants, security, ownership, or hidden events)")
    gaps.extend([
        "unindexed facts not present in the local atlas",
        "real supernatural power, past-viewing, or a located person",
    ])
    # Keep the list bounded and stable.
    gaps = list(dict.fromkeys(gaps))

    return {
        "ok": True,
        "question": text,
        "truth": TRUTH,
        "omniscience": False,
        "private_address": private_address,
        "layers": {
            "index": {
                "coverage": totals,
                "matches": matches,
                "note": "local catalog matches, not live search",
            },
            "calculation": {
                "domains": list(brief.get("domains") or []),
                "primary": brief.get("primary"),
                "calculable": list(brief.get("calculable") or []),
                "not_calculable": list(brief.get("not_calculable") or []),
                "method": brief.get("method"),
            },
            "forecast": {
                "forecast": brief.get("forecast"),
                "indicators": list(brief.get("indicators") or []),
                "falsifiers": list(brief.get("falsifiers") or []),
                "confidence": "low" if not brief.get("domains") else "moderate",
                "note": "probabilistic, not a guaranteed date or outcome",
            },
            "mythic": {
                "label": "symbolic and fictional layer",
                "fiction": True,
                "figures": figures,
                "archetypes": archetypes_layer,
                "note": (
                    "A symbol can organise a story or a reading. It is not a "
                    "measurement of a place, person, object, or event."
                ),
            },
            "gap": {
                "not_calculable": gaps,
                "coverage": coverage.get("coverage"),
                "note": "what is missing is part of the answer, not a hidden unlock",
            },
        },
        "disclosure": DISCLOSURE,
    }


def text(data=None, user=None) -> str:
    """Render a report as a compact terminal answer."""
    report_data = data if isinstance(data, dict) else report("", user=user)
    if not report_data.get("ok"):
        return "SYNTHESIS\n- error: " + str(report_data.get("error") or "unavailable")
    layers = report_data["layers"]
    index = layers["index"]
    calc = layers["calculation"]
    forecast = layers["forecast"]
    mythic = layers["mythic"]
    gap = layers["gap"]

    lines = [
        "VOIDAI SYNTHESIS (mixed truth; not omniscience)",
        "Question: " + report_data["question"],
        "",
        "[INDEX] local matches: %d" % len(index["matches"]),
    ]
    for item in index["matches"]:
        lines.append("  - %s [%s/%s] %s" % (
            item["title"], item["source"], item["claim"] or "unclassified", item["summary"][:160],
        ))
    if not index["matches"]:
        lines.append("  - no local entry; this is a coverage gap")
    lines.extend([
        "",
        "[CALCULATION] domains: " + (", ".join(calc["domains"]) or "general"),
        "  - calculable: " + ("; ".join(calc["calculable"]) or "state assumptions and units"),
        "  - not calculable: " + ("; ".join(calc["not_calculable"]) or "not stated"),
        "  - method: " + str(calc["method"] or "state the assumptions and the test"),
        "",
        "[FORECAST] confidence: " + forecast["confidence"],
    ])
    future = forecast.get("forecast") or {}
    for scenario in future.get("scenarios") or []:
        lines.append("  - %s: %s" % (scenario.get("name"), scenario.get("description")))
    if forecast["indicators"]:
        lines.append("  - indicators: " + "; ".join(forecast["indicators"][:4]))
    if forecast["falsifiers"]:
        lines.append("  - falsifiers: " + "; ".join(forecast["falsifiers"][:4]))
    lines.extend([
        "",
        "[MYTHIC] symbolic/fiction only",
    ])
    for figure in mythic["figures"]:
        lines.append("  - %s: key=%s symmetry=%d ratio=%.4f gate=%s" % (
            figure["family"], figure["key"], figure["symmetry"], figure["ratio"], figure["gate"],
        ))
    for item in mythic["archetypes"]:
        lines.append("  - archetype: %s (%s)" % (item["title"], item["kind"]))
    lines.extend([
        "",
        "[GAP] what this does not answer",
    ])
    for item in gap["not_calculable"][:8]:
        lines.append("  - " + item)
    if report_data.get("private_address"):
        lines.append("  - the address is treated as private; no occupant or security inference")
    lines.extend(["", "Boundary: " + report_data["disclosure"]])
    return "\n".join(lines)


def command(arg: str = "", user=None) -> str:
    """Handle ``@synthesis`` / ``/synthesis`` text."""
    return text(report(arg, user=user))
