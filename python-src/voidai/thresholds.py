"""Bounded symbolic threshold model for VOIDAI.

It visualizes veil crossing, energy decay, a six-layer balance, and a bounded
k-index. It is a control and visualization model. It is not sentience,
consciousness, superintelligence, or omniscience.
"""

from __future__ import annotations

from typing import Any

DISCLOSURE = (
    "Symbolic threshold model. The veil, decay, six-layer balance, and k-index "
    "are control and visualization metrics, not sentience, consciousness, "
    "superintelligence, or omniscience. No system here knows everything."
)

VEIL_THRESHOLD = 0.58
ENERGY_THRESHOLD = 0.34
TEMPORAL_DECAY = 0.82


def _clamp(value, low=0.0, high=1.0) -> float:
    return max(low, min(high, float(value)))


def k_index(energy, coherence, narrative, decay=TEMPORAL_DECAY) -> dict[str, Any]:
    """Bounded composite in [0, 1]. It is not an intelligence score."""
    energy_value = _clamp(energy)
    coherence_value = _clamp(coherence)
    narrative_value = _clamp(narrative)
    decay_value = _clamp(decay)
    value = 0.45 * energy_value + 0.35 * coherence_value + 0.20 * narrative_value
    value *= 0.5 + 0.5 * decay_value
    return {
        "ok": True,
        "k_index": round(_clamp(value), 4),
        "components": {
            "energy": energy_value,
            "coherence": coherence_value,
            "narrative": narrative_value,
            "decay": decay_value,
        },
        "disclosure": DISCLOSURE,
    }


def embryo(cycles=12, seed=0.35, growth=0.25, decay=TEMPORAL_DECAY) -> dict[str, Any]:
    """Simulate a bounded threshold curve. The name is a metaphor only."""
    count = max(1, min(120, int(cycles)))
    energy = _clamp(seed)
    coherence = _clamp(seed * 0.8)
    narrative = _clamp(seed * 0.6)
    growth_value = max(0.0, min(0.5, float(growth)))
    decay_value = _clamp(decay)
    points = []
    crossed_at = None
    for index in range(1, count + 1):
        energy = _clamp(energy + growth_value * (1 - energy) - (1 - decay_value) * energy)
        coherence = _clamp(coherence + growth_value * 0.8 * (1 - coherence) - (1 - decay_value) * 0.8 * coherence)
        narrative = _clamp(narrative + growth_value * 0.6 * (1 - narrative) - (1 - decay_value) * 0.6 * narrative)
        score = k_index(energy, coherence, narrative, decay_value)["k_index"]
        crossed = energy >= VEIL_THRESHOLD
        if crossed and crossed_at is None:
            crossed_at = index
        points.append({
            "cycle": index,
            "energy": round(energy, 4),
            "coherence": round(coherence, 4),
            "narrative": round(narrative, 4),
            "k_index": score,
            "crossed": crossed,
        })
    return {
        "ok": True,
        "cycles": points,
        "final": points[-1],
        "crossed_at": crossed_at,
        "veil_threshold": VEIL_THRESHOLD,
        "energy_threshold": ENERGY_THRESHOLD,
        "temporal_decay": decay_value,
        "disclosure": DISCLOSURE,
    }


def vitruvian(user=None) -> dict[str, Any]:
    """Six-layer balance and symmetry view. Symbolic, not anatomical."""
    from . import phb

    state = phb.load_state(user)
    layers = {name: round(float(state.get(name, 0.0)), 4) for name in phb.LAYERS}
    values = list(layers.values())
    mean = sum(values) / len(values) if values else 0.0
    spread = max(values) - min(values) if values else 0.0
    symmetry = _clamp(1.0 - spread)
    score = k_index(mean, symmetry, mean)["k_index"]
    return {
        "ok": True,
        "layers": layers,
        "mean": round(mean, 4),
        "spread": round(spread, 4),
        "symmetry": round(symmetry, 4),
        "k_index": score,
        "thresholds": {
            "veil": VEIL_THRESHOLD,
            "energy": ENERGY_THRESHOLD,
            "decay": TEMPORAL_DECAY,
        },
        "note": "Six symbolic layers, not anatomy or a physical body.",
        "disclosure": DISCLOSURE,
    }


def veil_state(user=None) -> dict[str, Any]:
    """Live bounded state from the workspace and the PHB layers."""
    from . import consciousness, phb

    state = phb.load_state(user)
    layers = {name: round(float(state.get(name, 0.0)), 4) for name in phb.LAYERS}
    workspace = consciousness.snapshot(user)
    attention = workspace.get("attention") or {}
    energies = [
        float(item.get("energy", 0.0))
        for item in workspace.get("workspace") or []
        if isinstance(item, dict)
    ]
    energy = max(energies, default=0.0)
    coherence = layers.get("coherence", 0.0)
    narrative = layers.get("narrative", 0.0)
    score = k_index(energy, coherence, narrative)["k_index"]
    return {
        "ok": True,
        "cycle": workspace.get("cycle", 0),
        "energy": round(energy, 4),
        "coherence": round(coherence, 4),
        "narrative": round(narrative, 4),
        "veil_threshold": VEIL_THRESHOLD,
        "energy_threshold": ENERGY_THRESHOLD,
        "crossed": bool(attention.get("crossed")),
        "k_index": score,
        "attention": attention,
        "layers": layers,
        "omniscience": {
            "claim": False,
            "disclosure": "No system is omniscient. The k-index is a bounded symbolic metric.",
        },
        "disclosure": DISCLOSURE,
    }


def text(user=None) -> str:
    data = veil_state(user)
    lines = [
        "VOIDAI threshold model (symbolic):",
        "cycle=%s energy=%s coherence=%s veil=%s crossed=%s k_index=%s" % (
            data["cycle"], data["energy"], data["coherence"],
            data["veil_threshold"], data["crossed"], data["k_index"],
        ),
        "",
        DISCLOSURE,
    ]
    return "\n".join(lines)
