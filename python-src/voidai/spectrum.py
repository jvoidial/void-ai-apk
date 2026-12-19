"""Map a symbolic state onto a visible wavelength, and find recurring states.

A colour is a descriptor of a state: the same state always maps to the same
nanometres. A recurrence is two ticks whose states sit close together, which is
the only honest sense in which a moment can be "recreated" here: the state came
back, and the figure for the earlier tick can be rebuilt and compared.

Nothing in a polymer, a spectrum, or an interference colour stores a past event.
The colours below are computed from numbers this program already holds.
"""

from __future__ import annotations

from . import clock, config, engine, geometric

WAVELENGTH_MIN = 380.0
WAVELENGTH_MAX = 750.0
MAX_SPAN = 96
MAX_PAIRS = 12
DEFAULT_TOLERANCE = 0.08

DISCLOSURE = (
    "Colour and recurrence are descriptors of a symbolic state. A wavelength is "
    "not a measurement of light, a spectrum does not store a past event, and a "
    "recurrence means the state came back, not that a moment was recovered."
)


def _clamp(value, low=0.0, high=1.0):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return low
    return max(low, min(high, number))


def wavelength(state):
    """380-750 nm from coherence, resonance, and energy. Deterministic."""
    coherence = _clamp(state.get("coherence"))
    signal = _clamp((float(state["resonance"]["signal"]) + 1.0) / 2.0)
    energy = _clamp(min(1.0, float(state["energy"]["magnitude"])))
    mix = _clamp(0.5 * coherence + 0.3 * signal + 0.2 * energy)
    return round(WAVELENGTH_MIN + (WAVELENGTH_MAX - WAVELENGTH_MIN) * mix, 1)


def colour(nm):
    """A hex colour for a wavelength, by the standard piecewise approximation."""
    nm = _clamp(nm, WAVELENGTH_MIN, WAVELENGTH_MAX)
    if nm < 440:
        red, green, blue = -(nm - 440) / 60.0, 0.0, 1.0
    elif nm < 490:
        red, green, blue = 0.0, (nm - 440) / 50.0, 1.0
    elif nm < 510:
        red, green, blue = 0.0, 1.0, -(nm - 510) / 20.0
    elif nm < 580:
        red, green, blue = (nm - 510) / 70.0, 1.0, 0.0
    elif nm < 645:
        red, green, blue = 1.0, -(nm - 645) / 65.0, 0.0
    else:
        red, green, blue = 1.0, 0.0, 0.0
    if nm < 420:
        fade = 0.3 + 0.7 * (nm - WAVELENGTH_MIN) / 40.0
    elif nm > 700:
        fade = 0.3 + 0.7 * (WAVELENGTH_MAX - nm) / 50.0
    else:
        fade = 1.0
    return "#%02x%02x%02x" % tuple(
        int(round(255 * _clamp(channel * fade))) for channel in (red, green, blue)
    )


def vector(state):
    """The four numbers a recurrence compares.

    Stability and energy are mapped by x/(1+x), which is bounded but injective:
    a plain clamp would make every state above the threshold look identical and
    turn unrelated ticks into false recurrences.
    """
    stability = max(0.0, float(state["stability"]))
    energy = max(0.0, float(state["energy"]["magnitude"]))
    return (
        _clamp(state.get("coherence")),
        stability / (1.0 + stability),
        _clamp((float(state["resonance"]["signal"]) + 1.0) / 2.0),
        energy / (1.0 + energy),
    )


def strip(user=None, span=24):
    """One row per tick: wavelength, colour, and whether a family is open."""
    span = max(1, min(MAX_SPAN, int(span)))
    now = engine.snapshot(user)["tick"]
    marks = set(clock.marks(user))
    frames = []
    for tick in range(max(0, now - span + 1), now + 1):
        state = engine.snapshot(user, tick=tick)
        nm = wavelength(state)
        frames.append({
            "tick": tick,
            "nm": nm,
            "colour": colour(nm),
            "open": len(geometric.open_families(state)),
            "origin": "clock" if tick in marks else "conversation",
        })
    return {
        "ok": True,
        "now": now,
        "span": span,
        "frames": frames,
        "disclosure": DISCLOSURE,
    }


def render_svg(data, width=720, height=56):
    """The strip as an SVG: one bar per tick, no script, no external references."""
    frames = data["frames"]
    if not frames:
        return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d"></svg>' % (width, height)
    bar = width / float(len(frames))
    bars = "".join(
        '<rect x="%.2f" y="0" width="%.2f" height="%d" fill="%s"/>'
        % (index * bar, bar + 0.5, height, frame["colour"])
        for index, frame in enumerate(frames)
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">'
        '<title>state spectrum, ticks %d-%d</title>%s</svg>'
    ) % (width, height, width, height, frames[0]["tick"], frames[-1]["tick"], bars)


def _distance(first, second):
    return sum((x - y) ** 2 for x, y in zip(first, second)) ** 0.5


