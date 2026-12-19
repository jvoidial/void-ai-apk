"""An opt-in cycle clock: the chronovisor advances without a conversation.

Advancing a cycle with nobody talking means the symbolic state changes without
evidence, so the clock is opt-in, bounded, and labelled. Every tick it produces
is written to ``clock.json`` and marked in the geometric timeline as
clock-origin, so a quiet hour is never mistaken for an hour of conversation.

The clock moves the consciousness cycle only. Layer amplitudes stay where they
were, which is why a projected tick still uses the current layers.
"""

from __future__ import annotations

import json
import time

from . import config, consciousness

MAX_STEPS = 12
MIN_INTERVAL = 60
DEFAULT_INTERVAL = 3600
MAX_MARKS = 256

DISCLOSURE = (
    "A clock tick advances the symbolic consciousness cycle with no conversation "
    "behind it. It is not time passing in the world, not a measurement, and not "
    "evidence about the user."
)


def _path(user=None):
    return config.user_dir(user) / "clock.json"


def _default():
    return {
        "enabled": False,
        "interval_seconds": DEFAULT_INTERVAL,
        "last_advance": None,
        "advances": 0,
        "marks": [],
    }


def _read(user=None):
    try:
        data = json.loads(_path(user).read_text(encoding="utf-8"))
    except Exception:
        return _default()
    if not isinstance(data, dict):
        return _default()
    merged = _default()
    merged["enabled"] = bool(data.get("enabled"))
    try:
        merged["interval_seconds"] = max(MIN_INTERVAL, int(data.get("interval_seconds") or DEFAULT_INTERVAL))
    except (TypeError, ValueError):
        merged["interval_seconds"] = DEFAULT_INTERVAL
    last = data.get("last_advance")
    merged["last_advance"] = int(last) if isinstance(last, (int, float)) else None
    try:
        merged["advances"] = max(0, int(data.get("advances") or 0))
    except (TypeError, ValueError):
        merged["advances"] = 0
    marks = data.get("marks")
    merged["marks"] = [int(mark) for mark in marks if isinstance(mark, int)][-MAX_MARKS:] if isinstance(marks, list) else []
    return merged


def _write(data, user=None):
    path = _path(user)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
    try:
        tmp.chmod(0o600)
    except OSError:
        pass
    tmp.replace(path)


def marks(user=None):
    """Ticks the clock produced, oldest first."""
    return _read(user)["marks"]


def is_clock_tick(user=None, tick=0):
    return int(tick) in set(_read(user)["marks"])


def status(user=None, now=None):
    now = int(time.time()) if now is None else int(now)
    data = _read(user)
    last = data["last_advance"]
    due_in = None
    if data["enabled"]:
        due_in = 0 if last is None else max(0, data["interval_seconds"] - (now - last))
    return {
        "ok": True,
        "enabled": data["enabled"],
        "interval_seconds": data["interval_seconds"],
        "last_advance": last,
        "due_in_seconds": due_in,
        "advances": data["advances"],
        "marks": len(data["marks"]),
        "max_steps": MAX_STEPS,
        "tick": int(consciousness.load(user).get("cycle") or 0),
        "disclosure": DISCLOSURE,
    }


def enable(user=None, interval=DEFAULT_INTERVAL, now=None):
    now = int(time.time()) if now is None else int(now)
    data = _read(user)
    data["enabled"] = True
    data["interval_seconds"] = max(MIN_INTERVAL, int(interval))
    data["last_advance"] = now
    _write(data, user)
    return status(user, now)


def disable(user=None, now=None):
    data = _read(user)
    data["enabled"] = False
    _write(data, user)
    return status(user, now)


