"""A bounded voxel model of Earth's shells, with reference resonance states.

The model samples a sphere on a grid and labels each voxel by the shell its
centre falls in. The shell radii are real (approximate) Earth values normalised
to the surface; the frequencies are the real Schumann cavity resonances used as
reference labels. Nothing here measures the Earth, and no voxel is a sample.

The veil thresholds come from the engine's own formula, so a threshold key is a
record of a symbolic state change, not a discovery about the planet.
"""

from __future__ import annotations

import hashlib
import json
import math

from . import config, engine, geometric

MAX_RESOLUTION = 16
MAX_SPAN = 96
MAX_KEYS = 128

DISCLOSURE = (
    "A voxel model and a reference frequency table, not a measurement of the "
    "Earth. Shell radii are approximate published values, the frequencies are "
    "Schumann resonances used as labels, and a veil key records a symbolic state "
    "change. None of it detects anything under the ground."
)

# outer radius as a fraction of the surface radius (6371 km), plus a reference
# Schumann mode used as a label. Source radii: inner core 1221 km, outer core
# 3480 km, lower mantle 5701 km, upper mantle 6341 km, crust 6371 km.
LAYERS = (
    {"name": "inner_core", "outer": 0.192, "hz": 7.83, "char": "C"},
    {"name": "outer_core", "outer": 0.546, "hz": 14.3, "char": "O"},
    {"name": "lower_mantle", "outer": 0.895, "hz": 20.8, "char": "m"},
    {"name": "upper_mantle", "outer": 0.995, "hz": 27.3, "char": "M"},
    {"name": "crust", "outer": 1.000, "hz": 33.8, "char": "c"},
    {"name": "atmosphere", "outer": 1.016, "hz": 45.0, "char": "."},
)

VEIL_FAMILY = {"THIN": "rosette", "TRANSLUCENT": "helix", "OPAQUE": "lattice"}


def _clamp(value, low=0.0, high=1.0):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return low
    return max(low, min(high, number))


def _path(user=None):
    return config.user_dir(user) / "planet_keys.json"


def _read_keys(user=None):
    try:
        data = json.loads(_path(user).read_text(encoding="utf-8"))
    except Exception:
        return {}
    keys = data.get("keys") if isinstance(data, dict) else None
    return keys if isinstance(keys, dict) else {}


def _write_keys(keys, user=None):
    path = _path(user)
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = dict(sorted(keys.items(), key=lambda item: item[1].get("tick", 0))[-MAX_KEYS:])
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"keys": ordered}, indent=2, sort_keys=True), encoding="utf-8")
    try:
        tmp.chmod(0o600)
    except OSError:
        pass
    tmp.replace(path)


def voxels(resolution=8):
    """Label every grid voxel with the shell it falls in. Bounded and deterministic."""
    size = max(2, min(MAX_RESOLUTION, int(resolution)))
    span = 1.05
    step = (2.0 * span) / size
    outer = LAYERS[-1]["outer"]
    cells = []
    counts = {layer["name"]: 0 for layer in LAYERS}
    for ix in range(size):
        for iy in range(size):
            for iz in range(size):
                x = -span + (ix + 0.5) * step
                y = -span + (iy + 0.5) * step
                z = -span + (iz + 0.5) * step
                radius = math.sqrt(x * x + y * y + z * z)
                if radius > outer:
                    continue
                index = next(
                    (position for position, layer in enumerate(LAYERS) if radius <= layer["outer"]),
                    len(LAYERS) - 1,
                )
                cells.append([ix, iy, iz, index])
                counts[LAYERS[index]["name"]] += 1
    return {
        "ok": True,
        "resolution": size,
        "total": len(cells),
        "counts": counts,
        "cells": cells,
        "disclosure": DISCLOSURE,
    }


def shells():
    """Exact shell volumes and fractions, independent of voxel resolution.

    A voxel grid cannot resolve the crust (0.5% of the radius), so the volume
    fractions are computed analytically and the voxel counts are reported beside
    them rather than instead of them.
    """
    rows = []
    inner = 0.0
    total = LAYERS[-1]["outer"] ** 3
    for layer in LAYERS:
        outer = layer["outer"]
        fraction = (outer ** 3 - inner ** 3) / total
        rows.append({
            "name": layer["name"],
            "inner": inner,
            "outer": outer,
            "fraction": round(fraction, 4),
            "hz": layer["hz"],
        })
        inner = outer
    return {
        "ok": True,
        "shells": rows,
        "total_radius": LAYERS[-1]["outer"],
        "disclosure": DISCLOSURE,
    }


def slice_ascii(data, plane="xz"):
    """One mid-plane cross-section: shell letters, space where there is no voxel."""
    size = data["resolution"]
    mid = size // 2
    grid = [[" "] * size for _ in range(size)]
    for ix, iy, iz, index in data["cells"]:
        if plane == "xz" and iy != mid:
            continue
        if plane == "xy" and iz != mid:
            continue
        if plane == "yz" and ix != mid:
            continue
        column, row = (ix, iz) if plane == "xz" else ((ix, iy) if plane == "xy" else (iy, iz))
        grid[row][column] = LAYERS[index]["char"]
    return "\n".join("".join(row) for row in grid)


