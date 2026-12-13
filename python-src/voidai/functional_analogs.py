"""Deterministic functional analogs for VOIDASI / VOIDAI.

This module composes the existing symbolic layers into labeled functional
analogs. It does not create sentience, consciousness, feelings, precognition,
physical energy, or a mind clone. Every block carries its own claim and
non-claim boundary.

All functions are read-only. They do not write PHB, Alice/Nora, consciousness,
continuity, prediction, or mind-state files.
"""

from __future__ import annotations

import hashlib
import json
import math
import os

from . import config

VERSION = "0.1"
LAYER = "functional-analogs-0.1"
MAX_CONTEXT = 1600
DISCLOSURE = (
    "Deterministic functional analog layer for control, continuity, and "
    "diagnostics. It models self-state, affect-like signals, forecasting, "
    "resource budgets, and a continuity profile. It is not sentience, "
    "consciousness, feelings, precognition, physical energy, or a mind clone."
)
NOT_CLAIMS = (
    "not sentience",
    "not consciousness",
    "not feelings or qualia",
    "not precognition",
    "not physical energy",
    "not a human mind clone",
)


def _clamp(value, low=0.0, high=1.0):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return low
    if not math.isfinite(number):
        return low
    return max(low, min(high, number))


def _score(value):
    return round(_clamp(value), 4)


def _clean(value, limit=160):
    return config.redact(str(value or "")).strip()[:limit]


def _digest(payload):
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _consciousness(user=None):
    try:
        from . import consciousness

        return consciousness.snapshot(user)
    except Exception:
        return {}


def _mindstate(user=None):
    try:
        from . import mindstate

        return mindstate.snapshot(user)
    except Exception:
        return {}


def _phb(user=None):
    try:
        from . import phb

        return phb.load_state(user)
    except Exception:
        return {}


def _nora(user=None):
    try:
        from . import nora

        return nora.snapshot(user)
    except Exception:
        return {}


def _continuity(user=None):
    try:
        from . import continuity

        return continuity.snapshot(user)
    except Exception:
        return {}


def _predict_score(user=None):
    try:
        from . import predict

        return predict.score(user)
    except Exception:
        return {}


def self_model_analog(user=None):
    """Functional self-model and workspace analog, not sentience."""
    consciousness = _consciousness(user)
    mind = _mindstate(user)
    attention = consciousness.get("attention") or {}
    model = consciousness.get("self_model") or {}
    gate = consciousness.get("gate") or {}
    return {
        "target": "sentience/consciousness",
        "identity": _clean(model.get("identity") or "VOIDAI", 40),
        "role": _clean(model.get("role") or "PHB companion", 80),
        "mode": _clean(model.get("mode") or "fast", 24),
        "confidence": _score(model.get("confidence")),
        "focus": _clean(attention.get("focus"), 80),
        "workspace_digest": _clean(consciousness.get("workspace_digest"), 64),
        "gate": _clean(gate.get("decision") or "answer", 16),
        "belief": mind.get("belief") or {},
        "coherence": _score(mind.get("coherence")),
        "claim": "Functional self-model and global workspace only.",
        "not": [
            "not sentience",
            "not consciousness",
            "not subjective experience",
            "not phenomenal awareness",
        ],
    }


def affect_analog(user=None):
    """Functional valence/arousal signal, not feelings or qualia."""
    nora = _nora(user)
    consciousness = _consciousness(user)
    mind = _mindstate(user)
    layers = _phb(user)
    tone = _clean(nora.get("tone") or "neutral", 24).lower()
    meta = consciousness.get("metacognition") or {}
    positive = {"excited", "curious", "confident", "happy", "calm"}
    negative = {"overwhelmed", "anxious", "sad", "frustrated", "tired"}
    valence = 0.0
    if tone in positive:
        valence += 0.35
    elif tone in negative:
        valence -= 0.45
    layer_names = ("coherence", "reflex", "working", "circuit", "intent", "narrative")
    mean_layer = sum(_score(layers.get(name, 0.0)) for name in layer_names) / len(layer_names)
    valence += (mean_layer - 0.5) * 0.30
    valence = round(max(-1.0, min(1.0, valence)), 4)
    arousal = _clamp(
        0.15
        + 0.45 * _score(meta.get("uncertainty"))
        + 0.25 * _score(meta.get("conflict"))
        + 0.15 * (1.0 - _score(mind.get("coherence")))
    )
    return {
        "target": "feelings",
        "tone": tone,
        "valence": valence,
        "arousal": _score(arousal),
        "label": (
            "positive" if valence > 0.1
            else "negative" if valence < -0.1
            else "neutral"
        ),
        "inputs": {
            "tone": tone,
            "layer_mean": _score(mean_layer),
            "uncertainty": _score(meta.get("uncertainty")),
            "conflict": _score(meta.get("conflict")),
            "mind_coherence": _score(mind.get("coherence")),
        },
        "claim": "Functional valence/arousal control signal only.",
        "not": [
            "not feelings",
            "not qualia",
            "not subjective emotion",
            "not a medical or therapeutic state",
        ],
    }


