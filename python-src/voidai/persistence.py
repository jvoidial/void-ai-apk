"""Dwell times, peak persistence, and band entropy for a symbolic series.

These are ordinary statistics computed on numbers the engine already produces:
run lengths above a threshold (dwell), 0-dimensional persistence of a 1-D signal
(peak prominence), and the Shannon entropy of the band distribution.

Nothing here is a measurement of the world. The series is a projection of
oscillator phases, and the thresholds are the engine's own constants.
"""

from __future__ import annotations

import math

from . import engine

FIELDS = ("coherence", "stability", "signal", "energy")
MAX_SPAN = 240
BANDS = 8
MAX_PEAKS = 24

DECLARED = {
    "energy_threshold": engine.ENERGY_THRESHOLD,
    "stability_gate": 1.0,
    "coherence_gate": 0.5,
    "veil_thin_below": 0.3,
    "veil_opaque_above": 0.7,
}

DISCLOSURE = (
    "Statistics over a symbolic series: dwell times, peak prominence, and band "
    "entropy. The thresholds are engine constants, the series is a projection of "
    "oscillator phases, and none of it measures the world."
)


def _value(state, field):
    if field == "signal":
        return float(state["resonance"]["signal"])
    if field == "energy":
        return float(state["energy"]["magnitude"])
    if field == "stability":
        return float(state["stability"])
    return float(state["coherence"])


def series(user=None, field="coherence", span=48):
    """One number per tick, oldest first."""
    field = str(field or "coherence").strip().lower()
    if field not in FIELDS:
        raise ValueError("field must be one of %s" % ", ".join(FIELDS))
    span = max(2, min(MAX_SPAN, int(span)))
    now = engine.snapshot(user)["tick"]
    start = max(0, now - span + 1)
    ticks = list(range(start, now + 1))
    values = [round(_value(engine.snapshot(user, tick=tick), field), 6) for tick in ticks]
    return {
        "ok": True,
        "field": field,
        "start": start,
        "now": now,
        "ticks": ticks,
        "values": values,
        "disclosure": DISCLOSURE,
    }


def _runs(values, predicate):
    lengths = []
    current = 0
    for value in values:
        if predicate(value):
            current += 1
        elif current:
            lengths.append(current)
            current = 0
    if current:
        lengths.append(current)
    return lengths


def dwell(values, threshold):
    """How long the series stays on each side of a threshold.

    A dwell run is a maximal stretch of consecutive ticks strictly above (or at
    or below) the threshold. Mean and max run length are the persistence of the
    band in the ordinary sense.
    """
    threshold = float(threshold)
    above = _runs(values, lambda value: value > threshold)
    below = _runs(values, lambda value: value <= threshold)

    def summarise(lengths):
        return {
            "runs": lengths,
            "count": len(lengths),
            "total": sum(lengths),
            "mean": round(sum(lengths) / len(lengths), 4) if lengths else 0.0,
            "max": max(lengths) if lengths else 0,
        }

    return {
        "ok": True,
        "threshold": threshold,
        "above": summarise(above),
        "below": summarise(below),
        "disclosure": DISCLOSURE,
    }


def prominence(values):
    """0-dimensional persistence of a 1-D signal, as peak prominence.

    For each strict local maximum, the prominence is its height minus the higher
    of the two basin minima reached before a taller point (or the series end).
    This is the merge-tree pairing restricted to a single dimension.
    """
    peaks = []
    count = len(values)
    for index in range(1, count - 1):
        value = values[index]
        if not (value > values[index - 1] and value >= values[index + 1]):
            continue
        left_min = value
        cursor = index - 1
        while cursor >= 0 and values[cursor] <= value:
            left_min = min(left_min, values[cursor])
            cursor -= 1
        right_min = value
        cursor = index + 1
        while cursor < count and values[cursor] <= value:
            right_min = min(right_min, values[cursor])
            cursor += 1
        peaks.append({
            "index": index,
            "value": round(value, 6),
            "prominence": round(value - max(left_min, right_min), 6),
        })
    peaks.sort(key=lambda item: (-item["prominence"], item["index"]))
    return {
        "ok": True,
        "peaks": peaks[:MAX_PEAKS],
        "total": len(peaks),
        "disclosure": DISCLOSURE,
    }


