"""Bounded local telemetry for VOIDAI.

Only event names and small numeric or short string fields are stored. Message
content, prompts, credentials, and keys are rejected. The store is capped so it
cannot grow without bound.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from typing import Any

from . import config

DISCLOSURE = (
    "Bounded local telemetry. Event names and small numeric or short string "
    "fields only. No message content, prompts, credentials, or keys."
)

MAX_EVENTS = 500
MAX_RECENT = 10
_SAFE_NAME = re.compile(r"^[a-z_][a-z0-9_]{0,39}$")
_BLOCKED = ("message", "prompt", "text", "content", "key", "token", "secret", "password", "body", "query")


class TelemetryError(ValueError):
    """Raised when a telemetry field is invalid."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _path(user=None):
    return config.user_dir(user) / "telemetry.json"


def _load(user=None) -> dict[str, Any]:
    try:
        with open(_path(user), "r", encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, dict) and isinstance(data.get("events"), list):
            return data
    except (OSError, ValueError):
        pass
    return {"events": [], "counts": {}}


def _save(data: dict[str, Any], user=None) -> None:
    path = _path(user)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, path)


def _safe_event(event) -> str:
    text = re.sub(r"[^a-z0-9_.-]", "_", str(event or "").strip().lower())[:80].strip("_")
    if not text:
        raise TelemetryError("event name is required")
    return text


def _safe_fields(fields: dict[str, Any]) -> dict[str, Any]:
    result = {}
    for key, value in fields.items():
        name = str(key).strip().lower()
        if not _SAFE_NAME.match(name):
            raise TelemetryError("invalid field name: %s" % key)
        if any(blocked in name for blocked in _BLOCKED):
            raise TelemetryError("field is not allowed in telemetry: %s" % key)
        if isinstance(value, bool):
            result[name] = value
        elif isinstance(value, (int, float)):
            result[name] = value
        elif isinstance(value, str):
            result[name] = value[:200]
        else:
            raise TelemetryError("field %s must be a number, boolean, or short string" % key)
    return result


def record(event, user=None, **fields) -> dict[str, Any]:
    data = _load(user)
    name = _safe_event(event)
    entry = {"at": _now(), "event": name, "fields": _safe_fields(fields)}
    data["events"].insert(0, entry)
    data["events"] = data["events"][:MAX_EVENTS]
    counts = data.get("counts") if isinstance(data.get("counts"), dict) else {}
    counts[name] = int(counts.get(name, 0)) + 1
    data["counts"] = counts
    _save(data, user)
    return {"ok": True, "event": entry, "disclosure": DISCLOSURE}


def snapshot(user=None) -> dict[str, Any]:
    data = _load(user)
    consciousness = {}
    predictions = {}
    try:
        from . import consciousness as consciousness_module
        state = consciousness_module.snapshot(user)
        attention = state.get("attention") or {}
        broadcast = state.get("broadcast") or {}
        consciousness = {
            "cycle": state.get("cycle", 0),
            "veil": attention.get("veil"),
            "crossed": attention.get("crossed"),
            "focus": attention.get("focus"),
            "broadcast": broadcast.get("kind"),
        }
    except Exception:
        consciousness = {"available": False}
    try:
        from . import predict as predict_module
        predictions = predict_module.score(user)
    except Exception:
        predictions = {"available": False}
    return {
        "ok": True,
        "total": len(data["events"]),
        "counts": data.get("counts") or {},
        "last": data["events"][0] if data["events"] else None,
        "recent": data["events"][:MAX_RECENT],
        "consciousness": consciousness,
        "predictions": predictions,
        "disclosure": DISCLOSURE,
    }


def reset(user=None) -> dict[str, Any]:
    _save({"events": [], "counts": {}}, user)
    return {"ok": True, "reset": True, "disclosure": DISCLOSURE}


def text(user=None) -> str:
    data = snapshot(user)
    lines = ["VOIDAI telemetry (bounded local metrics):"]
    lines.append("events=%d" % data["total"])
    for name, count in sorted(data["counts"].items()):
        lines.append("- %s: %d" % (name, count))
    if data["last"]:
        lines.append("last: %s at %s" % (data["last"]["event"], data["last"]["at"]))
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)
