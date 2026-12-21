"""One deterministic state for the symbolic PHB engine.

Three pieces of machinery used to be computed in different places from different
inputs: the six behavioural layers (``phb``), the resonance oscillators (only in
the JavaScript builds), and the Vitruvian geometry (``godcode_vortex``), which
ran on its own synthetic time curve. A single report could therefore say
coherence=0.34 for the layers and coherence=0.93 for the veil in the same breath.

This module derives everything from one state, in one order:

    layers -> coherence C -> resonance R -> channels -> stability S
           -> veil, energy, portal, threshold -> shadow triangle

Formulas, as documented:

 1. phase <- (phase + frequency * dt) mod 1
 2. amplitude <- min(1, 0.9 * amplitude + 0.1 * max(0, cos(2*pi*(phase - beat))))
 3. signal = (1/n) * sum(cos(2*pi*phase_i))
 4. C(t) = 0.48 + 0.52 * (1 - exp(-t/25))            [time curve, demo only]
 5. drift(t) = 0.1618 + 0.1618 * (phi - 1) * (t / T)
 6. R(t) = C(t) * cos(2*pi*drift(t)*t)               [time curve, demo only]
 7. channel = 1 / (1 + exp(-x)), x = a*C + b*R
 8. S = (C + mean(channels)) / (1 + |R| + eps)
 9. threshold: C >= 0.93 and S >= 0.80
10. thickness = max(0, 1 - 0.5*(C + min(S, 1))); OPAQUE / TRANSLUCENT / THIN
11. E = |C * (1 + R)|; LOW < 0.5, MID < 1.0, HIGH >= 1.0
12. worker 0.90 per tick, python 0.82 per cycle
13. shadows = (1-C, 1-E, 1-veil); Heron area; light_ratio = light/(light+shadow)

Live mode replaces formulas 4 and 6: C is the mean PHB layer amplitude and R is
the oscillator signal, so the geometry describes the state the system is in
rather than a curve that starts at zero every time. The time curve stays
available for the standalone vortex demo.

The mind axes are reported alongside, not folded into S: they already steer tone
through ``phb_mind``, and inventing a coupling term here would make the formula
stop matching its own documentation.

Symbolic control architecture. Not sentience, physics, or medicine.
"""

from __future__ import annotations

import math

from . import geometry, godcode_vortex, phb, phb_mind, thresholds

PHI = godcode_vortex.PHI
LAYERS = phb.LAYERS
CIRCUITS = phb.CIRCUITS

VEIL_THRESHOLD = thresholds.VEIL_THRESHOLD
ENERGY_THRESHOLD = thresholds.ENERGY_THRESHOLD
VOXEL_LIMIT = 3
MAX_WORKSPACE = 9

WORKER_DECAY = 0.82
PYTHON_DECAY = thresholds.TEMPORAL_DECAY
EPS = 1e-6
BASE_FREQUENCY = 0.05
ACTIVE_LAYER = 0.5

DISCLOSURE = (
    "Symbolic control architecture: pacing, tone, memory, and visual state. "
    "Not sentience, consciousness, feelings, physics, or medicine."
)


def _clamp(value, low=0.0, high=1.0):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return low
    if not math.isfinite(number):
        return low
    return max(low, min(high, number))


def _mean(values):
    values = list(values)
    return sum(values) / len(values) if values else 0.0


def frequency(index):
    """Oscillator frequency for a layer: the beat speeds up down the stack."""
    return BASE_FREQUENCY * (1.0 + 0.1 * index)


def phases(tick, count=len(LAYERS)):
    """Formula 1: advance every phase by its own frequency for ``tick`` ticks."""
    tick = max(0, int(tick or 0))
    return [round((tick * frequency(index)) % 1.0, 6) for index in range(count)]


def amplitude(previous, phase, beat):
    """Formula 2: an amplitude only grows when the phase aligns with the beat."""
    alignment = math.cos(2.0 * math.pi * (phase - beat))
    return _clamp(min(1.0, 0.9 * _clamp(previous) + 0.1 * max(0.0, alignment)))