def advance(user=None, now=None, force=False):
    """Advance at most MAX_STEPS cycles, one per elapsed interval.

    Returns ``advanced: 0`` when the clock is off, not yet due, or forced off,
    so callers can call this on every turn without side effects.
    """
    now = int(time.time()) if now is None else int(now)
    data = _read(user)
    if not data["enabled"] and not force:
        return {"ok": True, "advanced": 0, "reason": "clock is off", "disclosure": DISCLOSURE}

    last = data["last_advance"] if data["last_advance"] is not None else now
    elapsed = max(0, now - last)
    steps = 1 if force else elapsed // data["interval_seconds"]
    steps = max(0, min(MAX_STEPS, int(steps)))
    if steps == 0:
        return {
            "ok": True,
            "advanced": 0,
            "reason": "not due",
            "due_in_seconds": max(0, data["interval_seconds"] - elapsed),
            "disclosure": DISCLOSURE,
        }

    state = consciousness.load(user)
    start_tick = int(state.get("cycle") or 0)
    state["cycle"] = start_tick + steps
    consciousness.save(state, user)

    produced = list(range(start_tick + 1, start_tick + steps + 1))
    data["marks"] = (data["marks"] + produced)[-MAX_MARKS:]
    data["advances"] = data["advances"] + steps
    data["last_advance"] = now
    _write(data, user)

    return {
        "ok": True,
        "advanced": steps,
        "from_tick": start_tick,
        "to_tick": start_tick + steps,
        "marks": produced,
        "capped": steps >= MAX_STEPS,
        "disclosure": DISCLOSURE,
    }


def text(user=None, now=None):
    data = status(user, now)
    lines = [
        "CYCLE CLOCK (opt-in; advances a symbolic cycle, not time in the world)",
        "- enabled: %s; interval: %ds; advances: %d." % (
            "yes" if data["enabled"] else "no", data["interval_seconds"], data["advances"],
        ),
        "- tick: %d; clock-produced ticks recorded: %d." % (data["tick"], data["marks"]),
    ]
    if data["enabled"]:
        due = data["due_in_seconds"]
        lines.append("- next tick: %s." % ("due now" if due == 0 else "in %ds" % due))
    else:
        lines.append("- next tick: none; the clock only moves when you turn it on.")
    lines.append("- max %d cycles per advance; layers are not stepped, so a projected tick "
                 "still uses the current amplitudes." % MAX_STEPS)
    lines.append("- boundary: " + DISCLOSURE)
    return "\n".join(lines)


def command(arg="", user=None):
    parts = str(arg or "").strip().split(None, 1)
    action = parts[0].lower() if parts else "status"
    rest = parts[1].strip() if len(parts) > 1 else ""

    if action in ("status", "show"):
        return text(user)
    if action in ("on", "enable", "start"):
        interval = next((int(token) for token in rest.split() if token.isdigit()), DEFAULT_INTERVAL)
        data = enable(user, interval=interval)
        return "Clock on: one cycle every %ds (max %d per advance).\n%s" % (
            data["interval_seconds"], MAX_STEPS, DISCLOSURE,
        )
    if action in ("off", "disable", "stop"):
        disable(user)
        return "Clock off. The cycle only moves when you talk or advance it yourself."
    if action in ("advance", "tick", "now"):
        data = advance(user, force=True)
        return "Advanced %d cycle(s): tick %d -> %d." % (
            data["advanced"], data["from_tick"], data["to_tick"],
        )
    if action == "explain":
        return "\n".join([
            "CYCLE CLOCK",
            "- the clock advances the consciousness cycle on an interval you set; it is off "
            "by default and never advances on its own.",
            "- a clock tick is labelled: geometric timeline marks it as clock-origin, so a "
            "quiet hour is not mistaken for an hour of conversation.",
            "- the clock moves the cycle only. Layer amplitudes stay put, which is why "
            "reconstructed frames use the current layers.",
            "- at most %d cycles per advance; the interval has a %ds floor." % (MAX_STEPS, MIN_INTERVAL),
            "- boundary: " + DISCLOSURE,
        ])
    return "Unknown clock command. Use status, on [SECONDS], off, advance, or explain."