def period(vectors, tolerance=DEFAULT_TOLERANCE, max_period=32):
    """The smallest period the window repeats on, or None.

    If a period exists, every pair it explains is structural: the state came back
    because the phases cycle, not because anything was recovered.
    """
    ticks = sorted(vectors)
    for candidate in range(1, min(max_period, max(1, len(ticks) // 2)) + 1):
        checked = [tick for tick in ticks if tick + candidate in vectors]
        if not checked:
            continue
        if all(_distance(vectors[tick], vectors[tick + candidate]) <= tolerance for tick in checked):
            return candidate
    return None


def recurrence(user=None, span=48, tolerance=DEFAULT_TOLERANCE, limit=MAX_PAIRS):
    """Ticks whose states sit within ``tolerance``: the re-creation moments.

    The comparison is a Euclidean distance over four normalised numbers. It says
    the state came back; it says nothing about what happened in between.
    """
    span = max(2, min(MAX_SPAN, int(span)))
    tolerance = _clamp(tolerance, 0.0, 1.0)
    now = engine.snapshot(user)["tick"]
    start = max(0, now - span + 1)
    vectors = {}
    for tick in range(start, now + 1):
        vectors[tick] = vector(engine.snapshot(user, tick=tick))
    ticks = sorted(vectors)
    pairs = []
    for first in range(len(ticks)):
        for second in range(first + 1, len(ticks)):
            a, b = ticks[first], ticks[second]
            distance = _distance(vectors[a], vectors[b])
            if distance <= tolerance:
                pairs.append({"earlier": a, "later": b, "distance": round(distance, 4)})
    pairs.sort(key=lambda item: (item["distance"], item["earlier"], item["later"]))
    found = period(vectors, tolerance)
    stationary = found == 1
    return {
        "ok": True,
        "now": now,
        "start": start,
        "checked": len(ticks),
        "tolerance": tolerance,
        "period": found if found and found > 1 else None,
        "stationary": stationary,
        "matches": len(pairs),
        "pairs": pairs[: max(1, min(MAX_PAIRS, int(limit)))],
        "disclosure": DISCLOSURE,
    }


def text(data=None, user=None):
    data = data if isinstance(data, dict) else strip(user)
    lines = [
        "STATE SPECTRUM (descriptor, not a measurement of light)",
        "- ticks %d..%d; %d frames." % (
            data["frames"][0]["tick"] if data["frames"] else 0,
            data["frames"][-1]["tick"] if data["frames"] else 0,
            len(data["frames"]),
        ),
    ]
    for frame in data["frames"]:
        lines.append("  t=%-4d %6.1f nm %s open=%d %s" % (
            frame["tick"], frame["nm"], frame["colour"], frame["open"], frame["origin"],
        ))
    lines.append("- boundary: " + DISCLOSURE)
    return "\n".join(lines)


def recurrence_text(data):
    lines = [
        "RECURRENCE (re-creation moments, by state distance)",
        "- checked %d ticks (%d..%d) within %.3f." % (
            data["checked"], data["start"], data["now"], data["tolerance"],
        ),
        "- matches: %d." % data["matches"],
    ]
    exact = [pair for pair in data["pairs"] if pair["distance"] == 0.0]
    if exact:
        intervals = sorted({pair["later"] - pair["earlier"] for pair in exact})
        lines.append(
            "- exact matches: %d, at intervals %s ticks. These are zero-crossings of the "
            "oscillator, not recovered moments." % (
                len(exact), ", ".join(str(value) for value in intervals),
            )
        )
    if data.get("stationary"):
        lines.append(
            "- the window is nearly stationary: consecutive ticks sit within tolerance, so "
            "these matches say the state barely moved, not that anything recurred."
        )
    elif data.get("period"):
        lines.append(
            "- structural period: %d ticks; every pair below follows from it, not from a "
            "coincidence." % data["period"]
        )
    for pair in data["pairs"]:
        lines.append("  t=%-4d recurs at t=%-4d distance=%.4f" % (
            pair["earlier"], pair["later"], pair["distance"],
        ))
    if not data["pairs"]:
        lines.append("  none in this window; widen the span or the tolerance.")
    lines.append("- boundary: " + DISCLOSURE)
    return "\n".join(lines)


def command(arg="", user=None):
    parts = str(arg or "").strip().split(None, 1)
    action = parts[0].lower() if parts else "strip"
    rest = parts[1].strip() if len(parts) > 1 else ""
    numbers = [int(token) for token in rest.split() if token.isdigit()]

    if action in ("strip", "show", "status"):
        return text(strip(user, span=numbers[0] if numbers else 24))
    if action in ("svg", "render"):
        return render_svg(strip(user, span=numbers[0] if numbers else 24))
    if action in ("recur", "recurrence", "moments"):
        return recurrence_text(recurrence(user, span=numbers[0] if numbers else 48))
    if action == "explain":
        return "\n".join([
            "STATE SPECTRUM AND RECURRENCE",
            "- a wavelength is computed from coherence, resonance, and energy, then "
            "mapped to a colour by the standard piecewise approximation.",
            "- a recurrence is a pair of ticks whose four-number state vectors sit within "
            "a tolerance. That is the only sense in which a moment is recreated here.",
            "- the earlier tick of a recurrence can be rebuilt exactly: `voidai geometric "
            "at TICK FAMILY` or `replay KEY` if the figure was unlocked.",
            "- a polymer's interference colours, a diffraction pattern, or a spectrum do not "
            "store past events; nothing here claims they do.",
            "- boundary: " + DISCLOSURE,
        ])
    return "Unknown spectrum command. Use strip, svg, recur, or explain."
