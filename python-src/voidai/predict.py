"""Structured forecast ledger with calibration for VOIDAI.

Forecasts are stored estimates with horizons, scenarios, leading indicators,
falsifiers, and confidence labels. They are not certainty, not precognition,
and never include invented citations or exact future dates.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
from datetime import datetime, timezone
from typing import Any

from . import config

DISCLOSURE = (
    "Structured forecasts, not certainty. No invented citations, no exact "
    "future dates, and no claim of precognition. Track the leading indicators "
    "and falsifiers, then resolve the forecast against what actually happened."
)

MAX_QUESTION = 500
MAX_FORECASTS = 500


class PredictError(ValueError):
    """Raised when a forecast input is invalid."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _path(user=None):
    return config.user_dir(user) / "predictions.json"


def _load(user=None) -> dict[str, Any]:
    try:
        with open(_path(user), "r", encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, dict) and isinstance(data.get("forecasts"), list):
            return data
    except (OSError, ValueError):
        pass
    return {"forecasts": []}


def _save(data: dict[str, Any], user=None) -> None:
    path = _path(user)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, path)


def _label(confidence: float) -> str:
    if confidence < 0.2:
        return "very low"
    if confidence < 0.4:
        return "low"
    if confidence < 0.6:
        return "moderate"
    if confidence < 0.8:
        return "high"
    return "very high"


def _outcome(value) -> float:
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    if isinstance(value, (int, float)) and value in (0, 1):
        return float(value)
    text = str(value or "").strip().lower()
    if text in ("1", "yes", "true", "hit", "happened", "resolved"):
        return 1.0
    if text in ("0", "no", "false", "miss", "did not happen"):
        return 0.0
    raise PredictError("outcome must be yes/no or 1/0")


def template(question) -> dict[str, Any]:
    text = str(question or "").strip()
    if not text:
        raise PredictError("question is required")
    if len(text) > MAX_QUESTION:
        raise PredictError("question is too long")
    return {
        "question": text,
        "horizon": "90 days",
        "scenarios": [
            {"name": "base", "probability": 0.5, "description": "The current trend continues."},
            {"name": "upside", "probability": 0.25, "description": "Adoption or capability improves faster than the trend."},
            {"name": "downside", "probability": 0.25, "description": "A constraint, delay, or reversal slows the trend."},
        ],
        "indicators": [
            "leading indicator 1: the measurable signal you will track",
            "leading indicator 2: a second independent signal",
            "leading indicator 3: an early warning signal",
        ],
        "falsifiers": [
            "a measurable event that would prove this forecast wrong",
        ],
        "confidence": 0.5,
        "confidence_label": "moderate",
        "disclosure": DISCLOSURE,
    }


def new(question, horizon=None, confidence=0.5, scenarios=None, indicators=None, falsifiers=None, user=None) -> dict[str, Any]:
    base = template(question)
    try:
        confidence_value = float(confidence)
    except (TypeError, ValueError) as exc:
        raise PredictError("confidence must be a number") from exc
    if not 0.0 <= confidence_value <= 1.0:
        raise PredictError("confidence must be between 0 and 1")
    forecast = {
        "id": "fc-" + hashlib.sha1((base["question"] + _now() + secrets.token_hex(4)).encode(), usedforsecurity=False).hexdigest()[:10],
        "created_at": _now(),
        "question": base["question"],
        "horizon": str(horizon or base["horizon"])[:80],
        "scenarios": list(scenarios or base["scenarios"]),
        "indicators": list(indicators or base["indicators"]),
        "falsifiers": list(falsifiers or base["falsifiers"]),
        "confidence": confidence_value,
        "confidence_label": _label(confidence_value),
        "status": "open",
        "outcome": None,
        "brier": None,
        "resolved_at": None,
        "notes": "",
        "disclosure": DISCLOSURE,
    }
    data = _load(user)
    data["forecasts"].insert(0, forecast)
    data["forecasts"] = data["forecasts"][:MAX_FORECASTS]
    _save(data, user)
    return {"ok": True, "forecast": forecast, "disclosure": DISCLOSURE}


def list_forecasts(user=None, status=None) -> dict[str, Any]:
    data = _load(user)
    items = data["forecasts"]
    if status:
        wanted = str(status).strip().lower()
        items = [item for item in items if item.get("status") == wanted]
    return {"ok": True, "forecasts": [dict(item) for item in items], "count": len(items), "disclosure": DISCLOSURE}


def resolve(forecast_id, outcome, notes="", user=None) -> dict[str, Any]:
    data = _load(user)
    target = None
    for item in data["forecasts"]:
        if item.get("id") == forecast_id:
            target = item
            break
    if target is None:
        raise PredictError("forecast not found: %s" % forecast_id)
    value = _outcome(outcome)
    target["outcome"] = value
    target["brier"] = (float(target.get("confidence", 0.5)) - value) ** 2
    target["status"] = "resolved"
    target["resolved_at"] = _now()
    target["notes"] = str(notes or "")[:500]
    _save(data, user)
    return {"ok": True, "forecast": dict(target), "disclosure": DISCLOSURE}


def score(user=None) -> dict[str, Any]:
    data = _load(user)
    resolved = [item for item in data["forecasts"] if item.get("status") == "resolved" and item.get("brier") is not None]
    buckets = []
    for low in (0.0, 0.2, 0.4, 0.6, 0.8):
        high = low + 0.2
        items = [
            item for item in resolved
            if low <= float(item.get("confidence", 0.0)) < high or (high == 1.0 and float(item.get("confidence", 0.0)) == 1.0)
        ]
        if items:
            buckets.append({
                "range": [low, high],
                "count": len(items),
                "mean_confidence": sum(float(item["confidence"]) for item in items) / len(items),
                "observed_rate": sum(float(item["outcome"]) for item in items) / len(items),
            })
    return {
        "ok": True,
        "total": len(data["forecasts"]),
        "open": sum(1 for item in data["forecasts"] if item.get("status") == "open"),
        "resolved": len(resolved),
        "mean_brier": sum(float(item["brier"]) for item in resolved) / len(resolved) if resolved else None,
        "buckets": buckets,
        "disclosure": DISCLOSURE,
    }


def text(user=None) -> str:
    data = _load(user)
    summary = score(user)
    lines = [
        "VOIDAI prediction ledger (structured forecasts, not certainty):",
        "total=%d open=%d resolved=%d mean_brier=%s" % (
            summary["total"], summary["open"], summary["resolved"],
            "n/a" if summary["mean_brier"] is None else "%.4f" % summary["mean_brier"],
        ),
    ]
    for item in data["forecasts"][:20]:
        lines.append("- %s [%s] %s (confidence %.2f, horizon %s)" % (
            item["id"], item["status"], item["question"], item["confidence"], item["horizon"],
        ))
    if not data["forecasts"]:
        lines.append("- no forecasts yet; use `voidai predict new QUESTION`")
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)