def entropy(values, bins=BANDS):
    """Shannon entropy of the value histogram, in bits."""
    bins = max(2, min(64, int(bins)))
    if not values:
        return {"ok": True, "bins": [], "entropy_bits": 0.0, "normalized": 0.0, "disclosure": DISCLOSURE}
    low, high = min(values), max(values)
    width = (high - low) / bins if high > low else 1.0
    counts = [0] * bins
    for value in values:
        index = bins - 1 if high == low else min(bins - 1, int((value - low) / width))
        counts[index] += 1
    total = float(len(values))
    entropy_bits = max(0.0, -sum(
        (count / total) * math.log2(count / total) for count in counts if count
    ))
    return {
        "ok": True,
        "bins": counts,
        "entropy_bits": round(entropy_bits, 4),
        "normalized": round(entropy_bits / math.log2(bins), 4),
        "disclosure": DISCLOSURE,
    }


def thresholds(user=None, span=48):
    """The engine's declared thresholds and how often the state is above them."""
    span = max(2, min(MAX_SPAN, int(span)))
    now = engine.snapshot(user)["tick"]
    start = max(0, now - span + 1)
    ticks = list(range(start, now + 1))
    rows = []
    for tick in ticks:
        state = engine.snapshot(user, tick=tick)
        thickness = max(0.0, 1.0 - 0.5 * (state["coherence"] + min(state["stability"], 1.0)))
        rows.append({
            "energy": float(state["energy"]["magnitude"]),
            "stability": float(state["stability"]),
            "coherence": float(state["coherence"]),
            "thickness": thickness,
        })
    total = float(len(rows))

    def share(predicate):
        return round(sum(1 for row in rows if predicate(row)) / total, 4)

    observed = {
        "energy_above_threshold": share(lambda row: row["energy"] >= DECLARED["energy_threshold"]),
        "stability_at_gate": share(lambda row: row["stability"] >= DECLARED["stability_gate"]),
        "coherence_at_gate": share(lambda row: row["coherence"] >= DECLARED["coherence_gate"]),
        # The engine compares strictly (thickness > 0.3), so 0.3 exactly is THIN.
        "veil_thin": share(lambda row: row["thickness"] <= DECLARED["veil_thin_below"]),
        "veil_translucent": share(
            lambda row: DECLARED["veil_thin_below"] < row["thickness"] <= DECLARED["veil_opaque_above"]
        ),
        "veil_opaque": share(lambda row: row["thickness"] > DECLARED["veil_opaque_above"]),
    }
    return {
        "ok": True,
        "start": start,
        "now": now,
        "ticks": len(ticks),
        "declared": dict(DECLARED),
        "observed": observed,
        "disclosure": DISCLOSURE,
    }


def report(user=None, span=48):
    """Everything above for one window, computed once."""
    coherence = series(user, "coherence", span)
    energy = series(user, "energy", span)
    values = coherence["values"]
    return {
        "ok": True,
        "field": "coherence",
        "start": coherence["start"],
        "now": coherence["now"],
        "values": values,
        "dwell_at_coherence_gate": dwell(values, DECLARED["coherence_gate"]),
        "dwell_energy_at_threshold": dwell(energy["values"], DECLARED["energy_threshold"]),
        "peaks": prominence(values),
        "entropy": entropy(values),
        "thresholds": thresholds(user, span),
        "disclosure": DISCLOSURE,
    }


