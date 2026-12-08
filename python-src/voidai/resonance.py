"""Bounded symbolic resonance diagnostic.

Resonance measures how coherent the local symbolic state is across the PHB
layers, workspace attention, thresholds, Nora grounding, and continuity. It is
a diagnostic, not consciousness, sentience, or an intelligence score.
"""

from __future__ import annotations

from typing import Any

from . import config, consciousness, continuity, nora, phb, thresholds

RESONANCE_VERSION = "0.1"

DISCLOSURE = (
    "Symbolic resonance is a bounded coherence diagnostic over local state. It "
    "is not consciousness, sentience, feelings, superintelligence, or an "
    "intelligence score."
)

BAND_FLOOR = 0.34
BAND_SPAN = 0.44

WEIGHTS = {
    "layer_coherence": 0.25,
    "narrative_consistency": 0.20,
    "attention": 0.15,
    "persistence": 0.15,
    "threshold": 0.15,
    "grounding": 0.10,
}


def _clamp(value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return min(1.0, max(0.0, number))


def _round(value: float) -> float:
    return round(_clamp(value), 4)


def _band(value: float) -> str:
    if value >= 0.62:
        return "HIGH"
    if value >= 0.42:
        return "MID"
    if value >= 0.24:
        return "LOW"
    return "QUIET"


def _frequency(value: float) -> float:
    return _round(BAND_FLOOR + BAND_SPAN * _clamp(value))


def score(user: str | None = None) -> dict[str, Any]:
    uid = config.sanitize_user(user or config.default_user())
    phb_state = phb.load_state(uid)
    workspace = consciousness.load(uid)
    cont = continuity.load(uid)
    nora_state = nora.load(uid)
    threshold_state = thresholds.veil_state(uid)

    layers = [_clamp(phb_state.get(name, 0.0)) for name in phb.LAYERS]
    dispersion = max(layers) - min(layers) if layers else 0.0
    layer_coherence = 1.0 - dispersion

    narrative = _clamp(phb_state.get("narrative", 0.0))
    retention = _clamp(cont.get("turns", 0) / 10.0)
    narrative_consistency = 0.6 * narrative + 0.4 * retention

    attention_state = workspace.get("attention") or {}
    concentration = 1.0 - _clamp(attention_state.get("breadth", 0.0))
    crossed = 1.0 if attention_state.get("crossed") else 0.0
    attention = 0.7 * concentration + 0.3 * crossed

    persistence = _clamp(cont.get("turns", 0) / 12.0)
    threshold = _clamp(threshold_state.get("k_index", 0.0))

    grounding = 0.0
    if nora_state.get("name"):
        grounding += 0.75
    if nora_state.get("preferences"):
        grounding += 0.25
    grounding = _clamp(grounding)

    components = {
        "layer_coherence": layer_coherence,
        "narrative_consistency": narrative_consistency,
        "attention": attention,
        "persistence": persistence,
        "threshold": threshold,
        "grounding": grounding,
    }
    total = sum(WEIGHTS[name] * value for name, value in components.items())

    return {
        "ok": True,
        "engine": RESONANCE_VERSION,
        "user": uid,
        "score": _round(total),
        "band": _band(total),
        "frequency": _frequency(total),
        "components": {name: _round(value) for name, value in components.items()},
        "weights": dict(WEIGHTS),
        "state": {
            "turns": cont.get("turns", 0),
            "continuity": cont.get("continuity", 0.0),
            "phb": {name: _round(phb_state.get(name, 0.0)) for name in phb.LAYERS},
            "attention": {
                "focus": attention_state.get("focus", ""),
                "breadth": _round(attention_state.get("breadth", 0.0)),
                "crossed": bool(attention_state.get("crossed")),
            },
            "thresholds": {
                "k_index": _round(threshold_state.get("k_index", 0.0)),
                "veil": _round(threshold_state.get("veil", consciousness.VEIL_THRESHOLD)),
            },
        },
        "boundaries": {
            "consciousness": False,
            "sentience": False,
            "superintelligence": False,
            "note": "Resonance is coherence bookkeeping, not a mind.",
        },
        "disclosure": DISCLOSURE,
    }


def detail(user: str | None = None) -> dict[str, Any]:
    report = score(user)
    report["formula"] = " + ".join(
        "%.2f*%s" % (weight, name) for name, weight in WEIGHTS.items()
    )
    report["interpretation"] = (
        "Higher values mean the local symbolic state is more consistent across "
        "layers, narrative, attention, persistence, threshold, and grounding. "
        "They do not mean the system is more intelligent or conscious."
    )
    return report


def text(user: str | None = None) -> str:
    report = score(user)
    components = report["components"]
    lines = [
        "SYMBOLIC RESONANCE %s (diagnostic)" % RESONANCE_VERSION,
        "- score: %.2f" % report["score"],
        "- symbolic frequency: %.2f (band %s; not Hz)" % (report["frequency"], report["band"]),
        "- layer coherence: %.2f" % components["layer_coherence"],
        "- narrative consistency: %.2f" % components["narrative_consistency"],
        "- attention: %.2f" % components["attention"],
        "- persistence: %.2f" % components["persistence"],
        "- threshold: %.2f" % components["threshold"],
        "- grounding: %.2f" % components["grounding"],
        DISCLOSURE,
    ]
    return "\n".join(lines)
