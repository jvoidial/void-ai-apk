"""Bounded symbolic continuity engine 0.1.

The engine composes the existing local PHB, workspace, threshold, and Nora
state into one persisted view. It is a state tracker, not consciousness,
sentience, feelings, or superintelligence.
"""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any

from . import config, consciousness, nora, phb, thresholds

ENGINE_VERSION = "0.1"
MAX_NARRATIVE = 16
MAX_VOXELS = 8

DISCLOSURE = (
    "Continuity engine 0.1 is a bounded symbolic state tracker. It is not "
    "consciousness, sentience, feelings, or superintelligence. Humans use "
    "essentially all of the brain; the '10%' figure is a myth, and a higher "
    "continuity score is not a path to superintelligence."
)

CONTEXT_WORDS = (
    "remember",
    "earlier",
    "last time",
    "before",
    "continue",
    "thread",
    "continuity",
    "what do you know about me",
    "what have we",
    "what is my",
    "what was my",
    "what's my",
    "what did i",
    "do you remember",
    "did i tell",
    "we discussed",
    "i told you",
    "i said",
)


def _clamp(value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return min(1.0, max(0.0, number))


def _clean(value: Any, limit: int = 240) -> str:
    text = " ".join(str(value or "").split())
    return text[:limit]


def _path(user: str | None = None):
    return config.user_dir(user) / "continuity.json"


def _default_state() -> dict[str, Any]:
    return {
        "engine": ENGINE_VERSION,
        "turns": 0,
        "continuity": 0.0,
        "phb": {name: float(phb.DEFAULT_STATE.get(name, 0.0)) for name in phb.LAYERS},
        "voxels": [],
        "attention": {
            "focus": "",
            "breadth": 0.0,
            "competition": 0.0,
            "veil": consciousness.VEIL_THRESHOLD,
            "crossed": False,
        },
        "thresholds": {
            "k_index": 0.0,
            "energy": 0.0,
            "veil": consciousness.VEIL_THRESHOLD,
            "decay": consciousness.TEMPORAL_DECAY,
        },
        "nora": {},
        "narrative": [],
        "updated_at": 0,
    }


def _normalize(data: Any) -> dict[str, Any]:
    base = _default_state()
    if not isinstance(data, dict):
        return base
    try:
        base["turns"] = max(0, int(data.get("turns", 0)))
    except (TypeError, ValueError):
        pass
    base["continuity"] = _clamp(data.get("continuity", 0.0))
    try:
        base["updated_at"] = max(0, int(data.get("updated_at", 0)))
    except (TypeError, ValueError):
        pass
    phb_state = data.get("phb")
    if isinstance(phb_state, dict):
        for name in phb.LAYERS:
            base["phb"][name] = _clamp(phb_state.get(name, base["phb"][name]))
    voxels = data.get("voxels")
    if isinstance(voxels, list):
        base["voxels"] = [item for item in voxels if isinstance(item, dict)][:MAX_VOXELS]
    attention = data.get("attention")
    if isinstance(attention, dict):
        base["attention"].update({
            "focus": _clean(attention.get("focus"), 48),
            "breadth": _clamp(attention.get("breadth", 0.0)),
            "competition": _clamp(attention.get("competition", 0.0)),
            "veil": _clamp(attention.get("veil", consciousness.VEIL_THRESHOLD)),
            "crossed": bool(attention.get("crossed")),
        })
    threshold_state = data.get("thresholds")
    if isinstance(threshold_state, dict):
        base["thresholds"].update({
            "k_index": _clamp(threshold_state.get("k_index", 0.0)),
            "energy": _clamp(threshold_state.get("energy", 0.0)),
            "veil": _clamp(threshold_state.get("veil", consciousness.VEIL_THRESHOLD)),
            "decay": _clamp(threshold_state.get("decay", consciousness.TEMPORAL_DECAY)),
        })
    nora_state = data.get("nora")
    if isinstance(nora_state, dict):
        base["nora"] = dict(nora_state)
    narrative = data.get("narrative")
    if isinstance(narrative, list):
        base["narrative"] = [item for item in narrative if isinstance(item, dict)][-MAX_NARRATIVE:]
    base["engine"] = ENGINE_VERSION
    return base


def load(user: str | None = None) -> dict[str, Any]:
    try:
        with open(_path(user), "r", encoding="utf-8") as handle:
            return _normalize(json.load(handle))
    except (OSError, ValueError):
        return _default_state()


def save(state: dict[str, Any], user: str | None = None) -> dict[str, Any]:
    normalized = _normalize(state)
    path = _path(user)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(normalized, handle, indent=2, sort_keys=True)
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    tmp.replace(path)
    return snapshot(user, normalized)


def snapshot(user: str | None = None, state: dict[str, Any] | None = None) -> dict[str, Any]:
    result = json.loads(json.dumps(_normalize(state if state is not None else load(user))))
    result["disclosure"] = DISCLOSURE
    return result


def _compact_voxels(workspace: Any) -> list[dict[str, Any]]:
    items = []
    for item in workspace or []:
        if not isinstance(item, dict):
            continue
        items.append({
            "kind": _clean(item.get("kind"), 24),
            "symbol": _clean(item.get("symbol"), 48),
            "energy": round(_clamp(item.get("energy", item.get("salience", 0.0))), 4),
        })
    items.sort(key=lambda item: (-item["energy"], item["symbol"]))
    return items[:MAX_VOXELS]


def _compact_nora(state: Any) -> dict[str, Any]:
    if not isinstance(state, dict):
        return {}
    return {
        "name": _clean(state.get("name"), 80),
        "tone": _clean(state.get("tone"), 24),
        "preferences": [_clean(item, 120) for item in (state.get("preferences") or [])[:6]],
        "wins": [_clean(item, 120) for item in (state.get("wins") or [])[:6]],
        "open_loops": [_clean(item, 120) for item in (state.get("open_loops") or [])[:6]],
        "checkins": max(0, int(state.get("checkins", 0) or 0)),
    }


def record(
    user: str | None = None,
    text: str = "",
    reply: str = "",
    mode: str = "fast",
    phb_state: dict[str, Any] | None = None,
    snapshot: dict[str, Any] | None = None,
    nora_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compose the current local state after a turn. No network or model call."""
    user = config.sanitize_user(user or config.default_user())
    state = load(user)
    phb_state = phb_state if isinstance(phb_state, dict) else phb.load_state(user)
    snapshot = snapshot if isinstance(snapshot, dict) else consciousness.load(user)
    nora_state = nora_state if isinstance(nora_state, dict) else nora.load(user)

    attention = snapshot.get("attention") or {}
    meta = snapshot.get("metacognition") or {}
    top_energy = 0.0
    for item in snapshot.get("workspace") or []:
        if isinstance(item, dict):
            top_energy = max(top_energy, _clamp(item.get("energy", item.get("salience", 0.0))))

    k_state = thresholds.k_index(
        top_energy,
        phb_state.get("coherence", 0.0),
        phb_state.get("narrative", 0.0),
    )
    score = (
        0.35 * _clamp(phb_state.get("coherence", 0.0))
        + 0.25 * _clamp(phb_state.get("narrative", 0.0))
        + 0.20 * (1.0 - _clamp(meta.get("uncertainty", 0.0)))
        + 0.10 * (1.0 if attention.get("crossed") else 0.0)
        + 0.10 * (1.0 if nora_state.get("name") else 0.0)
    )

    state["turns"] += 1
    state["continuity"] = round(_clamp(score), 4)
    state["phb"] = {name: round(_clamp(phb_state.get(name, 0.0)), 4) for name in phb.LAYERS}
    state["voxels"] = _compact_voxels(snapshot.get("workspace"))
    state["attention"] = {
        "focus": _clean(attention.get("focus"), 48),
        "breadth": round(_clamp(attention.get("breadth", 0.0)), 4),
        "competition": round(_clamp(attention.get("competition", 0.0)), 4),
        "veil": round(_clamp(attention.get("veil", consciousness.VEIL_THRESHOLD)), 4),
        "crossed": bool(attention.get("crossed")),
    }
    state["thresholds"] = {
        "k_index": k_state["k_index"],
        "energy": round(top_energy, 4),
        "veil": round(_clamp(consciousness.VEIL_THRESHOLD), 4),
        "decay": round(_clamp(consciousness.TEMPORAL_DECAY), 4),
    }
    state["nora"] = _compact_nora(nora_state)
    entry = {
        "turn": state["turns"],
        "mode": _clean(mode, 24) or "fast",
        "text": _clean(text, 180),
        "reply": _clean(reply, 120),
        "ts": int(time.time()),
    }
    state["narrative"] = (state["narrative"] + [entry])[-MAX_NARRATIVE:]
    state["updated_at"] = int(time.time())
    return save(state, user)


def tick(user: str | None = None, text: str = "", reply: str = "", mode: str = "fast") -> dict[str, Any]:
    """Run one full local turn through PHB, Nora, and the workspace, then record."""
    user = config.sanitize_user(user or config.default_user())
    text = str(text or "").strip()
    if not text:
        raise ValueError("continuity tick requires text")
    phb_state = phb.nudge(phb.load_state(user), text)
    phb.save_state(phb_state, user)
    nora_state = nora.observe(text, reply, user)
    workspace = consciousness.cycle(
        text, user=user, mode=mode, phb_state=phb_state, nora_state=nora_state,
    )
    phb_state = phb.reflect(phb_state, text, reply)
    phb.save_state(phb_state, user)
    if reply:
        consciousness.reflect(reply, user=user)
    snapshot = consciousness.snapshot(user) or workspace
    return record(
        user=user,
        text=text,
        reply=reply,
        mode=mode,
        phb_state=phb_state,
        snapshot=snapshot,
        nora_state=nora_state,
    )


def _query_terms(text):
    return {
        term for term in re.findall(r"[a-z0-9][a-z0-9_-]{2,}", str(text or "").lower())
        if term not in {
            "the", "and", "for", "you", "your", "what", "when", "where", "which",
            "who", "why", "how", "about", "remember", "recall", "memory", "tell",
            "with", "from", "this", "that", "have", "does", "did", "was", "were",
            "are", "can", "could", "would", "should", "please", "keep", "thread",
        }
    }


_CODE_RE = re.compile(r"\b[A-Za-z]{2,}-\d+\b")


def _conflicting(left, right):
    left_codes = set(_CODE_RE.findall(left))
    right_codes = set(_CODE_RE.findall(right))
    return bool(left_codes and right_codes and left_codes != right_codes)


def _recall(state, text, limit=2):
    terms = _query_terms(text)
    if not terms:
        return []
    hits = []
    seen = []
    for item in reversed(state.get("narrative") or []):
        value = str(item.get("text") or "").strip()
        if not value:
            continue
        words = set(re.findall(r"[a-z0-9][a-z0-9_-]{2,}", value.lower()))
        if not (terms & words):
            continue
        if any(
            _conflicting(value, prior_value)
            or len(words & prior_words) / max(1, len(words | prior_words)) >= 0.4
            for prior_value, prior_words in seen
        ):
            continue
        hits.append(value[:180])
        seen.append((value, words))
        if len(hits) >= limit:
            break
    return hits


def context(user: str | None = None, text: str = "") -> str:
    """Return a bounded prompt block only when the turn asks about continuity."""
    lowered = str(text or "").lower()
    if not any(word in lowered for word in CONTEXT_WORDS):
        return ""
    state = load(user)
    if state["turns"] <= 0:
        return ""
    top = state["voxels"][0] if state["voxels"] else {}
    phb_state = state["phb"]
    threshold_state = state["thresholds"]
    nora_state = state.get("nora") or {}
    lines = [
        "CONTINUITY ENGINE 0.1 (symbolic, local):",
        "- turns: %d" % state["turns"],
        "- continuity score: %.2f (bounded control metric)" % state["continuity"],
        "- PHB: coherence=%.2f intent=%.2f narrative=%.2f" % (
            phb_state.get("coherence", 0.0),
            phb_state.get("intent", 0.0),
            phb_state.get("narrative", 0.0),
        ),
    ]
    if top:
        lines.append("- top voxel: %s/%s %.2f" % (
            top.get("kind", "-"), top.get("symbol", "-"), top.get("energy", 0.0),
        ))
    lines.append("- threshold: k_index=%.2f veil=%.2f" % (
        threshold_state.get("k_index", 0.0), threshold_state.get("veil", 0.0),
    ))
    if nora_state.get("name"):
        lines.append("- name: %s" % nora_state["name"])
    preferences = nora_state.get("preferences") or []
    if preferences:
        lines.append("- preferences: %s" % "; ".join(preferences[:3]))
    for item in _recall(state, text):
        lines.append("- recall: %s" % item)
    if state["narrative"]:
        lines.append("- last thread: %s" % state["narrative"][-1].get("text", ""))
    lines.append(DISCLOSURE)
    return "\n".join(lines)[:1200]


def detail(user: str | None = None) -> dict[str, Any]:
    state = snapshot(user)
    return {
        "ok": True,
        "engine": ENGINE_VERSION,
        "state": state,
        "score": {
            "continuity": state["continuity"],
            "components": {
                "phb": state["phb"],
                "thresholds": state["thresholds"],
                "attention": state["attention"],
            },
        },
        "sentience": {
            "claim": False,
            "note": "No consciousness, sentience, feelings, or superintelligence claim.",
        },
        "brain": {
            "ten_percent_myth": True,
            "note": "Humans use essentially all of the brain; 100% is normal, not a superpower.",
        },
        "disclosure": DISCLOSURE,
    }


def text(user: str | None = None) -> str:
    state = load(user)
    top = state["voxels"][0] if state["voxels"] else {}
    lines = [
        "CONTINUITY ENGINE %s (symbolic)" % ENGINE_VERSION,
        "- turns: %d" % state["turns"],
        "- continuity: %.2f" % state["continuity"],
        "- PHB: coherence=%.2f reflex=%.2f working=%.2f circuit=%.2f intent=%.2f narrative=%.2f" % tuple(
            state["phb"].get(name, 0.0) for name in phb.LAYERS
        ),
        "- threshold: k_index=%.2f veil=%.2f decay=%.2f" % (
            state["thresholds"].get("k_index", 0.0),
            state["thresholds"].get("veil", 0.0),
            state["thresholds"].get("decay", 0.0),
        ),
    ]
    if top:
        lines.append("- top voxel: %s/%s %.2f" % (
            top.get("kind", "-"), top.get("symbol", "-"), top.get("energy", 0.0),
        ))
    if state["nora"].get("name"):
        lines.append("- name: %s" % state["nora"]["name"])
    if state["narrative"]:
        lines.append("- last thread: %s" % state["narrative"][-1].get("text", ""))
    lines.append(DISCLOSURE)
    return "\n".join(lines)


def reset(user: str | None = None) -> dict[str, Any]:
    user = config.sanitize_user(user or config.default_user())
    path = _path(user)
    if path.exists():
        path.unlink()
    return snapshot(user)