def resonance_states(state):
    """The reference Schumann modes, labelled by how hard the current state drives them."""
    signal = float(state["resonance"]["signal"])
    energy = min(1.0, float(state["energy"]["magnitude"]))
    coherence = _clamp(state.get("coherence"))
    rows = []
    for index, layer in enumerate(LAYERS):
        drive = _clamp(abs(signal) * (1.0 + 0.15 * index) * 0.6 + 0.3 * energy + 0.1 * coherence)
        band = "quiet" if drive < 0.35 else ("steady" if drive < 0.7 else "active")
        rows.append({
            "layer": layer["name"],
            "hz": layer["hz"],
            "drive": round(drive, 4),
            "band": band,
            "reference": True,
        })
    return {
        "ok": True,
        "tick": int(state.get("tick") or 0),
        "modes": rows,
        "disclosure": DISCLOSURE,
    }


def _key(before, after, tick):
    payload = "veil:%s>%s@%d" % (before, after, int(tick))
    return hashlib.sha256(payload.encode("utf-8"), usedforsecurity=False).hexdigest()[:12]


def veil_thresholds():
    """The thickness boundaries the veil formula uses, restated as keys."""
    return {
        "ok": True,
        "phases": ["THIN", "TRANSLUCENT", "OPAQUE"],
        "thin_below": 0.3,
        "opaque_above": 0.7,
        "formula": "thickness = 1 - 0.5 * (coherence + min(stability, 1))",
        "disclosure": DISCLOSURE,
    }


def veil_crossings(user=None, span=48):
    """Ticks where the veil changes phase, each with a deterministic key."""
    span = max(2, min(MAX_SPAN, int(span)))
    now = engine.snapshot(user)["tick"]
    start = max(0, now - span + 1)
    stored = _read_keys(user)
    crossings = []
    previous = None
    for tick in range(start, now + 1):
        state = engine.snapshot(user, tick=tick)
        phase = state["veil"]["phase"]
        if previous is not None and phase != previous[1]:
            key = _key(previous[1], phase, tick)
            entry = {
                "key": key,
                "tick": tick,
                "from": previous[1],
                "to": phase,
                "coherence": round(float(state["coherence"]), 4),
                "stability": round(float(state["stability"]), 4),
            }
            crossings.append(entry)
            stored.setdefault(key, entry)
        previous = (tick, phase)
    if crossings:
        _write_keys(stored, user)
    return {
        "ok": True,
        "now": now,
        "start": start,
        "checked": now - start + 1,
        "crossings": crossings,
        "stored": len(stored),
        "disclosure": DISCLOSURE,
    }


def keys(user=None):
    """Every threshold key this user has crossed, oldest first."""
    stored = _read_keys(user)
    return {
        "ok": True,
        "keys": [stored[key] for key in sorted(stored, key=lambda item: stored[item].get("tick", 0))],
        "total": len(stored),
        "max": MAX_KEYS,
        "disclosure": DISCLOSURE,
    }


def unlock(user=None, key=""):
    """Rebuild the state and figure behind a threshold key."""
    key = str(key or "").strip()
    stored = _read_keys(user)
    entry = stored.get(key)
    if not entry:
        return {"ok": False, "error": "unknown key: %s" % (key or "(empty)"), "key": key}
    tick = int(entry.get("tick") or 0)
    state = engine.snapshot(user, tick=tick)
    family = VEIL_FAMILY.get(entry.get("to"), "polygon")
    figure = geometric.spec(family, 0, state, geometric.load_model(user))
    return {
        "ok": True,
        "key": key,
        "entry": entry,
        "tick": tick,
        "family": family,
        "figure_key": geometric.key_for(figure),
        "open": geometric.gate_ok(family, state),
        "state": {
            "coherence": round(float(state["coherence"]), 4),
            "stability": round(float(state["stability"]), 4),
            "resonance": round(float(state["resonance"]["signal"]), 4),
            "veil": state["veil"]["phase"],
            "energy": state["energy"]["band"],
        },
        "disclosure": DISCLOSURE,
    }


def text(user=None):
    data = voxels(8)
    state = engine.snapshot(user)
    modes = resonance_states(state)["modes"]
    crossings = veil_crossings(user, span=48)
    lines = [
        "PLANET MODEL (bounded voxel shells; not a measurement of the Earth)",
        "- resolution: %d^3; voxels inside the outer shell: %d." % (data["resolution"], data["total"]),
        "- voxel counts: " + ", ".join(
            "%s=%d" % (name, count) for name, count in data["counts"].items() if count
        ),
        "- exact volume fractions: " + ", ".join(
            "%s=%.1f%%" % (row["name"], 100 * row["fraction"]) for row in shells()["shells"]
        ),
        "- tick: %d; veil: %s (thickness boundaries 0.3 / 0.7)." % (
            state["tick"], state["veil"]["phase"],
        ),
        "- reference modes (Schumann, as labels): " + ", ".join(
            "%s %.2f Hz %s" % (row["layer"], row["hz"], row["band"]) for row in modes
        ),
        "- threshold keys in this window: %d." % len(crossings["crossings"]),
    ]
    for entry in crossings["crossings"][-4:]:
        lines.append("  %s t=%-4d %s -> %s" % (
            entry["key"], entry["tick"], entry["from"], entry["to"],
        ))
    lines.append(slice_ascii(data, "xz"))
    lines.append("- boundary: " + DISCLOSURE)
    return "\n".join(lines)


