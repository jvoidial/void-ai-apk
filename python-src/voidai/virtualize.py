"""Map every state and mode onto geometry, and state what the map can answer.

A mode lens rescales a symbolic engine state by that mode's two circuit axes and
its fixed profile weights, then rebuilds the derived readings, so one tick can be
read twelve ways. The map is
bounded, deterministic, and standard-library only.

It is not a measurement, not a medical device, and not a forecast. It cannot
answer questions about meaning, the body, or specific future events, and it says
so instead of producing a confident-looking row.
"""

from __future__ import annotations

from . import engine, geometric, phb, phb_mind

MAX_TICKS = 24
MAX_ROWS = 384
TOP = 5
TRUTH = "none"

DISCLOSURE = (
    "Symbolic mapping only. A mode lens rescales a symbolic state; it does not "
    "measure a person, treat a body, predict an event, or answer a question "
    "about meaning. No row in this map is evidence about the world."
)

LIMITS = (
    "A mode changes the reading, never the engine state: the same tick is seen through twelve lenses.",
    "Rows are projections of oscillator phases with the current layers, not recordings of a past moment.",
    "An open gate means a shape was recorded, not that a claim is true.",
    "Questions about meaning, medicine, consciousness, or specific future events are refused, not mapped.",
)

MODE_PROFILE = {
    "fast": {"coherence": 0.90, "stability": 0.90, "signal": 1.10, "energy": 1.10},
    "deep": {"coherence": 1.10, "stability": 1.20, "signal": 0.90, "energy": 0.90},
    "research": {"coherence": 1.20, "stability": 1.05, "signal": 0.95, "energy": 0.95},
    "companion": {"coherence": 1.00, "stability": 1.15, "signal": 0.85, "energy": 0.90},
    "coder": {"coherence": 1.15, "stability": 1.10, "signal": 1.00, "energy": 1.00},
    "ultra": {"coherence": 1.25, "stability": 0.95, "signal": 1.15, "energy": 1.20},
    "mini": {"coherence": 0.85, "stability": 0.90, "signal": 0.95, "energy": 0.85},
    "github": {"coherence": 1.10, "stability": 1.05, "signal": 1.00, "energy": 1.00},
    "predict": {"coherence": 0.95, "stability": 1.00, "signal": 1.20, "energy": 1.05},
    "protein": {"coherence": 1.05, "stability": 1.10, "signal": 0.90, "energy": 0.95},
    "builder": {"coherence": 1.10, "stability": 1.15, "signal": 1.00, "energy": 1.15},
    "geometric": {"coherence": 1.00, "stability": 1.00, "signal": 1.05, "energy": 1.05},
    "mythic": {"coherence": 1.00, "stability": 0.95, "signal": 1.10, "energy": 1.05},
}

PROFILE_DISCLOSURE = (
    "The per-mode weights are fixed design choices that define each lens. They "
    "are not measurements and carry no evidence about a person."
)

ROUTES = (
    ("research", ("research", "study", "source", "evidence", "paper", "cite")),
    ("coder", ("code", "build", "function", "script", "api", "bug", "test")),
    ("geometric", ("shape", "geometry", "pattern", "figure", "4d", "dimension",
                   "plasma", "vortex", "helix", "dna", "tesseract", "symmetry")),
    ("companion", ("feel", "tired", "sad", "lonely", "calm", "anxious", "rest")),
    ("deep", ("why", "explain", "philosophy", "argument", "reason")),
    ("mythic", ("magic", "folklore", "archetype", "myth", "symbol", "ritual", "chronovisor")),
)

BLOCKED = (
    ("meaning", ("meaning of life", "answer to life", "all answers", "answers to life",
                 "purpose of existence", "why are we here", "solve life", "ultimate answer"),
     "No engine can answer a question about meaning. This surface can map a symbolic "
     "state onto a shape and say which gate opened; it cannot tell you what life is for."),
    ("medical", ("cortisol", "cure", "heal", "medical", "diagnose", "dose", "dosage",
                 "treatment", "therapy", "symptom", "tension in my body"),
     "This is not a medical device and measures nothing about a body. Nothing here "
     "lowers cortisol, eases tension, or treats a condition. Talk to a clinician."),
    ("future_fact", ("will i", "will we", "will the", "when will", "guarantee",
                     "predict my", "is it going to"),
     "No forecast of specific future events. The oscillator phases can be projected "
     "forward, but a projected tick is not a prediction about your life."),
    ("past_viewing", ("chronovisor", "view the past", "see the past", "look into the past",
                      "show me what happened in", "what happened in 19", "what happened in 20",
                      "recover the past", "replay history"),
     "No device recovers a past scene from residual energy. This surface can reconstruct a "
     "symbolic state from stored numbers; it cannot observe an event that has already happened."),
    ("consciousness", ("are you conscious", "do you feel", "are you sentient",
                       "do you have feelings"),
     "The symbolic layers are control, diagnostic, and visualization constructs. They "
     "are not sentience, consciousness, or feelings, so this cannot be answered as asked."),
)


