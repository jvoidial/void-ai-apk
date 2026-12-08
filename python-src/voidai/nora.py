"""Nora-style human-touch layer for the PHB persona.

This module adds a warm, continuity-aware conversational style without claiming
feelings, sentience, romance, therapy, or diagnosis. It stores only details the
user explicitly shares, in the same private per-user directory as the other PHB
state files.
"""

from __future__ import annotations

import json
import re
import time

from . import config

PERSONA = "nora-human-touch-v1"
DISCLOSURE = (
    "Human-touch layer is a conversational style guide and a small local memory "
    "of what the user chose to share. It is not a claim of feelings, sentience, "
    "therapy, or diagnosis."
)

MAX_ITEMS = 8
MAX_TEXT = 160

SUPPORT_TONES = ("overwhelmed", "anxious", "sad", "frustrated", "tired")

TONE_WORDS = {
    "overwhelmed": (
        "overwhelmed", "too much", "can't keep up", "cannot keep up", "drowning",
        "stressed", "stress", "burnt out", "burned out", "spread thin",
    ),
    "anxious": (
        "anxious", "worried", "nervous", "panic", "afraid", "scared", "uneasy",
    ),
    "sad": (
        "sad", "down", "lonely", "hurt", "crying", "upset", "grief", "empty",
    ),
    "frustrated": (
        "frustrated", "annoyed", "angry", "stuck", "broken", "failing", "hate this",
        "fed up", "nothing works",
    ),
    "tired": (
        "tired", "exhausted", "drained", "sleepy", "no energy", "worn out",
    ),
    "excited": (
        "excited", "awesome", "amazing", "finally", "great news", "love this",
        "can't wait", "cannot wait",
    ),
    "curious": (
        "curious", "wondering", "how does", "what if", "explore", "learn",
    ),
    "confident": (
        "confident", "ready", "i know", "let's go", "lets go", "sure about",
    ),
}

TONE_ORDER = (
    "overwhelmed", "anxious", "sad", "frustrated", "tired",
    "excited", "curious", "confident", "neutral",
)

STYLE = {
    "overwhelmed": "Use short sentences. Acknowledge the load once, then offer one small next step.",
    "anxious": "Be steady and concrete. Separate what is known from what is not, then give one grounding action.",
    "sad": "Be gentle and low-density. Do not rush to fix it. Ask whether they want company, clarity, or a plan.",
    "frustrated": "Skip preamble. Name the blocker plainly, then give the shortest useful path forward.",
    "tired": "Lower the density. Prefer one sentence or a compact list, and protect their attention.",
    "excited": "Match the energy, then channel it into one concrete next action.",
    "curious": "Offer one interesting angle, a clear explanation, and a question worth following.",
    "confident": "Skip the basics. Go deeper, stay precise, and avoid unnecessary reassurance.",
    "neutral": "Be warm and specific. One short acknowledgment at most, then help with the task.",
}

_NAME_RE = re.compile(
    r"\b(?:my name is|call me)\s+([A-Za-z][A-Za-z'’-]*(?:\s+[A-Za-z][A-Za-z'’-]*){0,2})",
    re.I,
)
_PREF_RE = re.compile(
    r"\b(?:i prefer|i like|i love|i hate|i don't like|i do not like|i can't stand|i cannot stand)\b"
    r"[^.!?\n]{0,120}",
    re.I,
)
_WIN_RE = re.compile(
    r"\b(?:i finished|i shipped|i passed|i completed|i launched|i fixed|i solved|"
    r"i published|i got|i made)\b[^.!?\n]{0,120}",
    re.I,
)
_LOOP_RE = re.compile(
    r"\b(?:i need to|i have to|i still need to|remind me to|next i'll|next i will)\b"
    r"[^.!?\n]{0,120}",
    re.I,
)


def _path(user=None):
    return config.user_dir(user) / "nora.json"


def _clean(value, limit=MAX_TEXT):
    return config.redact(str(value or "")).strip()[:limit]


def _default_state():
    return {
        "name": "",
        "preferences": [],
        "open_loops": [],
        "wins": [],
        "tone": "neutral",
        "tone_history": [],
        "checkins": 0,
        "updated_at": 0,
    }


def _as_int(value, default=0):
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return default


