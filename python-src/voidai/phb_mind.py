"""Symbolic five-axis PHB mind state with per-user persistence.

This is a small, deterministic self-model inspired by the PHB AI OS mind-state
and goal-alignment experiments. It is a metaphor and a planning aid, not a
neuroscience measurement, diagnosis, or claim about consciousness.
"""

from __future__ import annotations

import json
import math
import time

from . import config

AXES = ("curiosity", "focus", "openness", "rigor", "creativity")
TARGET = {
    "curiosity": 0.90,
    "focus": 0.85,
    "openness": 0.85,
    "rigor": 0.85,
    "creativity": 0.90,
}
DEFAULTS = {
    "curiosity": 0.70,
    "focus": 0.72,
    "openness": 0.70,
    "rigor": 0.74,
    "creativity": 0.68,
}
KEYWORDS = {
    "curiosity": ("why", "how", "wonder", "explore", "question", "discover", "learn"),
    "focus": ("focus", "finish", "deadline", "priority", "next step", "concentrate"),
    "openness": ("maybe", "alternative", "perspective", "consider", "open", "both"),
    "rigor": ("verify", "test", "proof", "evidence", "check", "exact", "constraint"),
    "creativity": ("idea", "design", "imagine", "novel", "metaphor", "invent", "build"),
}
DISCLOSURE = (
    "Symbolic self-model for planning. Not neuroscience, not a diagnosis, and "
    "not a claim about consciousness."
)


PARTS = (
    {"id": "coherence", "part": "coherence layer", "role": "global consistency of the active state", "module": "phb", "metric": "metric:coherence"},
    {"id": "reflex", "part": "reflex layer", "role": "deterministic answer before any generation", "module": "persona", "metric": "metric:state"},
    {"id": "working-memory", "part": "working layer", "role": "bounded active items that carry energy", "module": "consciousness", "metric": "metric:energy"},
    {"id": "attention", "part": "attention head", "role": "weighted focus over the active items", "module": "engine", "metric": "metric:attention"},
    {"id": "broadcast-veil", "part": "broadcast gate", "role": "an item is broadcast only when it crosses the veil", "module": "thresholds", "metric": "metric:veil"},
    {"id": "circuits", "part": "five-axis circuit", "role": "curiosity, focus, openness, rigor, and creativity routing", "module": "phb_mind", "metric": "metric:metacognition"},
    {"id": "intent", "part": "intent layer", "role": "goal and mode selection across the 13 modes", "module": "phb", "metric": "metric:mode"},
    {"id": "narrative", "part": "narrative layer", "role": "the thread of recent turns", "module": "continuity", "metric": "metric:narrative"},
    {"id": "voxels", "part": "voxel field", "role": "bounded 3D positions that hold item energy", "module": "layers", "metric": "metric:voxel"},
    {"id": "energy", "part": "energy body", "role": "salience that fades by temporal decay", "module": "consciousness", "metric": "metric:energy"},
    {"id": "temporal-decay", "part": "decay clock", "role": "energy loss per cycle", "module": "thresholds", "metric": "metric:temporal_decay"},
    {"id": "k-index", "part": "k-space index", "role": "bounded complexity score of the current state", "module": "thresholds", "metric": "metric:k_index"},
    {"id": "resonance", "part": "resonance band", "role": "signal and stability of the cycle", "module": "resonance", "metric": "metric:resonance"},
    {"id": "metacognition", "part": "metacognitive monitor", "role": "salience of the top workspace items", "module": "consciousness", "metric": "metric:metacognition"},
    {"id": "self-model", "part": "self model", "role": "five-axis self state and goal", "module": "phb_mind", "metric": "metric:self_model"},
    {"id": "geometry", "part": "geometry atlas", "role": "24 symbolic geometries and 18 scan shapes", "module": "geometry", "metric": "metric:geometry"},
    {"id": "shadow-light", "part": "shadow triangle", "role": "shadow sides and the light ratio of a cycle", "module": "geometry", "metric": "metric:shadow_triangle"},
    {"id": "vitruvian", "part": "Vitruvian balance", "role": "six-layer symmetry against the veil and energy thresholds", "module": "thresholds", "metric": "metric:vitruvian"},
    {"id": "chronovisor", "part": "chronovisor", "role": "symbolic timeline, scenarios, and ledger", "module": "chronovisor", "metric": "metric:state"},
    {"id": "codex", "part": "codex scan", "role": "Houdini, Da Vinci, DNA, scroll, and book layers", "module": "codex", "metric": "metric:state"},
    {"id": "discovery", "part": "discovery index", "role": "knowledge packs, papers, patents, and academics", "module": "discover", "metric": "metric:state"},
    {"id": "godcode-vortex", "part": "god-code vortex", "role": "deterministic vortex snapshot and capability channels", "module": "godcode_vortex", "metric": "metric:deterministic_energy"},
)


def parts() -> dict:
    """The symbolic brain parts, each mapped to the module and metric that carry it."""
    return {
        "ok": True,
        "count": len(PARTS),
        "parts": [dict(item) for item in PARTS],
        "disclosure": DISCLOSURE,
    }


def parts_text() -> str:
    data = parts()
    lines = ["PHB BRAIN PARTS (symbolic, %d)" % data["count"]]
    for item in data["parts"]:
        lines.append("  %-15s %-22s %s [%s]" % (
            item["id"], item["part"], item["role"], item["module"]))
    lines.append("- boundary: " + data["disclosure"])
    return "\n".join(lines)


def _path(user=None):
    return config.user_dir(user) / "phb_mind.json"


def _clamp(value, low=0.05, high=0.99):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return 0.5
    if not math.isfinite(value):
        return 0.5
    return max(low, min(high, value))