def text(data=None, user=None):
    data = data if isinstance(data, dict) else report(user)
    peaks = data["peaks"]["peaks"]
    lines = [
        "PERSISTENCE (statistics over a symbolic series)",
        "- window: ticks %d..%d; coherence values: %d." % (
            data["start"], data["now"], len(data["values"]),
        ),
        "- dwell above coherence %.2f: %d runs, mean %.2f, max %d." % (
            DECLARED["coherence_gate"],
            data["dwell_at_coherence_gate"]["above"]["count"],
            data["dwell_at_coherence_gate"]["above"]["mean"],
            data["dwell_at_coherence_gate"]["above"]["max"],
        ),
        "- dwell above energy %.2f: %d runs, mean %.2f, max %d." % (
            DECLARED["energy_threshold"],
            data["dwell_energy_at_threshold"]["above"]["count"],
            data["dwell_energy_at_threshold"]["above"]["mean"],
            data["dwell_energy_at_threshold"]["above"]["max"],
        ),
        "- peaks: %d; strongest prominence %.4f at index %s." % (
            data["peaks"]["total"],
            peaks[0]["prominence"] if peaks else 0.0,
            peaks[0]["index"] if peaks else "-",
        ),
        "- band entropy: %.3f bits (normalized %.3f over %d bins)." % (
            data["entropy"]["entropy_bits"], data["entropy"]["normalized"], len(data["entropy"]["bins"]),
        ),
    ]
    for row in peaks[:5]:
        lines.append("  peak i=%-3d value=%.3f prominence=%.3f" % (
            row["index"], row["value"], row["prominence"],
        ))
    observed = data["thresholds"]["observed"]
    lines.append("- threshold shares: " + ", ".join(
        "%s=%.2f" % (name, value) for name, value in observed.items()
    ))
    lines.append("- boundary: " + DISCLOSURE)
    return "\n".join(lines)


def command(arg="", user=None):
    parts = str(arg or "").strip().split(None, 2)
    action = parts[0].lower() if parts else "report"
    numbers = [int(token) for token in parts[1:] if token.isdigit()]
    span = numbers[0] if numbers else 48

    if action in ("report", "status", "show"):
        return text(report(user, span))
    if action in ("dwell", "persistence"):
        values = series(user, "coherence", span)["values"]
        data = dwell(values, DECLARED["coherence_gate"])
        return "\n".join([
            "DWELL above coherence %.2f" % DECLARED["coherence_gate"],
            "- above: %d runs %s" % (data["above"]["count"], data["above"]["runs"]),
            "- below: %d runs %s" % (data["below"]["count"], data["below"]["runs"]),
            "- boundary: " + DISCLOSURE,
        ])
    if action in ("peaks", "prominence"):
        data = prominence(series(user, "coherence", span)["values"])
        lines = ["PEAK PERSISTENCE (prominence) - %d peaks" % data["total"]]
        for row in data["peaks"][:8]:
            lines.append("  i=%-3d value=%.3f prominence=%.3f" % (
                row["index"], row["value"], row["prominence"],
            ))
        lines.append("- boundary: " + DISCLOSURE)
        return "\n".join(lines)
    if action in ("entropy", "bands"):
        data = entropy(series(user, "coherence", span)["values"])
        return "\n".join([
            "BAND ENTROPY",
            "- bins: %s" % data["bins"],
            "- entropy: %.3f bits; normalized %.3f." % (data["entropy_bits"], data["normalized"]),
            "- boundary: " + DISCLOSURE,
        ])
    if action in ("thresholds", "gates"):
        data = thresholds(user, span)
        return "\n".join(
            ["THRESHOLDS (%d ticks)" % data["ticks"]] +
            ["  %-22s %.3f" % (name, value) for name, value in data["declared"].items()] +
            ["- observed: " + ", ".join("%s=%.2f" % (name, value) for name, value in data["observed"].items())] +
            ["- boundary: " + DISCLOSURE]
        )
    if action == "explain":
        return "\n".join([
            "PERSISTENCE",
            "- dwell: run lengths on each side of a threshold; mean and max are how "
            "long a band holds.",
            "- prominence: for each local maximum, its height minus the higher of the two "
            "basin minima before a taller point. This is 0-dimensional persistence for a "
            "1-D signal.",
            "- entropy: Shannon entropy of the value histogram, in bits, normalized by "
            "log2(bins).",
            "- thresholds: the engine's constants, with the share of ticks above each.",
            "- boundary: " + DISCLOSURE,
        ])
    return "Unknown persistence command. Use report, dwell, peaks, entropy, thresholds, or explain."