def _clamp(value, low=0.0, high=1.0):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return low
    return max(low, min(high, number))


def _axes(user=None):
    try:
        return phb_mind.load(user)["axes"]
    except Exception:
        return {"curiosity": 0.7, "focus": 0.7, "openness": 0.7, "rigor": 0.7, "creativity": 0.7}


def lens(state, mode, user=None):
    """Read one state through one mode's circuit.

    The gain is the mean of the mode's two axes, clamped to 0.5-1.5. Coherence,
    stability, resonance, veil, and energy are rebuilt from the scaled values so
    the lensed state is internally consistent.
    """
    mode = mode if mode in phb.MODES else "fast"
    pair = phb.MODE_CIRCUITS.get(mode) or ("curiosity", "openness")
    values = _axes(user)
    gain = _clamp(sum(values.get(axis, 0.7) for axis in pair) / 2.0, 0.5, 1.5)
    profile = MODE_PROFILE.get(mode) or MODE_PROFILE["fast"]

    coherence = _clamp(float(state["coherence"]) * gain * profile["coherence"])
    signal = _clamp(float(state["resonance"]["signal"]) * gain * profile["signal"], -1.0, 1.0)
    stability = engine.stability(
        coherence, signal, engine.channels(coherence, signal)
    ) * profile["stability"]
    stability = round(stability, 4)
    veil = engine.veil(coherence, stability)
    energy = engine.energy(coherence, signal)
    energy = {
        "band": energy["band"],
        "magnitude": round(energy["magnitude"] * profile["energy"], 4),
    }
    band = engine.energy(coherence, signal)["band"]
    if energy["magnitude"] >= engine.ENERGY_THRESHOLD:
        band = "HIGH"
    elif energy["magnitude"] <= engine.ENERGY_THRESHOLD / 2.0:
        band = "LOW"
    energy["band"] = band

    return {
        "tick": int(state.get("tick") or 0),
        "coherence": round(coherence, 4),
        "stability": round(stability, 4),
        "resonance": {"signal": round(signal, 4)},
        "veil": {"phase": veil["phase"]},
        "energy": {"band": energy["band"], "magnitude": energy["magnitude"]},
        "mode": mode,
        "axes": list(pair),
        "gain": round(gain, 4),
        "profile": dict(profile),
    }


def route(question):
    """The mode a question is read through. Keyword routing, not understanding."""
    lower = str(question or "").lower()
    for mode, words in ROUTES:
        if any(word in lower for word in words):
            return mode
    return "fast"


def blocked(question):
    """A refusal for a class of question this surface cannot answer."""
    lower = str(question or "").lower()
    for kind, words, reason in BLOCKED:
        if any(word in lower for word in words):
            return {"kind": kind, "reason": reason}
    return None