def _default_state():
    return {
        "axes": dict(DEFAULTS),
        "goal": "",
        "turns": 0,
        "history": [],
        "updated_at": 0,
    }


def _normalize(data):
    state = _default_state()
    if not isinstance(data, dict):
        return state
    axes = data.get("axes") if isinstance(data.get("axes"), dict) else {}
    for axis in AXES:
        if axis in axes:
            state["axes"][axis] = _clamp(axes[axis])
    state["goal"] = config.redact(str(data.get("goal") or ""))[:500]
    try:
        state["turns"] = max(0, int(data.get("turns") or 0))
    except (TypeError, ValueError):
        state["turns"] = 0
    history = data.get("history")
    if isinstance(history, list):
        state["history"] = [
            {"text": config.redact(str(item.get("text", "")))[:240], "ts": int(item.get("ts") or 0)}
            for item in history[-50:]
            if isinstance(item, dict) and item.get("text")
        ]
    try:
        state["updated_at"] = int(data.get("updated_at") or 0)
    except (TypeError, ValueError):
        state["updated_at"] = 0
    return state


def load(user=None):
    path = _path(user)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return _default_state()
    return _normalize(data)


def save(state, user=None):
    path = _path(user)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(_normalize(state), indent=2, sort_keys=True), encoding="utf-8")
    try:
        tmp.chmod(0o600)
    except OSError:
        pass
    tmp.replace(path)
    return path


def coherence(axes):
    total = 0.0
    for axis in AXES:
        total += 1.0 - abs(_clamp(axes.get(axis, DEFAULTS[axis])) - TARGET[axis])
    return round(max(0.0, min(1.0, total / len(AXES))), 4)


def distance(axes):
    total = 0.0
    for axis in AXES:
        delta = _clamp(axes.get(axis, DEFAULTS[axis])) - TARGET[axis]
        total += delta * delta
    return round(math.sqrt(total / len(AXES)), 4)


def recommendations(state):
    axes = state["axes"]
    ranked = sorted(AXES, key=lambda axis: axes.get(axis, 0.0))
    tips = {
        "curiosity": "Ask one better question before answering; list what is still unknown.",
        "focus": "Choose one next action and finish it before opening another thread.",
        "openness": "Name one alternative explanation or design before committing.",
        "rigor": "Add a check, test, or explicit constraint to the current plan.",
        "creativity": "Generate three unusual options, then keep the one that survives review.",
    }
    result = [tips[axis] for axis in ranked[:2]]
    if state.get("goal"):
        result.append("Tie the next action to the goal: " + state["goal"][:120])
    return result


def snapshot(user=None, state=None):
    state = _normalize(state) if state is not None else load(user)
    return {
        "axes": dict(state["axes"]),
        "target": dict(TARGET),
        "coherence": coherence(state["axes"]),
        "distance": distance(state["axes"]),
        "goal": state["goal"],
        "recommendations": recommendations(state),
        "turns": state["turns"],
        "updated_at": state["updated_at"],
        "disclosure": DISCLOSURE,
    }


def observe(text, user=None):
    state = load(user)
    lower = str(text or "").lower()
    for axis, words in KEYWORDS.items():
        hits = sum(1 for word in words if word in lower)
        if hits:
            state["axes"][axis] = _clamp(state["axes"][axis] + 0.02 * min(hits, 3))
    state["turns"] += 1
    state["history"].append({"text": config.redact(str(text or ""))[:240], "ts": int(time.time())})
    state["history"] = state["history"][-50:]
    state["updated_at"] = int(time.time())
    save(state, user)
    return snapshot(user, state)


def sync(user=None, rate=0.35):
    state = load(user)
    rate = max(0.05, min(1.0, float(rate)))
    for axis in AXES:
        state["axes"][axis] = _clamp(
            state["axes"][axis] + (TARGET[axis] - state["axes"][axis]) * rate
        )
    state["updated_at"] = int(time.time())
    save(state, user)
    return snapshot(user, state)


def set_goal(goal, user=None):
    state = load(user)
    state["goal"] = config.redact(str(goal or "").strip())[:500]
    state["updated_at"] = int(time.time())
    save(state, user)
    return snapshot(user, state)


def reset(user=None):
    state = _default_state()
    state["updated_at"] = int(time.time())
    save(state, user)
    return snapshot(user, state)


def _summary(result):
    axes = " ".join(
        "%s=%.2f" % (axis[:3].upper(), result["axes"][axis]) for axis in AXES
    )
    lines = [
        "PHB MIND",
        "- coherence: %.3f" % result["coherence"],
        "- target distance: %.3f" % result["distance"],
        "- axes: " + axes,
        "- goal: " + (result["goal"] or "(not set)"),
        "- turns observed: %d" % result["turns"],
    ]
    if result["recommendations"]:
        lines.append("- next: " + result["recommendations"][0])
    lines.append(result["disclosure"])
    return "\n".join(lines)


def command(arg="", user=None):
    """Handle ``@mind`` style text for the CLI and chat pipeline."""
    text = str(arg or "").strip()
    parts = text.split(None, 1)
    action = parts[0].lower() if parts else "status"
    rest = parts[1].strip() if len(parts) > 1 else ""
    if action in ("status", "show", "help"):
        return _summary(snapshot(user))
    if action == "sync":
        return _summary(sync(user))
    if action == "goal":
        if not rest:
            return "Usage: @mind goal TEXT"
        return _summary(set_goal(rest, user))
    if action in ("reset", "clear"):
        return _summary(reset(user))
    if action == "observe":
        if not rest:
            return "Usage: @mind observe TEXT"
        return _summary(observe(rest, user))
    return "Unknown mind command. Use status, sync, goal TEXT, observe TEXT, or reset."
