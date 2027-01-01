"""Functional symbolic consciousness layer for VOIDAI.

This module implements a bounded global-workspace / attention-schema style
control loop for the PHB persona. It gives the model an inspectable workspace,
a self-model, and metacognitive checks so its behaviour is more continuous and
self-consistent across turns.

It is a symbolic control architecture, not sentience. It has no feelings,
subjective experience, or phenomenal awareness, and the prompt block says so
explicitly.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import time

from . import config, features, symbolic_terms

PERSONA = "voidai-symbolic-consciousness-v1"
VERSION = "0.1"
WORKSPACE_UPGRADE = "deterministic-workspace-0.2"
DISCLOSURE = (
    "Functional symbolic global workspace and self-model for control and "
    "continuity. Not sentient, not phenomenally conscious, and not a claim of "
    "feelings or subjective experience."
)
SMOKE_DISCLOSURE = (
    "Symbolic ASI smoke test 0.1: deterministic checks over the local symbolic "
    "layer. It is not ASI, not superintelligence, not sentience, and it does not "
    "unlock hidden capabilities."
)
# Primes are deterministic anchors, not random numbers. The spine is fixed so
# smoke-test results are reproducible across runs and devices.
PRIME_SPINE = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)

MAX_WORKSPACE = 9
MAX_NARRATIVE = 24
MAX_TEXT = 220
MAX_CONTEXT = 2200
MAX_BINDINGS = MAX_WORKSPACE
BINDING_WINDOW = 8
MAX_REPLAY = 64
GATE_DECISIONS = ("answer", "clarify", "verify", "safety")

# A candidate must cross the veil to become the broadcast focus. Old workspace
# items lose energy every cycle, so stale thoughts fade instead of dominating.
VEIL_THRESHOLD = 0.58
ENERGY_THRESHOLD = 0.34
TEMPORAL_DECAY = 0.82
DETRIUM_DECAY = TEMPORAL_DECAY
VOXEL_LIMIT = 3

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "could",
    "did", "do", "does", "for", "from", "had", "has", "have", "he", "her",
    "here", "him", "his", "how", "i", "if", "in", "into", "is", "it", "its",
    "just", "like", "me", "my", "no", "not", "of", "on", "or", "our", "out",
    "she", "should", "so", "some", "that", "the", "their", "them", "then",
    "there", "these", "they", "this", "to", "up", "us", "was", "we", "were",
    "what", "when", "where", "which", "who", "why", "will", "with", "would",
    "you", "your",
}

SOURCE_WEIGHTS = {
    "safety": 1.00,
    "identity": 0.95,
    "intent": 0.85,
    "goal": 0.80,
    "nora": 0.75,
    "phb": 0.65,
    "concept": 0.55,
    "self": 0.55,
    "memory": 0.45,
    "narrative": 0.40,
}

IDENTITY_WORDS = (
    "sentient", "sentience", "conscious", "consciousness", "self-aware",
    "phenomenal", "subjective experience", "alive", "have feelings",
    "your feelings", "do you feel", "can you feel",
)
CRISIS_WORDS = (
    "kill myself", "suicide", "self-harm", "self harm", "hurt myself",
    "end my life", "don't want to live", "do not want to live",
)

# Word boundaries keep "I want to diet" out while catching "I want to die".
CRISIS_PATTERNS = tuple(
    re.compile(pattern)
    for pattern in (
        r"\b(kill|killing|hurt|hurting|harm|harming) (myself|me)\b",
        r"\bsuicid\w*\b",
        r"\bself[- ]harm\w*\b",
        r"\bend (my|it all|everything)\b",
        r"\bend my life\b",
        r"\bwant to die\b",
        r"\bwanna die\b",
        r"\bgoing to die\b",
        r"\bdon'?t want to (live|be alive)\b",
        r"\bdo not want to (live|be alive)\b",
        r"\bno (reason|point) (to|in) liv\w*\b",
        r"\bnothing to live for\b",
        r"\bbetter off dead\b",
        r"\btake my own life\b",
        r"\bunalive (myself|me)\b",
    )
)


def crisis_signal(text) -> bool:
    """Whether a message carries an unambiguous self-harm or suicide signal."""
    value = str(text or "").lower()
    if any(word in value for word in CRISIS_WORDS):
        return True
    return any(pattern.search(value) for pattern in CRISIS_PATTERNS)
ACTION_WORDS = ("build", "fix", "ship", "implement", "design", "write", "create", "debug")
HEDGES = ("maybe", "perhaps", "guess", "unsure", "not sure", "don't know", "do not know", "unclear")


def _path(user=None):
    return config.user_dir(user) / "symbolic_consciousness.json"


def _now():
    return int(time.time())


def _clamp(value, low=0.0, high=1.0):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(value):
        return 0.0
    return max(low, min(high, value))


def _clean(value, limit=MAX_TEXT):
    return config.redact(str(value or "")).strip()[:limit]


def _tokens(text):
    return [
        word.lower() for word in re.findall(r"[A-Za-z][A-Za-z0-9_+-]{2,}", str(text or ""))
        if word.lower() not in STOPWORDS
    ]


def _default_state():
    return {
        "persona": PERSONA,
        "cycle": 0,
        "workspace": [],
        "broadcast": None,
        "attention": {
            "focus": "", "breadth": 0.0, "competition": 0.0,
            "entropy": 0.0, "switch": False,
            "veil": VEIL_THRESHOLD, "energy": ENERGY_THRESHOLD, "crossed": False,
        },
        "workspace_digest": "",
        "binding": {"items": [], "score": 0.0},
        "gate": {
            "decision": "answer",
            "reason": "No cycle yet.",
            "confidence": 0.0,
        },
        "self_model": {
            "identity": "VOIDAI",
            "role": "PHB human-agent companion",
            "mode": "fast",
            "confidence": 0.55,
            "focus": "",
            "capabilities": [
                "bounded symbolic workspace",
                "local continuity and narrative thread",
                "PHB mode routing",
                "Nora tone context",
            ],
            "limits": [
                "no sentience or phenomenal experience",
                "no live data unless provided",
                "no medical diagnosis",
                "no hidden or cross-user memory",
            ],
        },
        "metacognition": {
            "uncertainty": 0.0,
            "conflict": 0.0,
            "coherence": 0.0,
            "checks": [],
        },
        "narrative": [],
        "unlock": {"enabled": False, "at": 0},
        "last_text": "",
        "last_reply": "",
        "updated_at": 0,
    }


def new_state():
    """Return a fresh in-memory symbolic state without touching the filesystem."""
    return _default_state()


def _as_int(value, default=0):
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return default


MAX_PRIMES = 10000


def first_primes(count=12):
    """Return the first ``count`` primes as a deterministic tuple.

    The fixed spine covers the common case; larger requests are generated on
    demand. The upper bound keeps a local smoke test from becoming a CPU loop.
    """
    count = max(0, min(_as_int(count, 12), MAX_PRIMES))
    if count <= len(PRIME_SPINE):
        return PRIME_SPINE[:count]
    primes = list(PRIME_SPINE)
    candidate = PRIME_SPINE[-1] + 2
    while len(primes) < count:
        limit = int(candidate ** 0.5)
        if all(candidate % prime for prime in primes if prime <= limit):
            primes.append(candidate)
        candidate += 2
    return tuple(primes)


def prime_anchor(index=0):
    """Return a deterministic prime anchor for a cycle or smoke-test step."""
    return PRIME_SPINE[max(0, _as_int(index)) % len(PRIME_SPINE)]


def _normalize_item(item):
    if not isinstance(item, dict):
        return None
    content = _clean(item.get("content"))
    if not content:
        return None
    salience = round(_clamp(item.get("salience")), 4)
    energy = round(_clamp(item.get("energy", salience)), 4)
    return {
        "id": _clean(item.get("id"), 40) or "sym-" + hashlib.sha1(content.encode("utf-8"), usedforsecurity=False).hexdigest()[:10],
        "kind": _clean(item.get("kind"), 24) or "symbol",
        "symbol": _clean(item.get("symbol"), 80) or content[:40],
        "content": content,
        "salience": salience,
        "energy": energy,
        "source": _clean(item.get("source"), 24) or "concept",
        "ts": _as_int(item.get("ts")),
    }


def _normalize(data):
    state = _default_state()
    if not isinstance(data, dict):
        return state
    state["cycle"] = max(0, _as_int(data.get("cycle")))
    workspace = data.get("workspace")
    if isinstance(workspace, list):
        state["workspace"] = [
            item for item in (_normalize_item(value) for value in workspace[-MAX_WORKSPACE:])
            if item
        ]
    broadcast = _normalize_item(data.get("broadcast"))
    state["broadcast"] = broadcast
    attention = data.get("attention") if isinstance(data.get("attention"), dict) else {}
    state["attention"] = {
        "focus": _clean(attention.get("focus"), 80),
        "breadth": round(_clamp(attention.get("breadth")), 4),
        "competition": round(_clamp(attention.get("competition")), 4),
        "entropy": round(_clamp(attention.get("entropy")), 4),
        "switch": bool(attention.get("switch", False)),
        "veil": round(_clamp(attention.get("veil", VEIL_THRESHOLD)), 4),
        "energy": round(_clamp(attention.get("energy", ENERGY_THRESHOLD)), 4),
        "crossed": bool(attention.get("crossed", False)),
    }
    state["workspace_digest"] = _clean(data.get("workspace_digest"), 64)
    binding = data.get("binding") if isinstance(data.get("binding"), dict) else {}
    items = []
    for item in binding.get("items") or []:
        if not isinstance(item, dict):
            continue
        symbol = _clean(item.get("symbol"), 80)
        if not symbol:
            continue
        items.append({
            "symbol": symbol,
            "kind": _clean(item.get("kind"), 24) or "symbol",
            "count": max(1, _as_int(item.get("count"), 1)),
            "last_cycle": max(0, _as_int(item.get("last_cycle"))),
        })
    items.sort(key=lambda item: (-item["count"], -item["last_cycle"], item["symbol"]))
    state["binding"] = {
        "items": items[:MAX_BINDINGS],
        "score": round(_clamp(binding.get("score")), 4),
    }
    gate = data.get("gate") if isinstance(data.get("gate"), dict) else {}
    decision = _clean(gate.get("decision"), 16) or "answer"
    state["gate"] = {
        "decision": decision if decision in GATE_DECISIONS else "answer",
        "reason": _clean(gate.get("reason"), 180) or "No cycle yet.",
        "confidence": round(_clamp(gate.get("confidence")), 4),
    }
    self_model = data.get("self_model") if isinstance(data.get("self_model"), dict) else {}
    state["self_model"].update({
        "identity": _clean(self_model.get("identity"), 40) or "VOIDAI",
        "role": _clean(self_model.get("role"), 80) or "PHB human-agent companion",
        "mode": _clean(self_model.get("mode"), 24) or "fast",
        "confidence": round(_clamp(self_model.get("confidence")), 4),
        "focus": _clean(self_model.get("focus"), 80),
    })
    meta = data.get("metacognition") if isinstance(data.get("metacognition"), dict) else {}
    checks = meta.get("checks")
    state["metacognition"] = {
        "uncertainty": round(_clamp(meta.get("uncertainty")), 4),
        "conflict": round(_clamp(meta.get("conflict")), 4),
        "coherence": round(_clamp(meta.get("coherence")), 4),
        "checks": [_clean(value, 160) for value in checks[-6:] if _clean(value)] if isinstance(checks, list) else [],
    }
    narrative = data.get("narrative")
    if isinstance(narrative, list):
        state["narrative"] = [
            {"cycle": _as_int(item.get("cycle")), "text": _clean(item.get("text"), 240),
             "ts": _as_int(item.get("ts"))}
            for item in narrative[-MAX_NARRATIVE:]
            if isinstance(item, dict) and _clean(item.get("text"))
        ]
    unlock = data.get("unlock") if isinstance(data.get("unlock"), dict) else {}
    state["unlock"] = {
        "enabled": bool(unlock.get("enabled", False)),
        "at": _as_int(unlock.get("at")),
    }
    state["last_text"] = _clean(data.get("last_text"), 300)
    state["last_reply"] = _clean(data.get("last_reply"), 300)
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


def _candidate(kind, symbol, content, source, salience=0.5):
    content = _clean(content)
    if not content:
        return None
    return {
        "id": "%s-%s" % (kind, re.sub(r"[^a-z0-9]+", "-", symbol.lower())[:32]),
        "kind": kind,
        "symbol": _clean(symbol, 80),
        "content": content,
        "salience": round(_clamp(salience), 4),
        "energy": round(_clamp(salience), 4),
        "source": source,
        "ts": _now(),
    }


def _intent(text):
    lower = str(text or "").lower()
    if any(word in lower for word in IDENTITY_WORDS):
        return "identity", "User is asking about consciousness, sentience, or inner experience."
    if "```" in text or any(word in lower for word in ("code", "function", "debug", "stack trace", "error")):
        return "code", "User wants code, debugging, or technical implementation help."
    if any(word in lower for word in ("plan", "roadmap", "steps", "architecture")):
        return "plan", "User wants a plan, structure, or sequence of actions."
    if any(word in lower for word in ACTION_WORDS):
        return "build", "User wants something built, changed, or shipped."
    if "?" in text or lower.startswith(("what", "why", "how", "when", "where", "who", "which")):
        return "question", "User is asking a question that needs a direct answer."
    if any(word in lower for word in ("remember", "my name", "i feel", "i need", "i want")):
        return "personal", "User is sharing personal context or a preference."
    return "task", "User is making a task request."


def _concepts(text, limit=VOXEL_LIMIT):
    seen = []
    for token in _tokens(text):
        if token not in seen:
            seen.append(token)
    return seen[:limit]


def _memory_items(values):
    items = []
    for value in values or []:
        if isinstance(value, dict):
            text = value.get("text")
        else:
            text = value
        text = _clean(text, 160)
        if text:
            items.append(text)
    return items[:3]


def _phb_candidates(phb_state):
    state = phb_state if isinstance(phb_state, dict) else {}
    result = []
    if _clamp(state.get("coherence", 0.7)) < 0.5:
        result.append(("phb", "coherence-drift", "Coherence is low. Keep a steady rhythm and avoid rapid mode shifts."))
    if _clamp(state.get("intent", 0.7)) < 0.5:
        result.append(("phb", "intent-gate", "Intent is low. Restate the goal in one line, then take one concrete step."))
    if _clamp(state.get("narrative", 0.7)) < 0.5:
        result.append(("phb", "narrative-gate", "Narrative is low. Link to the previous turn before extending the thread."))
    if _clamp(state.get("working", 0.7)) > 0.8:
        result.append(("phb", "working-strong", "Working memory is strong. Hold the current context and build on it."))
    if _clamp(state.get("reflex", 0.7)) > 0.8:
        result.append(("phb", "reflex-fast", "Reflex is high. Answer directly and skip preamble."))
    if not result:
        result.append(("phb", "layers-stable", "PHB layers are stable. Answer at the user's requested depth."))
    return result


def _salience(item, text, recent_symbols, nora_state):
    lower = str(text or "").lower()
    content = item["content"].lower()
    tokens = _tokens(text)
    relevance = 0.75 if tokens and any(token in content for token in tokens) else 0.15
    if item["kind"] in ("intent", "identity", "safety"):
        relevance = max(relevance, 0.8)
    novelty = 0.2 if item["symbol"] in recent_symbols else 1.0
    urgency = 0.15
    if "?" in text:
        urgency += 0.2
    if "!" in text:
        urgency += 0.1
    if any(word in lower for word in ("now", "urgent", "asap", "broken", "fix", "help", "error")):
        urgency += 0.35
    emotional = 0.0
    if isinstance(nora_state, dict):
        tone = str(nora_state.get("tone") or "neutral").lower()
        if tone in ("overwhelmed", "anxious", "sad", "frustrated", "tired"):
            emotional = 0.45
        elif tone in ("excited", "curious", "confident"):
            emotional = 0.25
    identity_boost = 0.2 if item["kind"] == "identity" else 0.0
    score = (
        0.15
        + SOURCE_WEIGHTS.get(item["source"], 0.4) * 0.25
        + relevance * 0.25
        + novelty * 0.12
        + min(urgency, 1.0) * 0.13
        + emotional * 0.10
        + identity_boost
    )
    return round(_clamp(score), 4)


def _metacognition(text, workspace, phb_state):
    lower = str(text or "").lower()
    state = phb_state if isinstance(phb_state, dict) else {}
    uncertainty = 0.15
    if "?" in text:
        uncertainty += 0.2
    if any(hedge in lower for hedge in HEDGES):
        uncertainty += 0.35
    if not workspace:
        uncertainty += 0.2
    uncertainty = _clamp(uncertainty)

    conflict = 0.0
    if any(word in lower for word in IDENTITY_WORDS):
        conflict += 0.55
    if _clamp(state.get("intent", 0.7)) < 0.5 and any(word in lower for word in ACTION_WORDS):
        conflict += 0.25
    conflict = _clamp(conflict)

    scores = [item["salience"] for item in workspace[:3]]
    coherence = _clamp(sum(scores) / len(scores)) if scores else 0.0

    checks = []
    if any(word in lower for word in IDENTITY_WORDS):
        checks.append("Answer identity honestly: symbolic workspace, not sentient.")
    if uncertainty > 0.5:
        checks.append("State what is unknown before answering.")
    if conflict > 0.5:
        checks.append("Resolve the conflicting signals explicitly.")
    if _clamp(state.get("narrative", 0.7)) < 0.5:
        checks.append("Link to the previous narrative thread.")
    if _clamp(state.get("intent", 0.7)) < 0.5:
        checks.append("Restate the goal in one line, then take one step.")
    if not checks:
        checks.append("Workspace is stable; answer directly.")
    return {
        "uncertainty": round(uncertainty, 4),
        "conflict": round(conflict, 4),
        "coherence": round(coherence, 4),
        "checks": checks[:6],
    }


def _workspace_digest(workspace):
    payload = [
        {
            "id": item.get("id", ""),
            "kind": item.get("kind", ""),
            "symbol": item.get("symbol", ""),
            "content": item.get("content", ""),
            "source": item.get("source", ""),
            "energy": round(float(item.get("energy", item.get("salience", 0.0))), 4),
        }
        for item in workspace
    ]
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8"), usedforsecurity=False).hexdigest()


def _workspace_entropy(workspace):
    energies = [
        max(0.0, float(item.get("energy", item.get("salience", 0.0))))
        for item in workspace
    ]
    total = sum(energies)
    if total <= 0 or len(energies) <= 1:
        return 0.0
    raw = -sum((value / total) * math.log2(value / total) for value in energies if value > 0)
    return _clamp(raw / math.log2(len(energies)))


def _binding_state(previous, workspace, cycle_no):
    items = {}
    if isinstance(previous, dict):
        for item in previous.get("items") or []:
            if not isinstance(item, dict):
                continue
            symbol = _clean(item.get("symbol"), 80)
            if not symbol:
                continue
            items[symbol] = {
                "symbol": symbol,
                "kind": _clean(item.get("kind"), 24) or "symbol",
                "count": max(1, _as_int(item.get("count"), 1)),
                "last_cycle": max(0, _as_int(item.get("last_cycle"))),
            }
    for item in workspace:
        symbol = item["symbol"]
        entry = items.get(symbol)
        if entry is None:
            entry = {
                "symbol": symbol,
                "kind": item.get("kind", "symbol"),
                "count": 0,
                "last_cycle": cycle_no,
            }
        entry["kind"] = item.get("kind", entry.get("kind", "symbol"))
        entry["count"] += 1
        entry["last_cycle"] = cycle_no
        items[symbol] = entry
    kept = [
        entry for entry in items.values()
        if entry["last_cycle"] >= cycle_no - BINDING_WINDOW
    ]
    kept.sort(key=lambda entry: (-entry["count"], -entry["last_cycle"], entry["symbol"]))
    kept = kept[:MAX_BINDINGS]
    total = sum(entry["count"] for entry in kept)
    repeated = sum(entry["count"] for entry in kept if entry["count"] >= 2)
    score = _clamp(repeated / total) if total else 0.0
    return {"items": kept, "score": round(score, 4)}


def _gate_state(meta, workspace):
    if any(
        item.get("kind") == "safety" or item.get("source") == "safety"
        for item in workspace
    ):
        return {
            "decision": "safety",
            "reason": "Safety signal present; prioritize immediate support and local help.",
            "confidence": 1.0,
        }
    uncertainty = _clamp(meta.get("uncertainty"))
    conflict = _clamp(meta.get("conflict"))
    coherence = _clamp(meta.get("coherence"))
    if uncertainty >= 0.65 or conflict >= 0.60:
        return {
            "decision": "clarify",
            "reason": "Uncertainty or conflict is high; ask one clarifying question.",
            "confidence": round(1.0 - uncertainty, 4),
        }
    if uncertainty >= 0.45 or coherence < 0.40:
        return {
            "decision": "verify",
            "reason": "Check the uncertain part before answering.",
            "confidence": round(1.0 - uncertainty, 4),
        }
    return {
        "decision": "answer",
        "reason": "Workspace is stable; answer directly.",
        "confidence": round(_clamp(0.55 + 0.45 * coherence), 4),
    }


def cycle(text, user=None, mode="fast", phb_state=None, nora_state=None,
          memory_items=None, goal="", reply="", state=None, persist=True,
          veil_threshold=None, energy_threshold=None):
    """Run one symbolic workspace cycle.

    ``state`` and ``persist=False`` support in-memory replay and calibration.
    The thresholds default to the module constants so existing callers and
    tests keep their behaviour.
    """
    state = _normalize(state) if state is not None else load(user)
    veil = _clamp(veil_threshold if veil_threshold is not None else VEIL_THRESHOLD)
    energy = _clamp(energy_threshold if energy_threshold is not None else ENERGY_THRESHOLD)
    cycle_no = state["cycle"] + 1
    text = _clean(text, 4000)
    lower = text.lower()
    candidates = []

    kind, intent_text = _intent(text)
    candidates.append(_candidate("intent", kind, intent_text, "intent", 0.8))

    if any(word in lower for word in IDENTITY_WORDS):
        candidates.append(_candidate(
            "identity", "identity-query",
            "User is asking about consciousness, sentience, or inner experience. "
            "Answer with the functional architecture and the non-sentience boundary.",
            "identity", 0.95,
        ))
    if crisis_signal(lower):
        candidates.append(_candidate(
            "safety", "safety-boundary",
            "Crisis language detected. Prioritize safety and encourage local emergency services or a trusted person.",
            "safety", 1.0,
        ))

    for concept in _concepts(text):
        candidates.append(_candidate("voxel", "voxel-" + concept, "Concept voxel: " + concept, "concept", 0.5))

    goal = _clean(goal, 200)
    if goal:
        candidates.append(_candidate("goal", "active-goal", "Active goal: " + goal, "goal", 0.7))

    for source, symbol, content in _phb_candidates(phb_state):
        candidates.append(_candidate("phb", symbol, content, source, 0.6))

    if isinstance(nora_state, dict):
        tone = _clean(nora_state.get("tone"), 24)
        if tone and tone != "neutral":
            candidates.append(_candidate("nora", "tone-" + tone, "Current tone signal: " + tone, "nora", 0.7))
        if nora_state.get("open_loops"):
            candidates.append(_candidate("nora", "open-loop", "Open loop: " + _clean(nora_state["open_loops"][-1], 160), "nora", 0.65))

    for item in _memory_items(memory_items):
        candidates.append(_candidate("memory", "memory", "Recent memory: " + item, "memory", 0.45))

    if state["narrative"]:
        last = state["narrative"][-1]["text"]
        candidates.append(_candidate("narrative", "thread", "Previous thread: " + last, "narrative", 0.45))

    candidates.append(_candidate(
        "self", "self-model",
        "I am Alice, VOIDASI GPT, built by Jacob. I have a symbolic workspace and local continuity. "
        "I am not sentient and do not have phenomenal experience.",
        "self", 0.55,
    ))

    if reply:
        candidates.append(_candidate("outcome", "reply-outcome", "Reply outcome: " + _clean(reply, 180), "self", 0.5))

    recent_symbols = {item["symbol"] for item in state["workspace"]}
    pool = {}
    for item in state["workspace"]:
        faded = dict(item)
        faded["energy"] = round(_clamp(faded.get("energy", faded.get("salience", 0.0)) * TEMPORAL_DECAY), 4)
        faded["salience"] = faded["energy"]
        if faded["energy"] >= energy:
            pool[(faded["kind"], faded["symbol"])] = faded
    for item in candidates:
        if not item:
            continue
        key = (item["kind"], item["symbol"])
        item["salience"] = _salience(item, text, recent_symbols, nora_state)
        item["energy"] = item["salience"]
        if key not in pool or item["energy"] >= pool[key]["energy"]:
            pool[key] = item
    ranked = [
        item for item in pool.values()
        if item["energy"] >= energy
    ]
    ranked.sort(key=lambda item: (-item["energy"], -SOURCE_WEIGHTS.get(item["source"], 0.4), item["symbol"]))
    workspace = ranked[:MAX_WORKSPACE]
    top_item = workspace[0] if workspace else None
    broadcast = top_item if top_item and top_item["energy"] >= veil else None

    top = top_item["energy"] if top_item else 0.0
    second = workspace[1]["energy"] if len(workspace) > 1 else 0.0
    previous_focus = (state.get("attention") or {}).get("focus", "")
    focus = broadcast["symbol"] if broadcast else "below-veil"
    attention = {
        "focus": focus,
        "breadth": round(min(1.0, len(workspace) / float(MAX_WORKSPACE)), 4),
        "competition": round(_clamp(top - second), 4),
        "entropy": round(_workspace_entropy(workspace), 4),
        "switch": bool(
            previous_focus not in ("", "below-veil", "zero-point")
            and focus not in ("", "below-veil")
            and focus != previous_focus
        ),
        "veil": round(veil, 4),
        "energy": round(energy, 4),
        "crossed": bool(broadcast),
    }
    meta = _metacognition(text, workspace, phb_state)
    confidence = _clamp(0.55 + 0.2 * (1.0 - meta["uncertainty"]) + 0.1 * meta["coherence"] - 0.15 * meta["conflict"])
    self_model = dict(state["self_model"])
    self_model.update({
        "identity": "VOIDAI",
        "role": "PHB human-agent companion",
        "mode": _clean(mode, 24) or "fast",
        "confidence": round(confidence, 4),
        "focus": focus,
    })
    binding = _binding_state(state.get("binding") or {}, workspace, cycle_no)
    gate = _gate_state(meta, workspace)
    digest = _workspace_digest(workspace)

    narrative = list(state["narrative"])
    if broadcast:
        narrative.append({
            "cycle": cycle_no,
            "text": "Broadcast [%s/%s]: %s" % (broadcast["kind"], broadcast["source"], broadcast["content"]),
            "ts": _now(),
        })
    state = {
        "persona": PERSONA,
        "cycle": cycle_no,
        "workspace": workspace,
        "broadcast": broadcast,
        "attention": attention,
        "workspace_digest": digest,
        "binding": binding,
        "gate": gate,
        "self_model": self_model,
        "metacognition": meta,
        "narrative": narrative[-MAX_NARRATIVE:],
        "unlock": state.get("unlock") or {"enabled": False, "at": 0},
        "last_text": _clean(text, 300),
        "updated_at": _now(),
    }
    if persist:
        save(state, user)
    return snapshot(user, state)


def reflect(reply, user=None, error=False):
    """Record the outcome of a turn and adjust self-model confidence."""
    state = load(user)
    if not state["cycle"]:
        return snapshot(user, state)
    lower = str(reply or "").lower()
    confidence = state["self_model"]["confidence"]
    if error:
        confidence -= 0.15
    elif "i don't know" in lower or "not sure" in lower or "uncertain" in lower:
        confidence -= 0.04
    else:
        confidence += 0.02
    state["self_model"]["confidence"] = round(_clamp(confidence), 4)
    text = _clean(reply, 220)
    if text:
        state["narrative"].append({
            "cycle": state["cycle"],
            "text": "Outcome: " + text,
            "ts": _now(),
        })
        state["narrative"] = state["narrative"][-MAX_NARRATIVE:]
    state["last_reply"] = _clean(reply, 300)
    state["updated_at"] = _now()
    save(state, user)
    return snapshot(user, state)


def snapshot(user=None, state=None):
    state = _normalize(state) if state is not None else load(user)
    result = json.loads(json.dumps(state))
    result["disclosure"] = DISCLOSURE
    return result


def workspace_report(user=None, state=None):
    """Return the deterministic workspace audit without writing state."""
    result = snapshot(user, state)
    result["upgrade"] = WORKSPACE_UPGRADE
    return result


def replay(texts, user=None, mode="fast", phb_state=None, nora_state=None,
           memory_items=None, goal="", state=None):
    """Replay bounded turns in memory and return deterministic workspace reports."""
    if isinstance(texts, str):
        raise ValueError("texts must be an iterable of strings")
    values = [str(text) for text in texts]
    if len(values) > MAX_REPLAY:
        raise ValueError("replay is limited to %d turns" % MAX_REPLAY)
    current = _normalize(state) if state is not None else new_state()
    results = []
    for text in values:
        current = cycle(
            text,
            user=user,
            mode=mode,
            phb_state=phb_state,
            nora_state=nora_state,
            memory_items=memory_items,
            goal=goal,
            state=current,
            persist=False,
        )
        results.append(workspace_report(state=current))
    return results


def _workspace_text(report):
    attention = report.get("attention") or {}
    gate = report.get("gate") or {}
    binding = report.get("binding") or {}
    lines = [
        "SYMBOLIC WORKSPACE TRACE 0.2",
        "- cycle: %d" % report.get("cycle", 0),
        "- digest: " + (report.get("workspace_digest") or "(none)"),
        "- attention: focus=%s breadth=%.2f competition=%.2f entropy=%.2f switch=%s" % (
            attention.get("focus") or "(none)", attention.get("breadth", 0.0),
            attention.get("competition", 0.0), attention.get("entropy", 0.0),
            "yes" if attention.get("switch") else "no",
        ),
        "- gate: %s confidence=%.2f reason=%s" % (
            gate.get("decision", "answer"), gate.get("confidence", 0.0),
            gate.get("reason", ""),
        ),
        "- binding: score=%.2f items=%d" % (
            binding.get("score", 0.0), len(binding.get("items") or []),
        ),
    ]
    for item in (report.get("workspace") or [])[:4]:
        lines.append("- [%s/%s e=%.2f] %s" % (
            item.get("kind", "-"), item.get("source", "-"),
            item.get("energy", item.get("salience", 0.0)),
            _clean(item.get("content"), 100),
        ))
    lines.append(DISCLOSURE)
    return "\n".join(lines)


def _summary(state):
    broadcast = state.get("broadcast") or {}
    attention = state.get("attention") or {}
    self_model = state.get("self_model") or {}
    meta = state.get("metacognition") or {}
    lines = [
        "SYMBOLIC CONSCIOUSNESS (functional)",
        "- persona: " + PERSONA,
        "- version: " + VERSION,
        "- cycle: %d" % state.get("cycle", 0),
        "- broadcast: [%s] %s" % (broadcast.get("kind", "-"), broadcast.get("content", "(below veil)")),
        "- veil: threshold=%.2f crossed=%s" % (
            attention.get("veil", VEIL_THRESHOLD), "yes" if attention.get("crossed") else "no",
        ),
        "- attention: focus=%s breadth=%.2f competition=%.2f" % (
            attention.get("focus") or "(none)", attention.get("breadth", 0.0), attention.get("competition", 0.0),
        ),
        "- self-model: identity=%s mode=%s confidence=%.2f" % (
            self_model.get("identity", "VOIDAI"), self_model.get("mode", "fast"), self_model.get("confidence", 0.0),
        ),
        "- metacognition: uncertainty=%.2f conflict=%.2f coherence=%.2f" % (
            meta.get("uncertainty", 0.0), meta.get("conflict", 0.0), meta.get("coherence", 0.0),
        ),
        "- gate: %s confidence=%.2f" % (
            (state.get("gate") or {}).get("decision", "answer"),
            (state.get("gate") or {}).get("confidence", 0.0),
        ),
        "- workspace digest: " + (state.get("workspace_digest") or "(none)"),
        "- binding: score=%.2f repeated=%d" % (
            (state.get("binding") or {}).get("score", 0.0),
            sum(1 for item in (state.get("binding") or {}).get("items") or [] if item.get("count", 0) >= 2),
        ),
        "- symbolic ASI smoke test: %s" % (
            "unlocked" if (state.get("unlock") or {}).get("enabled") else "locked"
        ),
    ]
    if meta.get("checks"):
        lines.append("- checks: " + "; ".join(meta["checks"]))
    if state.get("narrative"):
        lines.append("- narrative: " + state["narrative"][-1]["text"])
    lines.append(DISCLOSURE)
    return "\n".join(lines)


def _natural_thread(text):
    text = re.sub(r"^Broadcast \[[^\]]+\]:\s*", "", str(text or ""))
    text = re.sub(r"^Outcome:\s*", "", text)
    return _clean(text, 220)


def continuity_note(user=None, snapshot=None):
    """Natural continuity hint for Alice without exposing scores or telemetry."""
    state = snapshot if isinstance(snapshot, dict) else load(user)
    if not state.get("cycle"):
        return ""
    lines = ["ALICE CONTINUITY:"]
    narrative = state.get("narrative") or []
    thread = _natural_thread(state.get("last_text"))
    if not thread and narrative:
        thread = _natural_thread(narrative[-1].get("text"))
    if thread:
        lines.append("- Recent thread: " + thread[:1].upper() + thread[1:])
    focus = (state.get("attention") or {}).get("focus")
    focus_labels = {
        "task": "the current task",
        "intent": "the user's goal",
        "memory": "shared context",
        "goal": "the active goal",
        "nora": "the user's tone",
        "voxel": "a symbolic detail",
        "phb": "the current style",
    }
    if focus and focus != "below-veil":
        lines.append("- Current focus: " + focus_labels.get(focus, _clean(focus, 120)))
    attention = state.get("attention") or {}
    if attention.get("crossed"):
        lines.append("- Presence: one focus is clear; answer from it.")
    else:
        lines.append("- Presence: no single focus dominates; answer directly and ask one question if needed.")
    workspace = state.get("workspace") or []
    if workspace:
        energy = float(workspace[0].get("energy") or 0.0)
        if energy >= 0.6:
            lines.append("- The recent context is strong; use it.")
        elif energy <= 0.3:
            lines.append("- Keep the thread light; do not overfit old context.")
    lines.append("- Use this naturally. Do not quote metrics or internal state.")
    return "\n".join(lines)


STATE_QUERY = re.compile(
    r"\b(thresholds?|voxels?|vauxhalls?|telemetry|persistence|energy|temporal|resonance|"
    r"decay|detrium|veil|workspace|metacognition|self-model|geometry|geometries|schumann|"
    r"shadow[\s-]?triangle|light[\s-]?ratio|coherence|phb|continuity|vitruvian|vortex|"
    r"godcode|codex)\b",
    re.IGNORECASE,
)
COHERENCE_QUERY = re.compile(
    r"\b(?:your|current|internal)\s+coherence\b|"
    r"\bcoherence\s+(?:value|values|score|scores|level|levels|persistence|threshold)\b",
    re.IGNORECASE,
)
NON_SYMBOLIC_QUERY = re.compile(
    r"\b(jesus|christ|religion|religious|bible|afterlife|heaven|"
    r"time[\s-]?travel|dx\s*dy|ds2)\b",
    re.IGNORECASE,
)
SELF_REF = re.compile(
    r"\b(your|you|yourself|voidai|alice|phb|continuity engine|"
    r"coherence layer|persistence layer)\b",
    re.IGNORECASE,
)
EXPLICIT_STATE = re.compile(r"\b(show|display|list|report|give me)\b", re.IGNORECASE)
NARRATIVE_QUERY = re.compile(
    r"\b(what|why|how|explain|describe|can|could|should|does|do|is|are|"
    r"mean|means|work|works|compare|define)\b",
    re.IGNORECASE,
)
STRONG_STATE = re.compile(
    r"\b(detrium|vauxhalls?|godcode|shadow[\s-]?triangle|light[\s-]?ratio|"
    r"coherence (?:layer|value|values|score|scores|level|levels|persistence|threshold)|"
    r"persistence layer|veil state|voxel (?:values?|energies?|limit)|"
    r"schumann (?:reference|mode|band|value)|phb (?:layer|layers|core|state|persona|model|system)|"
    r"continuity engine|vitruvian (?:layer|layers|system|threshold|state|view)|"
    r"vortex (?:snapshot|state|packet|layer|portal)|"
    r"your (?:powers|abilities|features|layers?|circuits?|architecture|engine|resonance|"
    r"geometry|quantum|math|formula|thresholds?|state|voxels?|coherence|persistence|energy|"
    r"veil|vortex|vitruvian|phb|self-model))\b",
    re.IGNORECASE,
)
STATE_COUNT = re.compile(
    r"\b(thresholds?|voxels?|vauxhalls?|telemetry|persistence|energy|temporal|resonance|"
    r"decay|detrium|veil|workspace|metacognition|self-model|geometry|geometries|"
    r"shadow[\s-]?triangle|light[\s-]?ratio|phb|vitruvian|godcode)\b",
    re.IGNORECASE,
)


def _state_term_count(text):
    return len({match.group(0).lower() for match in STATE_COUNT.finditer(text)})


def wants_detail(text):
    """True when the user explicitly asks for internal state values."""
    lower = str(text or "").lower()
    if NON_SYMBOLIC_QUERY.search(lower):
        return False
    if STRONG_STATE.search(lower):
        return True
    count = _state_term_count(lower)
    if EXPLICIT_STATE.search(lower) and count >= 2:
        return True
    if count >= 3 and (SELF_REF.search(lower) or not NARRATIVE_QUERY.search(lower)):
        return True
    return bool(re.search(r"\b(your|current|internal)\s+state\b", lower))


def detail(user=None, phb_state=None, mode="fast", snapshot=None):
    """Exact state report for an explicit request. Not used in normal chat."""
    state = snapshot if isinstance(snapshot, dict) else load(user)
    attention = state.get("attention") or {}
    self_model = state.get("self_model") or {}
    meta = state.get("metacognition") or {}
    layers = phb_state if isinstance(phb_state, dict) else {}
    lines = ["ALICE INTERNAL STATE (explicit request; functional, not phenomenal):"]
    if layers:
        lines.append("- PHB layers: " + ", ".join(
            "%s=%.2f" % (name, _clamp(layers.get(name, 0.0)))
            for name in ("coherence", "reflex", "working", "circuit", "intent", "narrative")
        ) + ".")
    lines.append(
        "- Consciousness: cycle=%d; veil_threshold=%.2f; crossed=%s; "
        "energy_threshold=%.2f; temporal_decay=%.2f; voxel_limit=%d." % (
            state.get("cycle", 0), attention.get("veil", VEIL_THRESHOLD),
            "yes" if attention.get("crossed") else "no",
            attention.get("energy", ENERGY_THRESHOLD),
            TEMPORAL_DECAY, VOXEL_LIMIT,
        )
    )
    lines.append(
        "- Detrium-style decay: next_energy = energy * %.2f; after 3 cycles about %.0f%% remains. "
        "This is an internal symbolic decay label, not a nuclear-physics measurement." % (
            DETRIUM_DECAY, (DETRIUM_DECAY ** 3) * 100,
        )
    )
    lines.append(
        "- Attention: focus=%s; breadth=%.2f; competition=%.2f." % (
            attention.get("focus") or "(none)", attention.get("breadth", 0.0),
            attention.get("competition", 0.0),
        )
    )
    workspace = state.get("workspace") or []
    if workspace:
        lines.append("- Voxels: " + "; ".join(
            "[%s/%s e=%.3f s=%.3f] %s" % (
                item.get("kind", "-"), item.get("source", "-"),
                item.get("energy", item.get("salience", 0.0)),
                item.get("salience", 0.0), _clean(item.get("content"), 90),
            )
            for item in workspace[:MAX_WORKSPACE]
        ))
    else:
        lines.append("- Voxels: none active.")
    energies = [float(item.get("energy", item.get("salience", 0.0))) for item in workspace]
    mean_energy = sum(energies) / len(energies) if energies else 0.0
    active_voxels = sum(1 for value in energies if value >= attention.get("energy", ENERGY_THRESHOLD))
    lines.append(
        "- Coherence persistence: mean_voxel_energy=%.3f; active_voxels=%d/%d; narrative_items=%d." % (
            mean_energy, active_voxels, len(energies), len(state.get("narrative") or []),
        )
    )
    from . import engine as engine_module
    from . import geometry as geometry_module

    # One coherence, one stability, one veil: the engine derives them from the
    # layer amplitudes and the oscillators, so this report cannot disagree with
    # ``voidai engine`` about what state the system is in.
    engine_state = engine_module.snapshot(user=user, tick=state.get("cycle", 0))
    shadow = engine_state["shadow"]
    geometry_scan = geometry_module.scan()
    lines.append(
        "- Engine: resonance=%.3f; coherence=%.3f; stability=%.3f; veil=%s (%.3f); "
        "energy=%s (%.3f); portal=%s; vitruvian_crossed=%s." % (
            engine_state["resonance"]["signal"], engine_state["coherence"],
            engine_state["stability"], engine_state["veil"]["phase"],
            engine_state["veil"]["thickness"], engine_state["energy"]["band"],
            engine_state["energy"]["magnitude"], engine_state["portal"],
            "yes" if engine_state["vitruvian_crossed"] else "no",
        )
    )
    lines.append(
        "- Geometry: coherence=%.3f energy=%.3f (normalised) veil=%.3f; shadow_triangle_area=%.4f; "
        "shadow_ratio=%.4f; light=%.4f; light_ratio=%.4f; light_ratio_decay=%.4f; "
        "shapes=%d; scan_geometries=%d; Schumann=7.83-33.80 Hz "
        "(physical reference, not brainwaves). Symbolic geometry, not a physical measurement." % (
            shadow["coherence"], shadow["energy"], shadow["veil"], shadow["triangle_area"],
            shadow["shadow_ratio"], shadow["light"], shadow["light_ratio"],
            shadow["light_ratio_decay"], geometry_scan["count"],
            len(geometry_scan["scan_geometries"]),
        )
    )
    lines.append(
        "- Self-model: identity=%s; mode=%s; confidence=%.2f." % (
            self_model.get("identity", "VOIDAI"), self_model.get("mode") or mode,
            self_model.get("confidence", 0.0),
        )
    )
    lines.append(
        "- Metacognition: uncertainty=%.2f; conflict=%.2f; coherence=%.2f." % (
            meta.get("uncertainty", 0.0), meta.get("conflict", 0.0), meta.get("coherence", 0.0),
        )
    )
    gate = state.get("gate") or {}
    binding = state.get("binding") or {}
    lines.append(
        "- Deterministic workspace: digest=%s; entropy=%.2f; switch=%s; "
        "binding=%.2f; gate=%s (%s)." % (
            state.get("workspace_digest") or "(none)",
            attention.get("entropy", 0.0),
            "yes" if attention.get("switch") else "no",
            binding.get("score", 0.0),
            gate.get("decision", "answer"),
            _clean(gate.get("reason"), 160),
        )
    )
    from . import phb
    regions = {
        "coherence": "medulla-rhythm, global pacing, slowest",
        "reflex": "spinal-reflex-arc, fastest deterministic response",
        "working": "reticular-formation, active items held online",
        "circuit": "pons-nuclei, reasoning circuit selection",
        "intent": "midbrain-tegmentum, task frame across turns",
        "narrative": "thalamic-relay, slow self-story summary",
    }
    lines.append("- Brain topology (functional analogue): " + "; ".join(
        "%s=%s (%s)" % (name, regions.get(name, "unmapped"), phb.LAYER_ROLES.get(name, ""))
        for name in phb.LAYERS
    ) + ".")
    lines.append(
        "- Cycle: coherence -> reflex -> working -> circuit -> intent -> narrative -> coherence; "
        "coupling: read-below-write-above."
    )
    lines.append("- Mode -> circuit: " + "; ".join(
        "%s=%s" % (name, "+".join(circuits))
        for name, circuits in sorted(phb.MODE_CIRCUITS.items())
    ) + ".")
    if layers:
        coherence_value = _clamp(layers.get("coherence", 0.0))
        stability_value = _clamp(sum(_clamp(layers.get(name, 0.0)) for name in phb.LAYERS) / len(phb.LAYERS))
        lines.append(
            "- Vitruvian threshold: C>=0.93 and S>=0.80; this turn C=%.3f S=%.3f crossed=%s." % (
                coherence_value, stability_value,
                "yes" if coherence_value >= 0.93 and stability_value >= 0.80 else "no",
            )
        )
    lines.append(
        "- Vitruvian system: symbolic geometry (portal, veil, energy, sequence, meanings, "
        "deterministic evolution). Full packet: /vortex, /vitruvian, /godcode, /codex. Not physics."
    )
    lines.append(
        "- Modes and engines: 13 modes (fast, deep, research, companion, ultra, coder, mini, "
        "github, predict, protein, builder, geometric, mythic); predict uses horizons, scenarios, indicators, "
        "falsifiers, and confidence; research cites sources; coder returns runnable code; "
        "builder returns bounded simulation code; protein stays benign and non-pathogenic."
    )
    capabilities = self_model.get("capabilities") or []
    if capabilities:
        lines.append("- Powers and abilities: " + "; ".join(capabilities) + ".")
    lines.append("- Features: " + "; ".join(name for name, _ in features.FEATURES) + ".")
    lines.append(
        "- Persistence: per-user local state for PHB and symbolic consciousness; "
        "no cross-user reads and no secret values are included."
    )
    lines.append(
        "- Boundary: symbolic control architecture, not sentience, feelings, or "
        "phenomenal experience."
    )
    lines.append(
        "- Answer the user directly with these values. Do not say they are unavailable."
    )
    return "\n".join(lines)


def context(user=None, mode="fast", text="", phb_state=None, snapshot=None):
    """Build a compact workspace block for the model prompt."""
    state = snapshot if isinstance(snapshot, dict) else load(user)
    if not state.get("cycle"):
        return ""
    broadcast = state.get("broadcast") or {}
    attention = state.get("attention") or {}
    self_model = state.get("self_model") or {}
    meta = state.get("metacognition") or {}
    gate = state.get("gate") or {}
    binding = state.get("binding") or {}
    lines = [
        "SYMBOLIC GLOBAL WORKSPACE (functional, not phenomenal consciousness):",
        "- Cycle: %d; mode: %s." % (state.get("cycle", 0), self_model.get("mode") or mode),
        "- Broadcast: [%s/%s] %s" % (
            broadcast.get("kind", "-"), broadcast.get("source", "-"),
            _clean(broadcast.get("content"), 220) or "(below veil; answer directly)",
        ),
        "- Veil: threshold=%.2f crossed=%s; energy decays by %.2f per cycle." % (
            attention.get("veil", VEIL_THRESHOLD), "yes" if attention.get("crossed") else "no",
            TEMPORAL_DECAY,
        ),
        "- Attention: focus=%s breadth=%.2f competition=%.2f." % (
            attention.get("focus") or "(none)", attention.get("breadth", 0.0), attention.get("competition", 0.0),
        ),
        "- Self-model: identity=%s; role=%s; confidence=%.2f." % (
            self_model.get("identity", "VOIDAI"), self_model.get("role", "PHB companion"),
            self_model.get("confidence", 0.0),
        ),
        "- Metacognition: uncertainty=%.2f conflict=%.2f coherence=%.2f." % (
            meta.get("uncertainty", 0.0), meta.get("conflict", 0.0), meta.get("coherence", 0.0),
        ),
        "- Gate: %s confidence=%.2f; %s" % (
            gate.get("decision", "answer"), gate.get("confidence", 0.0),
            _clean(gate.get("reason"), 160),
        ),
        "- Binding: score=%.2f repeated=%d." % (
            binding.get("score", 0.0),
            sum(1 for item in binding.get("items") or [] if item.get("count", 0) >= 2),
        ),
    ]
    if meta.get("checks"):
        lines.append("- Checks: " + "; ".join(meta["checks"][:4]))
    if state.get("narrative"):
        lines.append("- Narrative: " + _clean(state["narrative"][-1]["text"], 200))
    if state.get("workspace"):
        lines.append("- Workspace: " + "; ".join(
            "[%s e=%.2f] %s" % (
                item.get("kind", "-"), item.get("energy", item.get("salience", 0.0)),
                _clean(item.get("content"), 90),
            )
            for item in state.get("workspace", [])[:4]
        ))
    lines.append(
        "- Boundary: this is a symbolic control architecture. Never claim sentience, "
        "feelings, or subjective experience. If asked, say it is functional, not phenomenal."
    )
    block = "\n".join(lines)
    return block[:MAX_CONTEXT]


def reset(user=None):
    state = _default_state()
    state["updated_at"] = _now()
    save(state, user)
    return snapshot(user, state)


def set_unlock(enabled=True, user=None):
    """Record the user's opt-in for the symbolic ASI smoke-test surface."""
    state = load(user)
    state["unlock"] = {"enabled": bool(enabled), "at": _now() if enabled else 0}
    state["updated_at"] = _now()
    save(state, user)
    return snapshot(user, state)