def command(arg="", user=None):
    parts = str(arg or "").strip().split(None, 1)
    action = parts[0].lower() if parts else "status"
    rest = parts[1].strip() if len(parts) > 1 else ""
    numbers = [int(token) for token in rest.split() if token.isdigit()]

    if action in ("status", "show", "model"):
        return text(user)
    if action in ("voxel", "voxels", "slice"):
        data = voxels(numbers[0] if numbers else 8)
        return "\n".join([
            "VOXELS %d^3: %d inside the outer shell" % (data["resolution"], data["total"]),
            "- shells: " + ", ".join(
                "%s=%d" % (name, count) for name, count in data["counts"].items() if count
            ),
            slice_ascii(data, "xz"),
            "- boundary: " + DISCLOSURE,
        ])
    if action in ("layers", "shells"):
        data = shells()
        counts = voxels(numbers[0] if numbers else 8)["counts"]
        lines = ["LAYERS (exact volumes; voxel counts are a sampled view)"]
        for row in data["shells"]:
            lines.append("  %-13s r=%.3f-%.3f %6.2f%% %6.2f Hz voxels=%d%s" % (
                row["name"], row["inner"], row["outer"], 100 * row["fraction"], row["hz"],
                counts[row["name"]],
                "  (below voxel size)" if counts[row["name"]] == 0 else "",
            ))
        lines.append("- boundary: " + DISCLOSURE)
        return "\n".join(lines)
    if action in ("resonance", "modes"):
        data = resonance_states(engine.snapshot(user))
        return "\n".join(
            ["RESONANCE (reference Schumann modes, not measured)"] +
            ["  %-13s %6.2f Hz drive=%.3f %s" % (
                row["layer"], row["hz"], row["drive"], row["band"],
            ) for row in data["modes"]] +
            ["- boundary: " + DISCLOSURE]
        )
    if action in ("veil", "thresholds"):
        data = veil_thresholds()
        return "\n".join([
            "VEIL THRESHOLDS",
            "- phases: " + " -> ".join(data["phases"]),
            "- THIN below %.1f; OPAQUE above %.1f." % (data["thin_below"], data["opaque_above"]),
            "- " + data["formula"],
            "- boundary: " + DISCLOSURE,
        ])
    if action in ("keys", "crossings"):
        data = veil_crossings(user, span=numbers[0] if numbers else 48)
        lines = ["VEIL THRESHOLD KEYS (%d checked, %d stored)" % (
            data["checked"], data["stored"],
        )]
        for entry in data["crossings"]:
            lines.append("  %s t=%-4d %s -> %s C=%.3f S=%.3f" % (
                entry["key"], entry["tick"], entry["from"], entry["to"],
                entry["coherence"], entry["stability"],
            ))
        if not data["crossings"]:
            lines.append("  no crossings in this window; the veil held one phase.")
        lines.append("- boundary: " + DISCLOSURE)
        return "\n".join(lines)
    if action == "unlock":
        data = unlock(user, rest)
        if not data["ok"]:
            return data["error"]
        return "\n".join([
            "UNLOCKED %s: tick %d, %s -> %s." % (
                data["key"], data["tick"], data["entry"]["from"], data["entry"]["to"],
            ),
            "- family: %s; figure key: %s; gate: %s." % (
                data["family"], data["figure_key"], "open" if data["open"] else "closed",
            ),
            "- state: C=%.3f S=%.3f R=%.3f veil=%s energy=%s." % (
                data["state"]["coherence"], data["state"]["stability"],
                data["state"]["resonance"], data["state"]["veil"], data["state"]["energy"],
            ),
            "- boundary: " + DISCLOSURE,
        ])
    if action == "explain":
        return "\n".join([
            "PLANET MODEL",
            "- voxels: a %d^3 grid at most, each voxel labelled by the shell its centre "
            "falls in. Shell radii are approximate published values normalised to the "
            "surface radius." % MAX_RESOLUTION,
            "- resonance: the six Schumann cavity modes are used as reference labels, and "
            "the state's drive on each is a computed descriptor.",
            "- veil: thickness = 1 - 0.5*(coherence + min(stability, 1)); THIN below 0.3, "
            "OPAQUE above 0.7.",
            "- keys: a veil phase change produces a deterministic 12-hex key bound to the "
            "tick and the transition. A key rebuilds that state and a figure for it.",
            "- nothing here detects anything under the ground, and a key is not a secret "
            "or a capability.",
            "- boundary: " + DISCLOSURE,
        ])
    return (
        "Unknown planet command. Use status, voxel [N], layers, resonance, veil, keys [SPAN], "
        "unlock KEY, or explain."
    )
