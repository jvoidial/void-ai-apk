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


DOMAINS = {
    "math": {
        "label": "Mathematics and polyhedra",
        "calculable": [
            ("polyhedron volume", "V from edge length for the five Platonic solids"),
            ("surface area", "A from edge length; both are exact for a given solid"),
            ("maze path length", "shortest path through a generated maze by BFS"),
            ("symmetry order", "rotation group order of the solid"),
        ],
        "not_calculable": [
            "which theorem a mathematician will prove next",
            "whether an unproven conjecture is true",
        ],
        "method": "state the object, the formula, and the units; check with a second derivation",
        "indicators": ["the object is fully specified", "the formula is named", "a second derivation agrees"],
        "falsifiers": ["a second derivation disagrees", "units do not cancel"],
    },
    "chemistry": {
        "label": "Chemistry",
        "calculable": [
            ("stoichiometry", "moles, limiting reagent, theoretical yield"),
            ("equilibrium", "concentrations from K and the initial state"),
            ("kinetics", "half-life and remaining mass from a rate constant"),
        ],
        "not_calculable": [
            "which experiment a chemist will run next",
            "a yield with no rate or equilibrium data",
        ],
        "method": "balance the equation, solve for the unknown, report units and uncertainty",
        "indicators": ["balanced equation", "known K or k", "temperature and pressure stated"],
        "falsifiers": ["measured yield falls outside the predicted interval", "K or k is unknown"],
    },
    "biology": {
        "label": "Biology",
        "calculable": [
            ("population growth", "size under a stated growth rate and carrying capacity"),
            ("Mendelian ratios", "offspring ratios from stated genotypes"),
            ("enzyme rate", "Michaelis-Menten rate from Vmax and Km"),
        ],
        "not_calculable": [
            "what an organism will do",
            "a diagnosis or a treatment effect for a person",
        ],
        "method": "state the model and its assumptions; a model is not a measurement",
        "indicators": ["model assumptions hold", "input parameters measured, not assumed"],
        "falsifiers": ["observed values fall outside the model interval"],
    },
    "dna": {
        "label": "DNA and sequence",
        "calculable": [
            ("GC content", "count of G and C over length"),
            ("reverse complement", "exact base pairing"),
            ("translation", "codons to amino acids under the standard table"),
            ("melting temperature", "an estimate from GC content and length"),
        ],
        "not_calculable": [
            "an organism's phenotype from sequence alone",
            "ancestry or identity from a short sequence without a reference panel",
        ],
        "method": "state the sequence, the table, and the reference; report the estimate as an estimate",
        "indicators": ["sequence length", "reference table version", "GC fraction"],
        "falsifiers": ["a second table disagrees", "the reference panel is missing"],
    },
    "history": {
        "label": "History and provenance",
        "calculable": [
            ("dating bounds", "radiocarbon and stratigraphic intervals, with error bars"),
            ("ordering", "which of two dated sources is earlier"),
            ("provenance", "whether a document's chain of custody is consistent"),
        ],
        "not_calculable": [
            "an image of a past scene recovered from residual energy",
            "an unwitnessed event with no surviving trace",
            "what a person thought when no record survives",
        ],
        "method": "documents, archaeology, dating, and provenance; report absence of evidence as absence",
        "indicators": ["independent sources agree", "dating method stated", "chain of custody complete"],
        "falsifiers": ["a source is shown to be a forgery", "dating methods disagree beyond their intervals"],
    },
    "polymer": {
        "label": "Polymers (including polyhydroxybutyrate)",
        "calculable": [
            ("repeat-unit mass", "3-hydroxybutyrate C4H6O2, about 86.09 g/mol"),
            ("degree of polymerization", "Mn divided by the repeat-unit mass"),
            ("crystallinity", "from density against the crystalline and amorphous densities"),
            ("helix repeat", "PHB crystallises as a 2-1 helix, fibre repeat about 0.596 nm (reported)"),
            ("degradation half-life", "first-order loss from a stated rate constant and medium"),
        ],
        "not_calculable": [
            "a past event recovered from a polymer's colour, spectrum, or interference pattern",
            "the history of a sample from its spectrum alone, without a reference set",
            "the exact interference colour of a film without thickness and retardation",
        ],
        "method": "state the grade, the measurement, and the model; report a range, and cite "
                  "crystallography values as reported rather than measured here",
        "indicators": ["grade and Mn stated", "crystallinity measured, not assumed",
                       "degradation medium stated"],
        "falsifiers": ["measured Mn falls outside the interval", "the medium is not the one assumed"],
    },
    "engineering": {
        "label": "Engineering",
        "calculable": [
            ("load and tolerance", "stress from a stated load and cross-section"),
            ("budget and schedule", "a range from known rates and unknowns"),
            ("failure modes", "an enumeration from the design"),
        ],
        "not_calculable": [
            "the exact date a project ships",
            "whether an untested design will hold",
        ],
        "method": "state the load case, the margin, and the test that would settle it",
        "indicators": ["test coverage", "margin over requirement", "unknown count falling"],
        "falsifiers": ["a test exceeds the margin", "a new unknown appears late"],
    },
    "technology": {
        "label": "Technology and systems",
        "calculable": [
            ("capacity", "throughput from request rate, concurrency, and service time"),
            ("latency budget", "the sum of component latencies plus queueing allowance"),
            ("cost curve", "unit cost from fixed and variable rates at a stated volume"),
            ("reliability", "availability from component availability and redundancy"),
            ("adoption curve", "a range from current share, growth rate, and stated constraints"),
        ],
        "not_calculable": [
            "the exact date a specific product ships",
            "whether an untested system will hold under an unstated workload",
            "which company will win a market",
            "a stock price or valuation",
        ],
        "method": "state the workload, the component bounds, and the test; report a range and every assumption",
        "indicators": ["workload and service time measured", "component limits stated", "load-test coverage"],
        "falsifiers": [
            "a load test exceeds the capacity bound",
            "measured latency falls outside the budget",
            "a dependency limit is lower than assumed",
        ],
    },
}


