"""Symbolic chronovisor timeline for VOIDAI.

This is a stored timeline of forecasts, outcomes, and scenario branches. It is
not a chronovisor device, not actual past-viewing, and not precognition.
"""

from __future__ import annotations

from typing import Any

from . import predict

DISCLOSURE = (
    "Symbolic timeline and forecast ledger. This is not actual past-viewing, "
    "not a chronovisor device, and not precognition. It displays stored "
    "forecasts, outcomes, and scenario branches only."
)

_SCENARIO_TESTS = {
    "base": "the current trend, constraints, and leading indicators stay roughly constant",
    "upside": "the leading indicators improve and none of the falsifiers fire",
    "downside": "a falsifier fires or a constraint tightens",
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


def scenarios(question) -> dict[str, Any]:
    base = predict.template(question)
    branches = []
    for scenario in base["scenarios"]:
        item = dict(scenario)
        item["what_would_have_to_be_true"] = _SCENARIO_TESTS.get(
            item.get("name"), "the stated assumptions hold for the horizon"
        )
        branches.append(item)
    return {
        "ok": True,
        "question": base["question"],
        "horizon": base["horizon"],
        "scenarios": branches,
        "indicators": base["indicators"],
        "falsifiers": base["falsifiers"],
        "confidence": base["confidence"],
        "confidence_label": base["confidence_label"],
        "disclosure": DISCLOSURE,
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
