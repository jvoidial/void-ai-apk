"""Geometric mode: build, search, adapt, and unlock symbolic geometry.

The mode turns the engine state into shapes. Five families are supported:

  polygon  - a regular n-gon with a golden-ratio radius
  rosette  - overlapping petals, one per symmetry axis
  spiral   - a logarithmic spiral whose pitch follows the ratio
  lattice  - a jittered grid, one node per harmonic
  cymatic  - a polar interference field, the Chladni-style figure the mode is
             named after

Every figure is deterministic in ``(family, seed, state)``: the same inputs
always produce the same vertices, so a report can be reproduced and a test can
pin it. The state gate decides whether a figure unlocks: a cymatic figure needs
enough energy, a rosette needs a thin veil, a spiral needs a non-negative
resonance signal, and a lattice needs stability at or above 1.0.

"Unlock" means the figure is recorded in the per-user unlock file and its key
becomes addressable. It does not mean a hidden capability, a new physical
measurement, or a change to the model weights. The adaptive model is a running
summary of which families, symmetries, and ratios this user has produced; it
biases the next figure and nothing else.

Symbolic geometry only. Not physics, medicine, or a claim about consciousness.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import time

from . import config, engine

PHI = engine.PHI
FAMILIES = ("polygon", "rosette", "spiral", "lattice", "cymatic")
BASE_SYMMETRY = {"polygon": 5, "rosette": 6, "spiral": 3, "lattice": 4, "cymatic": 6}
SCHUMANN = (7.83, 14.3, 20.8, 27.3, 33.8)
MAX_SHAPES = 64
MAX_POINTS = 96
MAX_SEARCH = 96
EPS = 1e-9

DISCLOSURE = (
    "Symbolic geometry only. Not physics, not a measurement, and not a claim "
    "about consciousness. Unlocks are recorded shapes, not hidden abilities."
)


def _clamp(value, low=0.0, high=1.0):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return low
    if not math.isfinite(number):
        return low
    return max(low, min(high, number))


def _rng(*parts):
    raw = ":".join(str(part) for part in parts).encode("utf-8")[:256]
    return random.Random(int.from_bytes(hashlib.sha256(raw).digest()[:8], "big"))


def _path(user, name):
    return config.user_dir(user) / name


def _read(path, default):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default
    return data if isinstance(data, dict) else default


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
    try:
        tmp.chmod(0o600)
    except OSError:
        pass
    tmp.replace(path)


def gates():
    """The state gate each family has to clear before it unlocks."""
    return {
        "polygon": lambda state: True,
        "cymatic": lambda state: state["energy"]["magnitude"] >= engine.ENERGY_THRESHOLD,
        "rosette": lambda state: state["veil"]["phase"] == "THIN",
        "spiral": lambda state: state["resonance"]["signal"] >= 0.0,
        "lattice": lambda state: state["stability"] >= 1.0,
    }


def gate_ok(family, state):
    return bool(gates().get(family, lambda _state: False)(state))


def load_model(user=None):
    data = _read(_path(user, "geometric_model.json"), {})
    families = data.get("families") if isinstance(data.get("families"), dict) else {}
    return {
        "shapes": int(data.get("shapes") or 0),
        "families": {name: int(families.get(name) or 0) for name in FAMILIES},
        "symmetry_bias": int(data.get("symmetry_bias") or 0),
        "ratio_bias": float(data.get("ratio_bias") or 0.0),
        "updated_at": int(data.get("updated_at") or 0),
    }


def update_model(spec, user=None):
    """Record one shape so the next one is biased toward what this user builds."""
    model = load_model(user)
    model["shapes"] += 1
    model["families"][spec["family"]] = model["families"].get(spec["family"], 0) + 1
    model["symmetry_bias"] = max(-3, min(3, int(model["symmetry_bias"]) + (
        1 if spec["symmetry"] > BASE_SYMMETRY.get(spec["family"], 6) else -1
    )))
    model["ratio_bias"] = round(
        max(-0.25, min(0.25, 0.7 * model["ratio_bias"] + 0.3 * (spec["ratio"] - PHI))), 4
    )
    model["updated_at"] = int(time.time())
    _write(_path(user, "geometric_model.json"), model)
    return model


def load_unlocks(user=None):
    data = _read(_path(user, "geometric_unlocks.json"), {})
    shapes = data.get("shapes") if isinstance(data.get("shapes"), dict) else {}
    return {
        "shapes": {
            key: value for key, value in shapes.items()
            if isinstance(value, dict) and value.get("family") in FAMILIES
        },
        "updated_at": int(data.get("updated_at") or 0),
    }


def _save_unlocks(unlocks, user=None):
    unlocks["updated_at"] = int(time.time())
    _write(_path(user, "geometric_unlocks.json"), unlocks)
    return unlocks


def key_for(spec):
    raw = "%s|%d|%.4f|%s" % (
        spec["family"], spec["symmetry"], spec["ratio"], ",".join(
            "%.2f" % value for value in spec["harmonics"]
        ),
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def spec(family, seed=0, state=None, model=None):
    """Build one figure from a family, a seed, and the live state."""
    family = str(family or "polygon").lower()
    if family not in FAMILIES:
        family = "polygon"
    state = state if isinstance(state, dict) else engine.snapshot()
    model = model if isinstance(model, dict) else load_model()
    rng = _rng(family, seed)

    signal = float(state["resonance"]["signal"])
    energy = float(state["energy"]["magnitude"])
    symmetry = BASE_SYMMETRY[family] + rng.randrange(0, 4) + int(model.get("symmetry_bias", 0))
    symmetry = max(3, min(24, symmetry))
    ratio = PHI + float(model.get("ratio_bias", 0.0)) + 0.08 * (rng.random() - 0.5) + 0.02 * signal
    ratio = max(1.02, min(2.6, ratio))
    harmonics = tuple(
        round(SCHUMANN[index] * (1.0 + 0.05 * symmetry + 0.02 * index), 2)
        for index in range(3)
    )

    points = []
    if family == "polygon":
        for index in range(symmetry):
            angle = 2.0 * math.pi * index / symmetry
            points.append((math.cos(angle), math.sin(angle)))
    elif family == "rosette":
        for index in range(symmetry * 2):
            angle = math.pi * index / symmetry
            radius = math.cos(symmetry * angle / 2.0) ** 2
            points.append((radius * math.cos(angle), radius * math.sin(angle)))
    elif family == "spiral":
        turns = 2.0 + 0.5 * symmetry / 6.0
        for index in range(min(MAX_POINTS, 24 + symmetry * 2)):
            t = turns * math.pi * index / max(1, 24 + symmetry * 2 - 1)
            radius = (ratio ** (t / math.pi)) / (ratio ** turns)
            points.append((radius * math.cos(t), radius * math.sin(t)))
    elif family == "lattice":
        side = max(2, int(round(math.sqrt(symmetry))))
        jitter = 0.08 + 0.06 * _clamp(abs(signal))
        for row in range(side):
            for column in range(side):
                points.append((
                    (column / max(1, side - 1)) - 0.5 + jitter * (rng.random() - 0.5),
                    (row / max(1, side - 1)) - 0.5 + jitter * (rng.random() - 0.5),
                ))
    else:  # cymatic
        lobes = max(2, symmetry // 2)
        for index in range(MAX_POINTS):
            angle = 2.0 * math.pi * index / MAX_POINTS
            radius = 0.5 + 0.5 * (
                0.6 * math.cos(lobes * angle) + 0.4 * math.cos(symmetry * angle + math.pi * signal)
            )
            points.append((radius * math.cos(angle), radius * math.sin(angle)))

    points = [(round(x, 5), round(y, 5)) for x, y in points[:MAX_POINTS]]
    closure = math.dist(points[0], points[-1]) if len(points) > 1 else 0.0
    return {
        "family": family,
        "seed": str(seed),
        "symmetry": symmetry,
        "ratio": round(ratio, 4),
        "harmonics": harmonics,
        "points": points,
        "closure": round(closure, 5),
        "gate": {
            "veil": state["veil"]["phase"],
            "energy": state["energy"]["band"],
            "stability": state["stability"],
            "resonance": round(signal, 4),
        },
        "disclosure": DISCLOSURE,
    }


def metrics(figure, state=None):
    """Bounded descriptors used by search and by the report."""
    state = state if isinstance(state, dict) else engine.snapshot()
    points = figure["points"]
    radius = max((math.hypot(x, y) for x, y in points), default=1.0) or 1.0
    return {
        "points": len(points),
        "symmetry": figure["symmetry"],
        "ratio": figure["ratio"],
        "golden_deviation": round(abs(figure["ratio"] - PHI), 4),
        "radius": round(radius, 4),
        "closure": figure["closure"],
        "coupling": round(abs(math.cos(2.0 * math.pi * figure["ratio"] * float(state["resonance"]["signal"]))), 4),
        "energy": round(float(state["energy"]["magnitude"]), 4),
    }


def render_svg(figure, size=200):
    """A standalone SVG. No scripts, no external references, fixed precision."""
    points = figure["points"]
    radius = max((math.hypot(x, y) for x, y in points), default=1.0) or 1.0
    scale = (size / 2.0 - 6.0) / radius
    centre = size / 2.0
    path = " ".join(
        "%.2f,%.2f" % (centre + x * scale, centre - y * scale) for x, y in points
    )
    tag = "polygon" if figure["family"] in ("polygon", "lattice") else "polyline"
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">'
        '<rect width="%d" height="%d" fill="#0b0b0f"/>'
        '<%s points="%s" fill="none" stroke="#d8c07a" stroke-width="1.2"/>'
        '<circle cx="%.1f" cy="%.1f" r="1.6" fill="#f4e7b8"/>'
        "</svg>"
    ) % (size, size, size, size, size, size, tag, path, centre, centre)


def render_ascii(figure, width=45, height=21):
    """Terminal view. Bounded by ``width`` and ``height``."""
    points = figure["points"]
    radius = max((math.hypot(x, y) for x, y in points), default=1.0) or 1.0
    grid = [[" "] * width for _ in range(height)]
    for x, y in points:
        column = int(round((x / radius * 0.5 + 0.5) * (width - 1)))
        row = int(round((0.5 - y / radius * 0.5) * (height - 1)))
        if 0 <= row < height and 0 <= column < width:
            grid[row][column] = "*"
    centre_row, centre_column = height // 2, width // 2
    if grid[centre_row][centre_column] == " ":
        grid[centre_row][centre_column] = "+"
    return "\n".join("".join(row) for row in grid)


def unlock(figure, state=None, user=None):
    """Record the figure if its gate passes. Returns (unlocked, newly, key)."""
    state = state if isinstance(state, dict) else engine.snapshot()
    key = key_for(figure)
    if not gate_ok(figure["family"], state):
        return False, False, key
    unlocks = load_unlocks(user)
    newly = key not in unlocks["shapes"]
    if len(unlocks["shapes"]) >= MAX_SHAPES and newly:
        return False, False, key
    if newly:
        unlocks["shapes"][key] = {
            "family": figure["family"],
            "symmetry": figure["symmetry"],
            "ratio": figure["ratio"],
            "harmonics": list(figure["harmonics"]),
            "gate": figure["gate"],
            "created_at": int(time.time()),
        }
        _save_unlocks(unlocks, user)
    return True, newly, key


def _target(text):
    """Parse a search target into weighted descriptors."""
    lower = str(text or "").lower()
    target = {"family": None, "symmetry": None, "golden": False, "harmonic": None}
    for family in FAMILIES:
        if family in lower:
            target["family"] = family
    match = None
    for token in lower.replace("-", " ").split():
        if token.isdigit():
            match = int(token)
    if match:
        target["symmetry"] = max(3, min(24, match))
    if "golden" in lower or "phi" in lower or "fibonacci" in lower:
        target["golden"] = True
    for value in SCHUMANN:
        if ("%.2f" % value) in lower:
            target["harmonic"] = value
    return target


def _score(figure, target, state):
    score = 0.0
    if target["family"]:
        score += 1.0 if figure["family"] == target["family"] else 0.0
    if target["symmetry"] is not None:
        score += max(0.0, 1.0 - abs(figure["symmetry"] - target["symmetry"]) / 12.0)
    if target["golden"]:
        score += max(0.0, 1.0 - abs(figure["ratio"] - PHI) / 0.6)
    if target["harmonic"] is not None:
        nearest = min(figure["harmonics"], key=lambda value: abs(value - target["harmonic"]))
        score += max(0.0, 1.0 - abs(nearest - target["harmonic"]) / target["harmonic"])
    score += 0.25 * _clamp(state["stability"] / 2.0)
    return round(score, 4)


def find(text, state=None, user=None, limit=MAX_SEARCH):
    """Bounded search over families and seeds for the closest figure."""
    state = state if isinstance(state, dict) else engine.snapshot()
    model = load_model(user)
    target = _target(text)
    families = (target["family"],) if target["family"] else FAMILIES
    best = None
    tried = 0
    for family in families:
        for seed in range(max(1, min(MAX_SEARCH, int(limit)))):
            if tried >= MAX_SEARCH:
                break
            tried += 1
            figure = spec(family, seed, state, model)
            score = _score(figure, target, state)
            if best is None or score > best[0]:
                best = (score, figure)
    return {"target": target, "tried": tried, "score": best[0], "figure": best[1]}


def adapt(figure, state=None, rate=0.35):
    """Move a figure toward the live state: ratio to golden, symmetry to energy."""
    state = state if isinstance(state, dict) else engine.snapshot()
    rate = _clamp(rate, 0.05, 1.0)
    signal = float(state["resonance"]["signal"])
    energy = float(state["energy"]["magnitude"])
    target_ratio = PHI * (1.0 + 0.05 * signal)
    adapted = dict(figure)
    adapted["ratio"] = round(figure["ratio"] + rate * (target_ratio - figure["ratio"]), 4)
    step = 1 if energy >= 1.0 else -1
    adapted["symmetry"] = max(3, min(24, int(round(
        figure["symmetry"] + rate * step * max(1, figure["symmetry"] / 6.0)
    ))))
    adapted["points"] = spec(adapted["family"], "%s:adapt" % figure["seed"], state, {
        "symmetry_bias": adapted["symmetry"] - BASE_SYMMETRY[figure["family"]],
        "ratio_bias": adapted["ratio"] - PHI,
    })["points"]
    adapted["closure"] = round(math.dist(adapted["points"][0], adapted["points"][-1]), 5) \
        if len(adapted["points"]) > 1 else 0.0
    return adapted


def snapshot(user=None, family="polygon", seed=0, state=None):
    """One full geometric packet for the current state."""
    state = state if isinstance(state, dict) else engine.snapshot(user)
    figure = spec(family, seed, state, load_model(user))
    unlocked, newly, key = unlock(figure, state, user)
    model = update_model(figure, user)
    unlocks = load_unlocks(user)
    return {
        "ok": True,
        "figure": figure,
        "key": key,
        "metrics": metrics(figure, state),
        "unlocked": unlocked,
        "newly_unlocked": newly,
        "unlocks": len(unlocks["shapes"]),
        "max_unlocks": MAX_SHAPES,
        "model": model,
        "state": {
            "coherence": state["coherence"],
            "stability": state["stability"],
            "resonance": state["resonance"]["signal"],
            "veil": state["veil"]["phase"],
            "energy": state["energy"]["band"],
        },
        "disclosure": DISCLOSURE,
    }


def text(packet=None):
    packet = packet if isinstance(packet, dict) else snapshot()
    figure = packet["figure"]
    measured = packet["metrics"]
    model = packet["model"]
    families = ", ".join(
        "%s=%d" % (name, count) for name, count in sorted(model["families"].items()) if count
    ) or "none"
    return "\n".join([
        "GEOMETRIC MODE (symbolic; not physics or a measurement)",
        "- family: %s; seed: %s; key: %s." % (figure["family"], figure["seed"], packet["key"]),
        "- symmetry: %d-fold; ratio: %.4f (golden deviation %.4f)." % (
            figure["symmetry"], figure["ratio"], measured["golden_deviation"],
        ),
        "- harmonics: %s Hz (reference frequencies, not brainwaves)." % ", ".join(
            "%.2f" % value for value in figure["harmonics"]
        ),
        "- points: %d; radius: %.4f; closure: %.4f; coupling: %.4f." % (
            measured["points"], measured["radius"], measured["closure"], measured["coupling"],
        ),
        "- gate: veil=%s; energy=%s; stability=%.3f; resonance=%.3f." % (
            figure["gate"]["veil"], figure["gate"]["energy"],
            figure["gate"]["stability"], figure["gate"]["resonance"],
        ),
        "- unlocked: %s; this shape: %s." % (
            "%d/%d" % (packet["unlocks"], packet["max_unlocks"]),
            "new" if packet["newly_unlocked"] else ("recorded" if packet["unlocked"] else "gate closed"),
        ),
        "- model: %d shapes; families: %s; symmetry bias %+d; ratio bias %+.4f." % (
            model["shapes"], families, model["symmetry_bias"], model["ratio_bias"],
        ),
        "- boundary: " + DISCLOSURE,
    ])


def command(arg="", user=None):
    """Handle ``@geometry`` / ``/geometry`` text for the CLI and chat."""
    parts = str(arg or "").strip().split(None, 1)
    action = parts[0].lower() if parts else "status"
    rest = parts[1].strip() if len(parts) > 1 else ""

    if action in ("status", "show", "simulate", "build"):
        family = rest if rest in FAMILIES else "polygon"
        seed = rest if rest and rest not in FAMILIES else 0
        packet = snapshot(user, family=family, seed=seed)
        return text(packet) + "\n\n" + render_ascii(packet["figure"])
    if action in ("svg", "render"):
        family = rest if rest in FAMILIES else "polygon"
        return render_svg(spec(family, 0, engine.snapshot(user)))
    if action == "find":
        if not rest:
            return "Usage: @geometry find TARGET (family, symmetry like 7-fold, golden, or a frequency)"
        found = find(rest, user=user)
        packet = snapshot(user, family=found["figure"]["family"], seed=found["figure"]["seed"])
        return "score=%.3f after %d tries\n" % (found["score"], found["tried"]) + text(packet)
    if action == "adapt":
        family = rest if rest in FAMILIES else "polygon"
        state = engine.snapshot(user)
        figure = adapt(spec(family, 0, state), state)
        unlocked, newly, key = unlock(figure, state, user)
        update_model(figure, user)
        return "\n".join([
            "adapted: %s %d-fold ratio=%.4f closure=%.4f" % (
                figure["family"], figure["symmetry"], figure["ratio"], figure["closure"],
            ),
            "key: %s; unlocked: %s%s" % (key, "yes" if unlocked else "no",
                                         " (new)" if newly else ""),
            render_ascii(figure),
        ])
    if action in ("unlocks", "list"):
        unlocks = load_unlocks(user)
        if not unlocks["shapes"]:
            return "No geometric states unlocked yet. Run @geometry status."
        lines = ["UNLOCKED GEOMETRY (%d/%d)" % (len(unlocks["shapes"]), MAX_SHAPES)]
        for key, value in sorted(unlocks["shapes"].items(), key=lambda item: item[1]["created_at"]):
            lines.append("- %s %s %d-fold ratio=%.4f" % (
                key, value["family"], value["symmetry"], value["ratio"],
            ))
        return "\n".join(lines)
    if action == "explain":
        return "\n".join([
            "GEOMETRIC MODE",
            "- families: " + ", ".join(FAMILIES),
            "- gates: polygon always; cymatic needs energy >= %.2f; rosette needs a THIN veil; "
            "spiral needs resonance >= 0; lattice needs stability >= 1.0." % engine.ENERGY_THRESHOLD,
            "- find searches at most %d figures; adapt moves ratio toward golden and symmetry "
            "toward the energy band; the model records families, symmetry bias, and ratio bias." % MAX_SEARCH,
            DISCLOSURE,
        ])
    if action in ("reset", "clear"):
        _save_unlocks({"shapes": {}}, user)
        _write(_path(user, "geometric_model.json"), {
            "shapes": 0,
            "families": {name: 0 for name in FAMILIES},
            "symmetry_bias": 0,
            "ratio_bias": 0.0,
            "updated_at": int(time.time()),
        })
        return "Geometric unlocks cleared."
    return "Unknown geometry command. Use status, show FAMILY, svg FAMILY, find TARGET, adapt FAMILY, unlocks, explain, or reset."