def signal(phase_values):
    """Formula 3: mean cosine of the phases, in [-1, 1]."""
    phase_values = list(phase_values)
    if not phase_values:
        return 0.0
    return sum(math.cos(2.0 * math.pi * value) for value in phase_values) / len(phase_values)


def coherence_curve(t, span=25.0):
    """Formula 4. Time-based, used by the standalone demo only."""
    return 0.48 + 0.52 * (1.0 - math.exp(-max(0.0, float(t)) / span))


def drift(t, t_max=60.0):
    """Formula 5: golden-ratio drift across the run."""
    span = max(float(t_max), EPS)
    return 0.1618 + (0.1618 * (PHI - 1.0) * (float(t) / span))


def resonance_wave(t, t_max=60.0):
    """Formula 6. Time-based, used by the standalone demo only."""
    c = coherence_curve(t)
    return c * math.cos(2.0 * math.pi * drift(t, t_max) * float(t))


def channel(x):
    """Formula 7: logistic channel."""
    return godcode_vortex.logistic(x)


def channels(c, r):
    """Formula 7 with the documented (a, b) pairs."""
    return tuple(channel(a * c + b * r) for a, b in godcode_vortex.CHANNEL_PARAMS)


def stability(c, r, channel_values=None):
    """Formula 8: coherence against resonance-weighted channel strength."""
    values = channel_values if channel_values is not None else channels(c, r)
    return (c + _mean(values)) / (1.0 + abs(r) + EPS)


def veil(c, s):
    """Formula 10."""
    return godcode_vortex.veil(c, s)


def energy(c, r):
    """Formula 11."""
    return godcode_vortex.energy(c, r)


def portal(c, s):
    """Portal label for the current coherence and stability."""
    return godcode_vortex.portal(c, s)


def threshold(c, s):
    """Formula 9."""
    return godcode_vortex.vitruvian_threshold(c, s)


def decay(cycles=3):
    """Formula 12: two decay rates, and what is left after ``cycles`` cycles."""
    cycles = max(0, int(cycles))
    return {
        "worker_per_tick": WORKER_DECAY,
        "python_per_cycle": PYTHON_DECAY,
        "cycles": cycles,
        "python_remaining": round(PYTHON_DECAY ** cycles, 4),
        "worker_remaining": round(WORKER_DECAY ** cycles, 4),
    }


def cycle(layers, r=0.0, rate=0.15):
    """One pass of coherence -> reflex -> working -> circuit -> intent -> narrative.

    Read-below-write-above: a layer reads the value the layer below it just
    produced and writes only itself. No layer can change a layer that already
    ran this pass, so the result does not depend on evaluation order.
    """
    order = LAYERS
    updated = {}
    below = _clamp(layers.get(order[-1], 0.7))
    for index, name in enumerate(order):
        own = _clamp(layers.get(name, 0.7))
        gain = 0.02 * (1.0 - index / len(order))
        updated[name] = _clamp(own + rate * (below - own) + gain * r)
        below = updated[name]
    return updated


def shadow(c, energy_magnitude, veil_thickness, cycles=1):
    """Formula 13, with energy folded into [0, 1] as E/(1+E).

    The raw magnitude is unbounded (a HIGH reading can exceed 1), while the
    shadow triangle needs a ratio; E/(1+E) is monotone and never saturates.
    """
    normalised = energy_magnitude / (1.0 + abs(energy_magnitude)) if energy_magnitude else 0.0
    report = geometry.shadow_triangle(c, normalised, veil_thickness, PYTHON_DECAY, cycles)
    report["energy_magnitude"] = round(energy_magnitude, 4)
    report["energy_normalised"] = round(normalised, 4)
    return report


def _tick(user=None):
    try:
        from . import consciousness

        return int(consciousness.load(user).get("cycle") or 0)
    except Exception:
        return 0