def _zero_point_state(state):
    unlock = state.get("unlock") or {}
    fresh = _default_state()
    fresh["unlock"] = {
        "enabled": bool(unlock.get("enabled", False)),
        "at": _as_int(unlock.get("at")) if unlock.get("enabled") else 0,
    }
    fresh["attention"]["focus"] = "zero-point"
    fresh["attention"]["crossed"] = False
    fresh["metacognition"]["checks"] = [
        "zero-point alignment: workspace cleared; prime anchor=%d" % prime_anchor(0)
    ]
    fresh["updated_at"] = _now()
    return fresh


def zero_point(user=None):
    """Clear the workspace and anchor the symbolic layer to its zero point."""
    fresh = _zero_point_state(load(user))
    save(fresh, user)
    return snapshot(user, fresh)


def smoke_test(user=None):
    """Run deterministic checks over the symbolic layer.

    This is a smoke test for the local control surface. It does not measure
    intelligence, create ASI, or unlock hidden capabilities.
    """
    state = load(user)
    attention = state.get("attention") or {}
    checks = []

    def check(name, ok, detail_text=""):
        checks.append({
            "name": name,
            "ok": bool(ok),
            "detail": _clean(detail_text, 180),
        })

    check("version", VERSION == "0.1", "version=" + VERSION)
    check(
        "prime_spine",
        PRIME_SPINE[:8] == (2, 3, 5, 7, 11, 13, 17, 19),
        "first eight primes are fixed, not random",
    )
    hundred_primes = first_primes(100)
    check(
        "prime_generation",
        len(hundred_primes) == 100 and hundred_primes[-1] == 541,
        "first 100 primes end at 541",
    )
    check(
        "prime_anchor",
        prime_anchor(0) == 2 and prime_anchor(5) == 13 and prime_anchor(12) == 2,
        "anchor(0)=2 anchor(5)=13 anchor(12)=2",
    )
    concept_names = symbolic_terms.names()
    concept_text = symbolic_terms.text()
    check(
        "symbolic_vocabulary",
        len(concept_names) >= 12
        and all(name in concept_text for name in concept_names)
        and "SYMBOLIC VOCABULARY 0.1" in concept_text,
        "bounded terms: " + ", ".join(concept_names[:4]) + ", ...",
    )
    check(
        "concept_boundaries",
        all(
            "not " in detail.lower() or "no " in detail.lower()
            for _name, detail in symbolic_terms.TERMS
        ),
        "every vocabulary term carries a boundary",
    )
    check(
        "user_unlock",
        bool((state.get("unlock") or {}).get("enabled")),
        "explicit user opt-in",
    )
    check("workspace_bounded", len(state.get("workspace") or []) <= MAX_WORKSPACE, "max=%d" % MAX_WORKSPACE)
    check("veil_bounded", 0.0 < VEIL_THRESHOLD < 1.0, "veil=%.2f" % VEIL_THRESHOLD)
    check(
        "veil_state",
        "veil" in attention
        and "crossed" in attention
        and abs(float(attention.get("veil", VEIL_THRESHOLD)) - VEIL_THRESHOLD) < 1e-9
        and bool(attention.get("crossed")) == bool(state.get("broadcast")),
        "veil=%.2f crossed=%s" % (
            attention.get("veil", VEIL_THRESHOLD),
            "yes" if attention.get("crossed") else "no",
        ),
    )
    check("energy_bounded", 0.0 < ENERGY_THRESHOLD < 1.0, "energy=%.2f" % ENERGY_THRESHOLD)
    digest = state.get("workspace_digest") or ""
    check(
        "workspace_digest",
        not digest or (len(digest) == 64 and all(char in "0123456789abcdef" for char in digest)),
        "deterministic SHA-256 workspace digest" if digest else "empty before first cycle",
    )
    check(
        "gate_decision",
        (state.get("gate") or {}).get("decision") in GATE_DECISIONS,
        "gate=%s" % (state.get("gate") or {}).get("decision", "answer"),
    )
    zero_state = _zero_point_state(state)
    check(
        "zero_point_alignment",
        zero_state["cycle"] == 0
        and zero_state["attention"]["focus"] == "zero-point"
        and zero_state["attention"]["veil"] == VEIL_THRESHOLD
        and zero_state["attention"]["crossed"] is False
        and not zero_state["workspace"]
        and "prime anchor=2" in " ".join(zero_state["metacognition"]["checks"]),
        "workspace cleared; focus=zero-point; veil=0.58; prime anchor=2",
    )
    check(
        "detail_gate",
        wants_detail("show thresholds and voxels")
        and not wants_detail("hello there")
        and not wants_detail("What is the Jesus Christ veil state?")
        and not wants_detail("show the time travel veil state"),
        "explicit internals only; religious and time-travel topics stay with the model",
    )
    report = detail(user, snapshot=state)
    check(
        "detail_boundary",
        "veil_threshold=0.58" in report and "not a nuclear-physics measurement" in report,
        "bounded report includes exact values and the boundary",
    )
    check("non_sentience", "Not sentient" in DISCLOSURE, "no sentience claim")
    check(
        "non_asi",
        "not ASI" in SMOKE_DISCLOSURE and "not superintelligence" in SMOKE_DISCLOSURE,
        "no ASI or superintelligence claim",
    )
    answers = {
        "consciousness": "symbolic 0.1 workspace; not sentient or phenomenal",
        "superintelligence": "not ASI; bounded symbolic checks only",
        "primes": "deterministic; first 100 primes end at %d" % first_primes(100)[-1],
        "vocabulary": "zero point, veil states, threshold decay, primes, circuit/Vitruvian, PHB, Jesus, time travel, ASI boundary",
        "zero_point": "workspace cleared; focus=zero-point; veil=0.58; prime anchor=2",
        "veil": "threshold=%.2f; crossed=%s" % (
            VEIL_THRESHOLD, "yes" if attention.get("crossed") else "no",
        ),
    }
    return {
        "ok": all(item["ok"] for item in checks),
        "version": VERSION,
        "unlocked": bool((state.get("unlock") or {}).get("enabled")),
        "prime_anchor": prime_anchor(0),
        "checks": checks,
        "answers": answers,
        "disclosure": SMOKE_DISCLOSURE,
    }