def grid(user=None, span=4, modes=None, families=None):
    """Every (tick, mode, family) cell in a bounded window."""
    requested = max(1, min(MAX_TICKS, int(span)))
    modes = [mode for mode in (modes or list(phb.MODES)) if mode in phb.MODES]
    families = [family for family in (families or list(geometric.FAMILIES)) if family in geometric.FAMILIES]
    per_tick = max(1, len(modes) * len(families))
    span = max(1, min(requested, MAX_ROWS // per_tick))
    model = geometric.load_model(user)
    now = engine.snapshot(user)["tick"]
    rows = []
    for tick in range(max(0, now - span + 1), now + 1):
        base = engine.snapshot(user, tick=tick)
        for mode in modes:
            view = lens(base, mode, user)
            for family in families:
                figure = geometric.spec(family, 0, view, model)
                rows.append({
                    "tick": tick,
                    "mode": mode,
                    "family": family,
                    "key": geometric.key_for(figure),
                    "symmetry": figure["symmetry"],
                    "ratio": figure["ratio"],
                    "open": geometric.gate_ok(family, view),
                    "gain": view["gain"],
                })
                if len(rows) >= MAX_ROWS:
                    break
            if len(rows) >= MAX_ROWS:
                break
        if len(rows) >= MAX_ROWS:
            break
    return {
        "ok": True,
        "now": now,
        "span": span,
        "modes": modes,
        "families": families,
        "rows": rows,
        "requested_span": requested,
        "truncated": span < requested,
    }


def matrix(user=None, span=4):
    """Open counts per mode and family: the map itself."""
    data = grid(user, span=span)
    cells = {}
    for mode in data["modes"]:
        cells[mode] = {}
        for family in data["families"]:
            rows = [row for row in data["rows"] if row["mode"] == mode and row["family"] == family]
            cells[mode][family] = {"open": sum(1 for row in rows if row["open"]), "total": len(rows)}
    flat = [
        {"mode": mode, "family": family, "open": cell["open"], "total": cell["total"]}
        for mode, families in cells.items() for family, cell in families.items()
    ]
    flat.sort(key=lambda item: (-item["open"], item["mode"], item["family"]))
    return {
        "ok": True,
        "now": data["now"],
        "span": data["span"],
        "modes": data["modes"],
        "families": data["families"],
        "cells": cells,
        "best": flat[:TOP],
        "truncated": data["truncated"],
        "disclosure": DISCLOSURE,
    }


def _target(text):
    lower = str(text or "").lower()
    target = {
        "mode": next((mode for mode in phb.MODES if mode in lower), None),
        "family": max(
            (family for family in geometric.FAMILIES if family in lower),
            key=len,
            default=None,
        ),
        "symmetry": None,
        "golden": "golden" in lower or "phi" in lower,
        "open": "open" in lower or "unlock" in lower,
    }
    if target["family"] is None:
        for alias, family in geometric.FAMILY_ALIASES.items():
            if alias in lower:
                target["family"] = family
    for token in lower.replace("-", " ").split():
        if token.isdigit():
            target["symmetry"] = max(3, min(24, int(token)))
    return target


def _score(row, target):
    score = 0.0
    if target["family"]:
        score += 1.0 if row["family"] == target["family"] else 0.0
    if target["mode"]:
        score += 1.0 if row["mode"] == target["mode"] else 0.0
    if target["symmetry"] is not None:
        score += max(0.0, 1.0 - abs(row["symmetry"] - target["symmetry"]) / 12.0)
    if target["golden"]:
        score += max(0.0, 1.0 - abs(row["ratio"] - geometric.PHI) / 0.6)
    if target["open"]:
        score += 1.0 if row["open"] else 0.0
    return round(score, 4)


def find(user=None, query="", span=4, limit=TOP):
    """Search the whole bounded grid for the cells closest to a target."""
    data = grid(user, span=span)
    target = _target(query)
    scored = [
        dict(row, score=_score(row, target))
        for row in data["rows"]
    ]
    scored.sort(key=lambda row: (-row["score"], row["tick"], row["mode"], row["family"]))
    return {
        "ok": True,
        "target": target,
        "tried": len(scored),
        "best": scored[: max(1, min(TOP, int(limit)))],
        "disclosure": DISCLOSURE,
    }


def answer(user=None, question=""):
    """Map a question onto a mode, a state, and a figure. Never onto truth."""
    question = str(question or "").strip()
    if not question:
        return {"ok": False, "kind": "empty", "error": "ask a question", "disclosure": DISCLOSURE}

    refusal = blocked(question)
    if refusal:
        return {
            "ok": True,
            "kind": "unanswerable",
            "question": question,
            "class": refusal["kind"],
            "reason": refusal["reason"],
            "truth": TRUTH,
            "limits": list(LIMITS),
            "disclosure": DISCLOSURE,
        }

    mode = route(question)
    state = engine.snapshot(user)
    view = lens(state, mode, user)
    target = _target(question)
    family = target["family"] or "polygon"
    figure = geometric.spec(family, 0, view, geometric.load_model(user))
    return {
        "ok": True,
        "kind": "symbolic_mapping",
        "question": question,
        "mode": mode,
        "family": family,
        "key": geometric.key_for(figure),
        "open": geometric.gate_ok(family, view),
        "state": {
            "tick": view["tick"],
            "coherence": view["coherence"],
            "stability": view["stability"],
            "resonance": view["resonance"]["signal"],
            "veil": view["veil"]["phase"],
            "energy": view["energy"]["band"],
            "gain": view["gain"],
        },
        "reading": (
            "%s read through %s (gain %.3f): %d-fold %s, ratio %.4f, gate %s."
            % (
                "tick %d" % view["tick"], mode, view["gain"], figure["symmetry"],
                family, figure["ratio"], "open" if geometric.gate_ok(family, view) else "closed",
            )
        ),
        "truth": TRUTH,
        "limits": list(LIMITS),
        "disclosure": DISCLOSURE,
    }


def text(data=None, user=None):
    data = data if isinstance(data, dict) else matrix(user)
    if data.get("kind"):
        return answer_text(data)
    lines = [
        "VIRTUAL MAP (symbolic; not a measurement)",
        "- window: ticks %d..%d; %d modes x %d families." % (
            max(0, data["now"] - data["span"] + 1), data["now"],
            len(data["modes"]), len(data["families"]),
        ),
        "- cells: mode x family, open ticks / total ticks.",
    ]
    header = "  %-10s" % "" + " ".join("%-8s" % family[:8] for family in data["families"])
    lines.append(header)
    for mode in data["modes"]:
        cells = data["cells"][mode]
        row = "  %-10s" % mode[:10] + " ".join(
            "%-8s" % ("%d/%d" % (cells[family]["open"], cells[family]["total"]))
            for family in data["families"]
        )
        lines.append(row)
    lines.append("- most open cells: " + ", ".join(
        "%s/%s %d/%d" % (cell["mode"], cell["family"], cell["open"], cell["total"])
        for cell in data["best"]
    ))
    if data.get("truncated"):
        lines.append(
            "- window capped to %d ticks by the %d-row cap; ask for fewer modes or families to see more."
            % (data["span"], MAX_ROWS)
        )
    lines.append("- boundary: " + DISCLOSURE)
    return "\n".join(lines)


def answer_text(data):
    if data.get("kind") == "unanswerable":
        return "\n".join([
            "NOT ANSWERABLE HERE (%s)" % data["class"],
            "- question: %s" % data["question"],
            "- why: " + data["reason"],
            "- truth value of any output: " + data["truth"],
            "- boundary: " + data["disclosure"],
        ])
    lines = [
        "SYMBOLIC MAPPING (truth value: none)",
        "- question: %s" % data["question"],
        "- mode lens: %s; family: %s; key: %s; gate: %s." % (
            data["mode"], data["family"], data["key"], "open" if data["open"] else "closed",
        ),
        "- " + data["reading"],
        "- limits:",
    ]
    lines.extend("  - " + item for item in data["limits"])
    lines.append("- boundary: " + data["disclosure"])
    return "\n".join(lines)


def find_text(data):
    lines = ["VIRTUAL SEARCH (symbolic)", "- target: %s" % (
        ", ".join("%s=%s" % (key, value) for key, value in data["target"].items() if value not in (None, False))
        or "none"
    ), "- tried: %d cells." % data["tried"]]
    for row in data["best"]:
        lines.append("  t=%-3d %-10s %-8s %d-fold ratio=%.4f %s score=%.3f" % (
            row["tick"], row["mode"], row["family"], row["symmetry"], row["ratio"],
            "open" if row["open"] else "closed", row["score"],
        ))
    lines.append("- boundary: " + DISCLOSURE)
    return "\n".join(lines)


def command(arg="", user=None):
    """Handle ``@virtualize`` / ``/virtualize`` text."""
    parts = str(arg or "").strip().split(None, 1)
    action = parts[0].lower() if parts else "map"
    rest = parts[1].strip() if len(parts) > 1 else ""

    if action in ("map", "matrix", "status"):
        span = next((int(token) for token in rest.split() if token.isdigit()), 4)
        return text(matrix(user, span=span), user)
    if action == "answer":
        if not rest:
            return "Usage: @virtualize answer QUESTION"
        return answer_text(answer(user, rest))
    if action == "find":
        if not rest:
            return "Usage: @virtualize find TARGET (mode, family, symmetry, golden, open)"
        return find_text(find(user, rest))
    if action == "grid":
        data = grid(user, span=next((int(token) for token in rest.split() if token.isdigit()), 2))
        lines = ["VIRTUAL GRID (%d rows)" % len(data["rows"])]
        for row in data["rows"][:24]:
            lines.append("  t=%-3d %-10s %-8s %s %s" % (
                row["tick"], row["mode"], row["family"], row["key"],
                "open" if row["open"] else "closed",
            ))
        lines.append("- boundary: " + DISCLOSURE)
        return "\n".join(lines)
    if action == "explain":
        return "\n".join([
            "VIRTUALIZATION ENGINE",
            "- a lens: each mode's two circuit axes and its fixed profile weights scale "
            "one symbolic state and the derived readings are rebuilt, so one tick reads "
            "twelve ways. The weights are design choices, not measurements.",
            "- a map: mode x family cells over a bounded tick window, counting open gates.",
            "- a search: find returns the cells closest to a target across every mode and state.",
            "- an answer: questions are routed to a mode and mapped to a figure. The "
            "truth value is always none.",
            "- refusals: meaning, medicine, consciousness, and specific future events are "
            "refused by name instead of mapped.",
            "- limits:",
            *["  - " + item for item in LIMITS],
            DISCLOSURE,
        ])
    return (
        "Unknown virtualize command. Use map, grid, find TARGET, answer QUESTION, or explain."
    )