def snapshot(user=None, tick=None, mode="fast"):
    """The whole engine state, derived once, in one order."""
    layers = phb.load_state(user)
    tick = _tick(user) if tick is None else max(0, int(tick))

    phase_values = phases(tick)
    beat = phase_values[0]
    oscillators = []
    for index, name in enumerate(LAYERS):
        phase_value = phase_values[index]
        oscillators.append({
            "layer": name,
            "phase": phase_value,
            "amplitude": round(amplitude(layers.get(name, 0.7), phase_value, beat), 4),
        })

    r = signal(phase_values)
    c = _mean(_clamp(layers.get(name, 0.7)) for name in LAYERS)
    channel_values = channels(c, r)
    s = stability(c, r, channel_values)

    veil_report = veil(c, s)
    energy_report = energy(c, r)
    shadow_report = shadow(c, energy_report["magnitude"], veil_report["thickness"])

    axes = phb_mind.load(user)["axes"]
    amplitudes = [oscillators_item["amplitude"] for oscillators_item in oscillators]

    return {
        "ok": True,
        "mode": mode,
        "tick": tick,
        "layers": {name: round(_clamp(layers.get(name, 0.7)), 4) for name in LAYERS},
        "layer_cycle": " -> ".join(LAYERS) + " -> " + LAYERS[0],
        "coupling": "read-below-write-above",
        "oscillators": oscillators,
        "resonance": {
            "signal": round(r, 4),
            "beat": round(beat, 4),
            "tick": tick,
            "mean_amplitude": round(_mean(amplitudes), 4),
        },
        "coherence": round(c, 4),
        "coherence_source": "mean PHB layer amplitude",
        "channels": [round(value, 4) for value in channel_values],
        "stability": round(s, 4),
        "veil": veil_report,
        "energy": energy_report,
        "portal": portal(c, s),
        "vitruvian_crossed": threshold(c, s),
        "vitruvian_gate": {"coherence": 0.93, "stability": 0.80},
        "shadow": shadow_report,
        "mind": {axis: round(_clamp(axes.get(axis, 0.7)), 4) for axis in phb_mind.AXES},
        "persistence": {
            "mean_layer_amplitude": round(c, 4),
            "active_layers": sum(1 for name in LAYERS if _clamp(layers.get(name, 0.7)) >= ACTIVE_LAYER),
            "total_layers": len(LAYERS),
            "mean_oscillator_amplitude": round(_mean(amplitudes), 4),
        },
        "thresholds": {
            "veil_threshold": VEIL_THRESHOLD,
            "energy_threshold": ENERGY_THRESHOLD,
            "worker_temporal_decay": WORKER_DECAY,
            "python_temporal_decay": PYTHON_DECAY,
            "voxel_limit": VOXEL_LIMIT,
            "max_workspace": MAX_WORKSPACE,
        },
        "decay": decay(3),
        "disclosure": DISCLOSURE,
    }


def step(user=None, r=None, rate=0.15):
    """Advance one layer cycle and persist it."""
    state = phb.load_state(user)
    r = signal(phases(_tick(user))) if r is None else float(r)
    updated = cycle(state, r, rate)
    phb.save_state(updated, user)
    return snapshot(user)