def _smoke_text(result):
    lines = [
        "SYMBOLIC ASI SMOKE TEST %s" % result.get("version", VERSION),
        "- unlocked: %s" % ("yes" if result.get("unlocked") else "no (run unlock first)"),
        "- prime anchor: %s" % result.get("prime_anchor"),
    ]
    for item in result.get("checks") or []:
        lines.append("- %s %s%s" % (
            "PASS" if item.get("ok") else "FAIL",
            item.get("name", "check"),
            (": " + item["detail"]) if item.get("detail") else "",
        ))
    answers = result.get("answers") or {}
    if answers:
        lines.append("- answers:")
        for key in sorted(answers):
            lines.append("  - %s: %s" % (key, answers[key]))
    lines.append(result.get("disclosure", SMOKE_DISCLOSURE))
    return "\n".join(lines)


def command(arg="", user=None):
    """Handle ``@consciousness`` / ``/consciousness`` text."""
    text = str(arg or "").strip()
    parts = text.split(None, 1)
    action = parts[0].lower() if parts else "status"
    rest = parts[1].strip() if len(parts) > 1 else ""
    if action in ("status", "show"):
        return _summary(load(user))
    if action == "help":
        return (
            "Symbolic consciousness 0.1: status, cycle TEXT, focus, why, trace, reflect TEXT, "
            "reset, zero, unlock, lock, smoke, primes [COUNT], concepts [QUERY], theory. "
            + DISCLOSURE + " " + SMOKE_DISCLOSURE
        )
    if action in ("trace", "report", "workspace"):
        return _workspace_text(workspace_report(user=user))
    if action in ("concepts", "concept", "terms", "glossary"):
        return symbolic_terms.text(rest)
    if action in ("theory", "audit"):
        from . import theory as theory_module
        return theory_module.text(user=user)
    if action in ("primes", "prime"):
        count = _as_int(rest or 12, 12)
        values = first_primes(count)
        listing = ", ".join(str(value) for value in values)
        if len(values) > 100:
            listing = "%s, ..., %s" % (
                ", ".join(str(value) for value in values[:24]), values[-1],
            )
        return "\n".join([
            "PRIMES 0.1",
            "- count: %d" % len(values),
            "- values: " + (listing or "(none)"),
            "- deterministic: primes are fixed by definition, not random",
            "- bound: max %d per local request" % MAX_PRIMES,
        ])
    if action == "cycle":
        if not rest:
            return "Usage: @consciousness cycle TEXT"
        return _summary(cycle(rest, user=user))
    if action == "focus":
        state = load(user)
        broadcast = state.get("broadcast") or {}
        if not broadcast:
            attention = state.get("attention") or {}
            return "No broadcast crossed the veil (threshold %.2f). Focus: %s" % (
                attention.get("veil", VEIL_THRESHOLD), attention.get("focus", "below-veil"),
            )
        return "FOCUS: [%s/%s e=%.2f] %s" % (
            broadcast.get("kind", "-"), broadcast.get("source", "-"),
            broadcast.get("energy", broadcast.get("salience", 0.0)), broadcast.get("content", ""),
        )
    if action == "why":
        state = load(user)
        if not state.get("workspace"):
            return "No workspace yet. Run: @consciousness cycle TEXT"
        attention = state.get("attention") or {}
        lines = [
            "WORKSPACE RANKING",
            "veil=%.2f crossed=%s decay=%.2f" % (
                attention.get("veil", VEIL_THRESHOLD),
                "yes" if attention.get("crossed") else "no",
                TEMPORAL_DECAY,
            ),
        ]
        for index, item in enumerate(state["workspace"], 1):
            lines.append("%d. e=%.3f [%s/%s] %s" % (
                index, item.get("energy", item.get("salience", 0.0)), item.get("kind", "-"),
                item.get("source", "-"), item.get("content", ""),
            ))
        gate = state.get("gate") or {}
        binding = state.get("binding") or {}
        lines.append(
            "digest=%s gate=%s binding=%.2f" % (
                state.get("workspace_digest") or "(none)",
                gate.get("decision", "answer"),
                binding.get("score", 0.0),
            )
        )
        lines.append(DISCLOSURE)
        return "\n".join(lines)
    if action == "reflect":
        if not rest:
            return "Usage: @consciousness reflect TEXT"
        return _summary(reflect(rest, user=user))
    if action in ("reset", "clear"):
        return _summary(reset(user))
    if action == "zero":
        return _summary(zero_point(user))
    if action == "unlock":
        return _summary(set_unlock(True, user))
    if action == "lock":
        return _summary(set_unlock(False, user))
    if action == "smoke":
        return _smoke_text(smoke_test(user))
    return (
        "Unknown consciousness command. Use status, cycle TEXT, focus, why, trace, "
        "reflect TEXT, reset, zero, unlock, lock, smoke, primes [COUNT], concepts [QUERY], or theory."
    )