def domains() -> list[dict[str, Any]]:
    """The forecast domains and what each one can and cannot calculate."""
    return [
        {
            "name": name,
            "label": value["label"],
            "calculable": [item[0] for item in value["calculable"]],
            "not_calculable": list(value["not_calculable"]),
        }
        for name, value in DOMAINS.items()
    ]


def domain(name) -> dict[str, Any]:
    key = str(name or "").strip().lower()
    if key not in DOMAINS:
        raise PredictError("unknown domain: %s (try %s)" % (name, ", ".join(DOMAINS)))
    value = DOMAINS[key]
    return {
        "ok": True,
        "name": key,
        "label": value["label"],
        "calculable": [{"name": item[0], "how": item[1]} for item in value["calculable"]],
        "not_calculable": list(value["not_calculable"]),
        "method": value["method"],
        "indicators": list(value["indicators"]),
        "falsifiers": list(value["falsifiers"]),
        "disclosure": DISCLOSURE,
    }


def template(question, domain_name=None) -> dict[str, Any]:
    text = str(question or "").strip()
    if not text:
        raise PredictError("question is required")
    if len(text) > MAX_QUESTION:
        raise PredictError("question is too long")
    chosen = domain(domain_name) if domain_name else None
    return {
        "question": text,
        "domain": chosen["name"] if chosen else None,
        "horizon": "90 days",
        "scenarios": [
            {"name": "base", "probability": 0.5, "description": "The current trend continues."},
            {"name": "upside", "probability": 0.25, "description": "Adoption or capability improves faster than the trend."},
            {"name": "downside", "probability": 0.25, "description": "A constraint, delay, or reversal slows the trend."},
        ],
        "indicators": list(chosen["indicators"]) if chosen else [
            "leading indicator 1: the measurable signal you will track",
            "leading indicator 2: a second independent signal",
            "leading indicator 3: an early warning signal",
        ],
        "falsifiers": list(chosen["falsifiers"]) if chosen else [
            "a measurable event that would prove this forecast wrong",
        ],
        "not_calculable": list(chosen["not_calculable"]) if chosen else [],
        "confidence": 0.5,
        "confidence_label": "moderate",
        "disclosure": DISCLOSURE,
    }


def new(question, horizon=None, confidence=0.5, scenarios=None, indicators=None, falsifiers=None, user=None, domain_name=None) -> dict[str, Any]:
    base = template(question, domain_name)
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
        "domain": base.get("domain"),
        "not_calculable": list(base.get("not_calculable") or []),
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