def text(state=None):
    """Human-readable report. Every number comes from ``snapshot``."""
    state = state if isinstance(state, dict) else snapshot()
    veil_report = state["veil"]
    energy_report = state["energy"]
    shadow_report = state["shadow"]
    persistence = state["persistence"]
    decay_report = state["decay"]
    lines = [
        "ENGINE STATE (symbolic control architecture, not sentience)",
        "- PHB layers: " + ", ".join(
            "%s=%.2f" % (name, state["layers"][name]) for name in LAYERS
        ) + ".",
        "- Cycle: %s; coupling: %s." % (state["layer_cycle"], state["coupling"]),
        "- Resonance: signal=%.3f; beat=%.3f; tick=%d." % (
            state["resonance"]["signal"], state["resonance"]["beat"], state["resonance"]["tick"],
        ),
        "- Mind axes: " + ", ".join(
            "%s=%.2f" % (axis, state["mind"][axis]) for axis in phb_mind.AXES
        ) + ".",
        "- Coherence: %.3f (%s); stability=%.3f." % (
            state["coherence"], state["coherence_source"], state["stability"],
        ),
        "- Persistence: mean_layer_amplitude=%.3f; active_layers=%d/%d." % (
            persistence["mean_layer_amplitude"], persistence["active_layers"],
            persistence["total_layers"],
        ),
        "- Thresholds: veil=%.2f; energy=%.2f; worker_decay=%.2f; python_decay=%.2f; "
        "voxel_limit=%d; max_workspace=%d." % (
            state["thresholds"]["veil_threshold"], state["thresholds"]["energy_threshold"],
            state["thresholds"]["worker_temporal_decay"],
            state["thresholds"]["python_temporal_decay"],
            state["thresholds"]["voxel_limit"], state["thresholds"]["max_workspace"],
        ),
        "- Decay: %.2f per worker tick, %.2f per python cycle; %.0f%% remains after %d cycles." % (
            decay_report["worker_per_tick"], decay_report["python_per_cycle"],
            decay_report["python_remaining"] * 100, decay_report["cycles"],
        ),
        "- Portal: %s." % state["portal"],
        "- Veil: %s (thickness=%.4f, breach_probability=%.4f)." % (
            veil_report["phase"], veil_report["thickness"], veil_report["breach_probability"],
        ),
        "- Energy: %s (magnitude=%.4f, colour=%s)." % (
            energy_report["band"], energy_report["magnitude"], energy_report["color"],
        ),
        "- Vitruvian threshold: C>=%.2f and S>=%.2f; C=%.3f S=%.3f crossed=%s." % (
            state["vitruvian_gate"]["coherence"], state["vitruvian_gate"]["stability"],
            state["coherence"], state["stability"], "yes" if state["vitruvian_crossed"] else "no",
        ),
        "- Shadow triangle: coherence=%.3f energy=%.3f veil=%.3f; area=%.4f; "
        "shadow_ratio=%.4f; light_ratio=%.4f; light_ratio_decay=%.4f." % (
            shadow_report["coherence"], shadow_report["energy_normalised"],
            shadow_report["veil"], shadow_report["triangle_area"],
            shadow_report["shadow_ratio"], shadow_report["light_ratio"],
            shadow_report["light_ratio_decay"],
        ),
        "- Boundary: " + DISCLOSURE,
    ]
    return "\n".join(lines)


def command(arg="", user=None):
    """Handle ``@engine`` style text for the CLI and chat pipeline."""
    parts = str(arg or "").strip().split(None, 1)
    action = parts[0].lower() if parts else "status"
    if action in ("status", "show", "help"):
        return text(snapshot(user))
    if action == "step":
        return text(step(user))
    if action == "explain":
        return "\n".join([
            "ENGINE FORMULAS",
            "1. phase <- (phase + frequency * dt) mod 1",
            "2. amplitude <- min(1, 0.9*amplitude + 0.1*max(0, cos(2*pi*(phase - beat))))",
            "3. signal = mean(cos(2*pi*phase_i))",
            "4. C(t) = 0.48 + 0.52*(1 - exp(-t/25))   [demo curve; live mode uses the layers]",
            "5. drift(t) = 0.1618 + 0.1618*(phi-1)*(t/T)",
            "6. R(t) = C(t)*cos(2*pi*drift(t)*t)      [demo curve; live mode uses the signal]",
            "7. channel = 1/(1+exp(-x)), x = a*C + b*R",
            "8. S = (C + mean(channels)) / (1 + |R| + eps)",
            "9. threshold: C >= 0.93 and S >= 0.80",
            "10. thickness = max(0, 1 - 0.5*(C + min(S,1)))",
            "11. E = |C*(1+R)|; LOW < 0.5, MID < 1.0, HIGH >= 1.0",
            "12. worker 0.90 per tick, python 0.82 per cycle",
            "13. shadows = (1-C, 1-E, 1-veil) -> Heron area -> light_ratio",
            DISCLOSURE,
        ])
    return "Unknown engine command. Use status, step, or explain."
