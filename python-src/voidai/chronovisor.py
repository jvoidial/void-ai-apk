"""Symbolic chronovisor timeline for VOIDAI.

This is a stored timeline of forecasts, outcomes, and scenario branches. It is
not a chronovisor device, not actual past-viewing, and not precognition.
"""

from __future__ import annotations

import math
from typing import Any

from . import predict

DISCLOSURE = (
    "Symbolic timeline and forecast ledger. This is not actual past-viewing, "
    "not a chronovisor device, and not precognition. It displays stored "
    "forecasts, outcomes, and scenario branches only."
)

GEOMETRY_DISCLOSURE = (
    "Symbolic probability geometry over stored scenarios. It is not physical "
    "geometry, not past-viewing, not precognition, and not a claim of certainty."
)

_SCENARIO_TESTS = {
    "base": "the current trend, constraints, and leading indicators stay roughly constant",
    "upside": "the leading indicators improve and none of the falsifiers fire",
    "downside": "a falsifier fires or a constraint tightens",
}


def _normalize_question(text) -> str:
    return str(text or "").strip().rstrip("?").strip().lower()


def _stored_forecast(question, user=None):
    items = predict.list_forecasts(user).get("forecasts") or []
    key = _normalize_question(question)
    for item in items:
        if _normalize_question(item.get("question")) == key:
            return item
    return None


def _branch(item, index, total):
    if isinstance(item, dict):
        name = str(item.get("name") or ("branch_%d" % (index + 1)))
        description = str(item.get("description") or name)
        probability = item.get("probability")
        what = item.get("what_would_have_to_be_true") or _SCENARIO_TESTS.get(
            name, "the stated assumptions hold for the horizon"
        )
    else:
        name = str(item)
        description = str(item)
        probability = None
        what = _SCENARIO_TESTS.get(name, "the stated assumptions hold for the horizon")
    try:
        probability = float(probability)
    except (TypeError, ValueError):
        probability = 1.0 / max(1, int(total))
    return {
        "name": name,
        "probability": probability,
        "description": description,
        "what_would_have_to_be_true": what,
    }


def timeline(user=None, limit=30) -> dict[str, Any]:
    data = predict.list_forecasts(user)
    events = []
    for item in data["forecasts"]:
        events.append({
            "at": item.get("created_at"),
            "kind": "forecast_opened",
            "id": item.get("id"),
            "question": item.get("question"),
            "status": item.get("status"),
            "outcome": item.get("outcome"),
        })
        if item.get("resolved_at"):
            events.append({
                "at": item.get("resolved_at"),
                "kind": "forecast_resolved",
                "id": item.get("id"),
                "question": item.get("question"),
                "status": item.get("status"),
                "outcome": item.get("outcome"),
            })
    events.sort(key=lambda event: event.get("at") or "", reverse=True)
    events = events[:max(1, int(limit))]
    return {"ok": True, "events": events, "count": len(events), "disclosure": DISCLOSURE}


def scenarios(question, user=None) -> dict[str, Any]:
    stored = _stored_forecast(question, user)
    if stored:
        raw = list(stored.get("scenarios") or [])
        branches = [_branch(item, index, len(raw)) for index, item in enumerate(raw)]
        return {
            "ok": True,
            "source": "stored",
            "forecast_id": stored.get("id"),
            "question": stored.get("question"),
            "horizon": stored.get("horizon"),
            "scenarios": branches,
            "indicators": list(stored.get("indicators") or []),
            "falsifiers": list(stored.get("falsifiers") or []),
            "confidence": stored.get("confidence"),
            "confidence_label": stored.get("confidence_label"),
            "disclosure": DISCLOSURE,
        }
    base = predict.template(question)
    branches = [
        _branch(item, index, len(base["scenarios"]))
        for index, item in enumerate(base["scenarios"])
    ]
    return {
        "ok": True,
        "source": "template",
        "forecast_id": None,
        "question": base["question"],
        "horizon": base["horizon"],
        "scenarios": branches,
        "indicators": base["indicators"],
        "falsifiers": base["falsifiers"],
        "confidence": base["confidence"],
        "confidence_label": base["confidence_label"],
        "disclosure": DISCLOSURE,
    }


def geometry(question, user=None) -> dict[str, Any]:
    base = scenarios(question, user)
    branches = list(base["scenarios"])
    if not branches:
        raise ValueError("no scenarios to map")
    count = len(branches)
    probabilities = [max(0.0, float(item.get("probability", 0.0))) for item in branches]
    total = sum(probabilities)
    if total <= 0:
        probabilities = [1.0 / count] * count
    else:
        probabilities = [value / total for value in probabilities]
    rounded = [round(value, 4) for value in probabilities]
    if rounded:
        rounded[-1] = round(rounded[-1] + (1.0 - sum(rounded)), 4)
    for item, probability in zip(branches, rounded):
        item["probability"] = probability
    entropy = -sum(p * math.log2(p) for p in probabilities if p > 0)
    max_entropy = math.log2(count) if count > 1 else 0.0
    normalized = entropy / max_entropy if max_entropy else 0.0
    concentration = 1.0 - normalized
    dominant = max(zip(branches, rounded), key=lambda pair: pair[1])
    spread = max(rounded) - min(rounded)
    vertices = [
        {"name": item["name"], "probability": probability}
        for item, probability in zip(branches, rounded)
    ]
    return {
        "ok": True,
        "source": base.get("source"),
        "forecast_id": base.get("forecast_id"),
        "question": base["question"],
        "geometry": {
            "kind": "probability_simplex",
            "dimensions": count,
            "vertices": vertices,
            "centroid": [round(1.0 / count, 4)] * count,
            "entropy_bits": round(entropy, 4),
            "max_entropy_bits": round(max_entropy, 4),
            "normalized_entropy": round(normalized, 4),
            "concentration": round(concentration, 4),
            "dominant_branch": dominant[0]["name"],
            "dominant_probability": round(dominant[1], 4),
            "spread": round(spread, 4),
        },
        "tree": {
            "root": {
                "kind": "question",
                "label": base["question"],
                "horizon": base.get("horizon"),
                "confidence": base.get("confidence"),
            },
            "scenarios": branches,
            "indicators": base.get("indicators") or [],
            "falsifiers": base.get("falsifiers") or [],
        },
        "disclosure": GEOMETRY_DISCLOSURE,
    }


def ledger(user=None) -> dict[str, Any]:
    items = predict.list_forecasts(user)
    summary = predict.score(user)
    return {
        "ok": True,
        "forecasts": items["forecasts"],
        "score": summary,
        "disclosure": DISCLOSURE,
    }


def text(user=None) -> str:
    data = timeline(user, limit=20)
    lines = ["VOIDAI chronovisor (symbolic timeline, not past-viewing):"]
    for event in data["events"]:
        lines.append("- %s %s %s: %s" % (
            event.get("at"), event.get("kind"), event.get("id"), event.get("question"),
        ))
    if not data["events"]:
        lines.append("- no timeline events yet; create a forecast with `voidai predict new QUESTION`")
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)