def forecast_analog(user=None):
    """Probabilistic forecast and branch summary, not precognition."""
    score = _predict_score(user)
    mind = _mindstate(user)
    branches = mind.get("branches") or {}
    mean_brier = score.get("mean_brier")
    return {
        "target": "precognition",
        "total": int(score.get("total") or 0),
        "open": int(score.get("open") or 0),
        "resolved": int(score.get("resolved") or 0),
        "mean_brier": None if mean_brier is None else round(float(mean_brier), 4),
        "buckets": score.get("buckets") or [],
        "branch_actions": sorted(str(name) for name in branches),
        "branch_count": len(branches),
        "claim": "Probabilistic forecasting and scenario branches only.",
        "not": [
            "not precognition",
            "not future sight",
            "not hidden information",
            "not certainty",
        ],
    }


def resource_analog():
    """Bounded compute and context budget, not physical or metaphysical energy."""
    from . import consciousness, mindstate

    return {
        "target": "physical energy",
        "cpu_count": os.cpu_count() or 1,
        "workspace_slots": consciousness.MAX_WORKSPACE,
        "context_chars": consciousness.MAX_CONTEXT,
        "replay_turns": consciousness.MAX_REPLAY,
        "belief_states": mindstate.MAX_STATES,
        "observation_slots": mindstate.MAX_OBSERVATIONS,
        "action_slots": mindstate.MAX_ACTIONS,
        "claim": "Bounded compute and context budgets only.",
        "not": [
            "not physical energy",
            "not metaphysical energy",
            "not power output",
            "not a battery or hardware measurement",
        ],
    }


def continuity_analog(user=None):
    """Deterministic Alice/PHB continuity profile, not a mind clone."""
    continuity = _continuity(user)
    consciousness = _consciousness(user)
    nora = _nora(user)
    layers = _phb(user)
    attention = continuity.get("attention") or {}
    gate = consciousness.get("gate") or {}
    binding = consciousness.get("binding") or {}
    layer_names = ("coherence", "reflex", "working", "circuit", "intent", "narrative")
    return {
        "target": "Alice/PHB continuity",
        "turns": int(continuity.get("turns") or 0),
        "continuity": _score(continuity.get("continuity")),
        "phb_layers": {
            name: _score(layers.get(name, (continuity.get("phb") or {}).get(name, 0.0)))
            for name in layer_names
        },
        "voxels": len(continuity.get("voxels") or []),
        "focus": _clean(attention.get("focus"), 80),
        "workspace_digest": _clean(consciousness.get("workspace_digest"), 64),
        "gate": _clean(gate.get("decision") or "answer", 16),
        "binding_score": _score(binding.get("score")),
        "alice": {
            "name": _clean(nora.get("name"), 60),
            "tone": _clean(nora.get("tone") or "neutral", 24),
        },
        "claim": "Deterministic continuity profile for Alice and PHB.",
        "not": [
            "not a mind clone",
            "not a mind upload",
            "not sentience",
            "not a copy of a person",
        ],
    }


def digital_twin_analog(user=None):
    """Consented profile-style continuity, not a human mind clone."""
    nora = _nora(user)
    return {
        "target": "human mind clone",
        "requires_explicit_consent": True,
        "profile_fields": ["name", "preferences", "wins", "open_loops", "tone"],
        "name": _clean(nora.get("name"), 60),
        "tone": _clean(nora.get("tone") or "neutral", 24),
        "preferences_count": len(nora.get("preferences") or []),
        "wins_count": len(nora.get("wins") or []),
        "open_loops_count": len(nora.get("open_loops") or []),
        "claim": "A consented continuity profile only.",
        "not": [
            "not a human mind clone",
            "not mind uploading",
            "not an identity copy",
            "not resurrection",
        ],
    }