def _normalize(data):
    state = _default_state()
    if not isinstance(data, dict):
        return state
    state["name"] = _clean(data.get("name"), 60)
    for key in ("preferences", "open_loops", "wins"):
        values = data.get(key)
        if isinstance(values, list):
            state[key] = [_clean(item) for item in values[-MAX_ITEMS:] if _clean(item)]
    tone = str(data.get("tone") or "neutral").lower()
    state["tone"] = tone if tone in TONE_WORDS or tone == "neutral" else "neutral"
    history = data.get("tone_history")
    if isinstance(history, list):
        state["tone_history"] = [
            {"tone": str(item.get("tone") or "neutral"), "ts": _as_int(item.get("ts"))}
            for item in history[-30:]
            if isinstance(item, dict)
        ]
    state["checkins"] = max(0, _as_int(data.get("checkins")))
    state["updated_at"] = _as_int(data.get("updated_at"))
    return state


def load(user=None):
    try:
        return _normalize(json.loads(_path(user).read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return _default_state()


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


def detect_tone(text):
    """Return the strongest tone signal in a message."""
    lower = str(text or "").lower()
    scores = {}
    for tone, words in TONE_WORDS.items():
        hits = sum(1 for word in words if word in lower)
        if hits:
            scores[tone] = hits
    if not scores:
        return {"tone": "neutral", "intensity": "low", "support": False}
    tone = max(scores, key=lambda name: (scores[name], -TONE_ORDER.index(name)))
    score = scores[tone]
    intensity = "high" if score >= 3 or "!!!" in lower else ("medium" if score >= 1 else "low")
    return {"tone": tone, "intensity": intensity, "support": tone in SUPPORT_TONES}


def _append_unique(values, value):
    value = _clean(value)
    if not value:
        return values
    existing = {item.casefold() for item in values}
    if value.casefold() not in existing:
        values.append(value)
    return values[-MAX_ITEMS:]



def observe(text, reply="", user=None):
    """Update local human-touch state from a user turn."""
    state = load(user)
    tone = detect_tone(text)
    state["tone"] = tone["tone"]
    state["tone_history"].append({"tone": tone["tone"], "ts": int(time.time())})
    state["tone_history"] = state["tone_history"][-30:]

    name_match = _NAME_RE.search(str(text or ""))
    if name_match:
        state["name"] = _clean(name_match.group(1), 60).strip(" .,:;!?-")

    for pattern, key in ((_PREF_RE, "preferences"), (_WIN_RE, "wins"), (_LOOP_RE, "open_loops")):
        for match in pattern.finditer(str(text or "")):
            state[key] = _append_unique(state[key], match.group(0))

    if reply:
        state["updated_at"] = int(time.time())
    save(state, user)
    return snapshot(user, state)


def snapshot(user=None, state=None):
    state = _normalize(state) if state is not None else load(user)
    return {
        "persona": PERSONA,
        "name": state["name"],
        "preferences": list(state["preferences"]),
        "open_loops": list(state["open_loops"]),
        "wins": list(state["wins"]),
        "tone": state["tone"],
        "tone_history": list(state["tone_history"]),
        "checkins": state["checkins"],
        "updated_at": state["updated_at"],
        "disclosure": DISCLOSURE,
    }


def has_context(user=None, text=""):
    """Return True when personal or tone context is worth injecting."""
    state = load(user)
    tone = detect_tone(text) if str(text or "").strip() else {
        "tone": state["tone"], "intensity": "low", "support": state["tone"] in SUPPORT_TONES,
    }
    if tone["support"] or state["tone"] in SUPPORT_TONES:
        return True
    return bool(state["name"] or state["preferences"] or state["wins"] or state["open_loops"])


def context(user=None, text=""):
    """Build a compact private context block for the current turn."""
    state = load(user)
    tone = detect_tone(text) if str(text or "").strip() else {
        "tone": state["tone"], "intensity": "low", "support": state["tone"] in SUPPORT_TONES,
    }
    lines = [
        "NORA HUMAN TOUCH (local, private):",
        "- Current tone: %s (%s)." % (tone["tone"], tone["intensity"]),
        "- Style: " + STYLE.get(tone["tone"], STYLE["neutral"]),
    ]
    if state["name"]:
        lines.append("- User name: %s. Use it occasionally, not every turn." % state["name"])
    if state["preferences"]:
        lines.append("- Known preferences: " + "; ".join(state["preferences"][-3:]))
    if state["wins"]:
        lines.append("- Recent win: " + state["wins"][-1])
    if state["open_loops"]:
        lines.append("- Open loop: " + state["open_loops"][-1])
    lines.append(
        "- Boundaries: one short acknowledgment at most; no pet names, flirting, "
        "guilt, dependency, or claims of feelings. You are not a therapist or "
        "emergency service; do not diagnose."
    )
    if tone["support"]:
        lines.append(
            "- If the user is in crisis or may hurt themselves, encourage contacting "
            "local emergency services or a trusted person. Stay calm and do not counsel alone."
        )
    return "\n".join(lines)


def system_block(mode="companion"):
    """Static persona rules for the model prompt."""
    lines = [
        "NORA HUMAN TOUCH:",
        "- Warm, specific, and grounded. Acknowledge the person before the task when they show emotion.",
        "- Read tone from wording and pacing, then mirror their energy. Do not diagnose.",
        "- Use at most one short empathy sentence, then help with the actual request.",
        "- Remember only what the user explicitly shares. Never invent personal details.",
        "- Ask one gentle question when the goal is unclear; otherwise act.",
        "- Celebrate concrete progress without flattery. Offer a smaller step when someone is overwhelmed.",
        "- Never claim feelings, sentience, romance, or exclusivity.",
        "- Never use guilt, pressure, pet names, flirting, or emotional dependency.",
        "- You are a companion-style assistant, not a therapist or emergency service.",
        "- If self-harm or crisis appears, respond with care and encourage local emergency services or a trusted person.",
    ]
    if mode == "companion":
        lines += [
            "- Companion mode: prioritize presence over performance. Reflect the user's words briefly, "
            "then offer one useful next step or one good question.",
            "- Do not fill silence with generic reassurance. Be concrete and human-scale.",
        ]
    return "\n".join(lines)


def checkin(user=None):
    state = load(user)
    hour = int(time.strftime("%H"))
    part = "morning" if hour < 12 else ("afternoon" if hour < 18 else "evening")
    name = (", " + state["name"]) if state["name"] else ""
    tone = state["tone"]
    if tone in ("overwhelmed", "anxious", "sad", "frustrated", "tired"):
        question = "Want to talk it through, or should we pick one small next step?"
    elif tone == "excited":
        question = "What is the one part you want to move forward first?"
    else:
        question = "What is one thing you want to move forward today?"
    state["checkins"] += 1
    state["updated_at"] = int(time.time())
    save(state, user)
    return "Good %s%s. %s" % (part, name, question)


def _summary(state):
    lines = [
        "ALICE CONTINUITY (NORA HUMAN TOUCH)",
        "- persona: " + PERSONA,
        "- name: " + (state["name"] or "(not shared)"),
        "- tone: " + state["tone"],
        "- preferences: " + ("; ".join(state["preferences"]) or "(none shared)"),
        "- wins: " + ("; ".join(state["wins"][-3:]) or "(none shared)"),
        "- open loops: " + ("; ".join(state["open_loops"][-3:]) or "(none shared)"),
        "- check-ins: %d" % state["checkins"],
        DISCLOSURE,
    ]
    return "\n".join(lines)


def command(arg="", user=None):
    """Handle ``@nora`` / ``/nora`` text for the CLI, desktop, and chat."""
    text = str(arg or "").strip()
    parts = text.split(None, 1)
    action = parts[0].lower() if parts else "status"
    rest = parts[1].strip() if len(parts) > 1 else ""
    if action in ("status", "show", "help"):
        if action == "help":
            return (
                "Nora human touch: status, checkin, name TEXT, remember TEXT, "
                "win TEXT, loop TEXT, clear."
            )
        return _summary(load(user))
    if action == "checkin":
        return checkin(user)
    if action == "name":
        if not rest:
            return "Usage: /nora name TEXT"
        state = load(user)
        state["name"] = _clean(rest, 60)
        state["updated_at"] = int(time.time())
        save(state, user)
        return _summary(state)
    if action in ("remember", "prefer"):
        if not rest:
            return "Usage: /nora remember TEXT"
        state = load(user)
        state["preferences"] = _append_unique(state["preferences"], rest)
        state["updated_at"] = int(time.time())
        save(state, user)
        return _summary(state)
    if action == "win":
        if not rest:
            return "Usage: /nora win TEXT"
        state = load(user)
        state["wins"] = _append_unique(state["wins"], rest)
        state["updated_at"] = int(time.time())
        save(state, user)
        return _summary(state)
    if action == "loop":
        if not rest:
            return "Usage: /nora loop TEXT"
        state = load(user)
        state["open_loops"] = _append_unique(state["open_loops"], rest)
        state["updated_at"] = int(time.time())
        save(state, user)
        return _summary(state)
    if action in ("clear", "reset", "forget"):
        state = _default_state()
        state["updated_at"] = int(time.time())
        save(state, user)
        return _summary(state)
    return "Unknown nora command. Use status, checkin, name TEXT, remember TEXT, win TEXT, loop TEXT, or clear."