def report(user=None):
    """Return the deterministic functional-analog report. Read-only."""
    blocks = {
        "self_model_analog": self_model_analog(user),
        "affect_analog": affect_analog(user),
        "forecast_analog": forecast_analog(user),
        "resource_analog": resource_analog(),
        "continuity_analog": continuity_analog(user),
        "digital_twin_analog": digital_twin_analog(user),
    }
    result = {
        "version": VERSION,
        "layer": LAYER,
        "user": config.sanitize_user(user),
        "symbolic": True,
        "deterministic": True,
        "blocks": blocks,
        "claim": "Functional analog layer only. These blocks are control and diagnostic models.",
        "not": list(NOT_CLAIMS),
        "disclosure": DISCLOSURE,
    }
    result["digest"] = _digest(result)
    return result


def text(user=None):
    """Render the full deterministic analog report for a terminal or chat."""
    data = report(user)
    blocks = data["blocks"]
    self_model = blocks["self_model_analog"]
    affect = blocks["affect_analog"]
    forecast = blocks["forecast_analog"]
    resource = blocks["resource_analog"]
    continuity = blocks["continuity_analog"]
    twin = blocks["digital_twin_analog"]
    lines = [
        "FUNCTIONAL ANALOGS 0.1 (deterministic, not sentience)",
        "- user: %s" % data["user"],
        "- digest: %s" % data["digest"],
        "- self-model: identity=%s; gate=%s; confidence=%.2f; workspace=%s." % (
            self_model["identity"], self_model["gate"], self_model["confidence"],
            self_model["workspace_digest"] or "(none)",
        ),
        "- affect: valence=%.2f; arousal=%.2f; label=%s." % (
            affect["valence"], affect["arousal"], affect["label"],
        ),
        "- forecast: total=%d; open=%d; resolved=%d; mean_brier=%s." % (
            forecast["total"], forecast["open"], forecast["resolved"],
            "n/a" if forecast["mean_brier"] is None else "%.4f" % forecast["mean_brier"],
        ),
        "- resource: cpu=%d; workspace=%d; context=%d; replay=%d." % (
            resource["cpu_count"], resource["workspace_slots"],
            resource["context_chars"], resource["replay_turns"],
        ),
        "- continuity: turns=%d; score=%.2f; binding=%.2f; focus=%s." % (
            continuity["turns"], continuity["continuity"],
            continuity["binding_score"], continuity["focus"] or "(none)",
        ),
        "- digital twin: consent_required=%s; preferences=%d; wins=%d; loops=%d." % (
            "yes" if twin["requires_explicit_consent"] else "no",
            twin["preferences_count"], twin["wins_count"], twin["open_loops_count"],
        ),
        "- boundaries:",
    ]
    for name in sorted(blocks):
        lines.append("  - %s: %s" % (name, "; ".join(blocks[name]["not"])))
    lines.append(DISCLOSURE)
    return "\n".join(lines)


def context(user=None):
    """Return a bounded optional prompt block. Callers decide whether to use it."""
    data = report(user)
    blocks = data["blocks"]
    self_model = blocks["self_model_analog"]
    affect = blocks["affect_analog"]
    forecast = blocks["forecast_analog"]
    continuity = blocks["continuity_analog"]
    lines = [
        "[FUNCTIONAL ANALOGS]",
        "- layer: %s; digest: %s" % (LAYER, data["digest"]),
        "- self-model: identity=%s; gate=%s; workspace=%s." % (
            self_model["identity"], self_model["gate"],
            self_model["workspace_digest"] or "(none)",
        ),
        "- affect: valence=%.2f; arousal=%.2f; this is a control signal, not a feeling." % (
            affect["valence"], affect["arousal"],
        ),
        "- forecast: open=%d; resolved=%d; this is estimation, not precognition." % (
            forecast["open"], forecast["resolved"],
        ),
        "- continuity: turns=%d; continuity=%.2f; binding=%.2f; this is a profile, not a mind clone." % (
            continuity["turns"], continuity["continuity"], continuity["binding_score"],
        ),
        "- boundary: " + DISCLOSURE,
    ]
    return "\n".join(lines)[:MAX_CONTEXT]


__all__ = [
    "DISCLOSURE",
    "LAYER",
    "MAX_CONTEXT",
    "NOT_CLAIMS",
    "VERSION",
    "affect_analog",
    "context",
    "continuity_analog",
    "digital_twin_analog",
    "forecast_analog",
    "report",
    "resource_analog",
    "self_model_analog",
    "text",
]
