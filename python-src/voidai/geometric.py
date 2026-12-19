"""Geometric mode: build, search, adapt, and unlock symbolic geometry.

The mode turns the engine state into shapes. Ten families are supported:

  polygon   - a regular n-gon with a golden-ratio radius
  rosette   - overlapping petals, one per symmetry axis
  spiral    - a logarithmic spiral whose pitch follows the ratio
  lattice   - a jittered grid, one node per harmonic
  cymatic   - a polar interference field, the Chladni-style figure the mode is
              named after
  hyper     - a tesseract projected through w, with the tick as the fourth axis
  helix     - a double strand and its rungs
  vortex    - a field of twisting arms
  poly      - one of the five Platonic solids, rotated by the tick
  labyrinth - a generated maze and the shortest path through it

Every figure is deterministic in ``(family, seed, state)``: the same inputs
always produce the same vertices, so a report can be reproduced and a test can
pin it. The state gate decides whether a figure unlocks: a cymatic figure needs
enough energy, a rosette needs a thin veil, a spiral needs a non-negative
resonance signal, a lattice needs stability at or above 1.0, and a labyrinth
needs coherence at or above 0.5.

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
from collections import deque

from . import config, engine

PHI = engine.PHI
FAMILIES = (
    "polygon", "rosette", "spiral", "lattice", "cymatic", "hyper", "helix", "vortex",
    "poly", "labyrinth",
)
FAMILY_ALIASES = {
    "tesseract": "hyper", "hypercube": "hyper", "4d": "hyper", "fourth dimension": "hyper",
    "dna": "helix", "double helix": "helix", "strand": "helix",
    "plasma": "vortex", "twist": "vortex", "whirl": "vortex",
    "flower": "rosette", "mandala": "rosette",
    "chladni": "cymatic", "cymatics": "cymatic", "standing wave": "cymatic",
    "golden spiral": "spiral", "fibonacci": "spiral",
    "grid": "lattice", "mesh": "lattice",
    "polyhedron": "poly", "platonic": "poly", "solid": "poly",
    "maze": "labyrinth", "labyrinth": "labyrinth",
}

BASE_SYMMETRY = {
    "polygon": 5, "rosette": 6, "spiral": 3, "lattice": 4, "cymatic": 6,
    "hyper": 4, "helix": 2, "vortex": 5, "poly": 6, "labyrinth": 4,
}

PHI_CONST = (1.0 + 5.0 ** 0.5) / 2.0

SOLIDS = {
    0: ("tetrahedron", ((1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1))),
    1: ("cube", tuple((x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1))),
    2: ("octahedron", ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))),
    3: ("icosahedron", tuple(
        vertex
        for x, y in ((0, 1), (0, -1), (1, 0), (-1, 0))
        for vertex in ((x, y * PHI_CONST, 0), (0, x, y * PHI_CONST), (y * PHI_CONST, 0, x))
    )),
    4: ("dodecahedron", tuple(
        [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        + [(0, y / PHI_CONST, z * PHI_CONST) for y in (-1, 1) for z in (-1, 1)]
        + [(y / PHI_CONST, z * PHI_CONST, 0) for y in (-1, 1) for z in (-1, 1)]
        + [(y * PHI_CONST, 0, z / PHI_CONST) for y in (-1, 1) for z in (-1, 1)]
    )),
}
SCHUMANN = (7.83, 14.3, 20.8, 27.3, 33.8)
MAX_SHAPES = 64
MAX_POINTS = 96
MAX_SEARCH = 96
MAX_HISTORY = 512
MAX_FRAMES = 240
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
        "hyper": lambda state: state["resonance"]["signal"] >= 0.0,
        "helix": lambda state: state["stability"] >= 1.0,
        "vortex": lambda state: state["energy"]["magnitude"] >= engine.ENERGY_THRESHOLD,
        "poly": lambda state: state["stability"] >= 1.0,
        "labyrinth": lambda state: state["coherence"] >= 0.5,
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
    elif family == "hyper":
        # A tesseract rotated in the x-w and y-z planes and projected through w.
        # The tick is the fourth coordinate, so the same seed gives a different
        # projection at every tick.
        tick = float(state.get("tick") or 0)
        spin = 0.30 + 0.02 * symmetry
        angle_xw = spin * tick + 0.5 * signal
        angle_yz = 0.6 * angle_xw
        for index in range(16):
            x = 1.0 if index & 1 else -1.0
            y = 1.0 if index & 2 else -1.0
            z = 1.0 if index & 4 else -1.0
            w = 1.0 if index & 8 else -1.0
            xr = x * math.cos(angle_xw) - w * math.sin(angle_xw)
            wr = x * math.sin(angle_xw) + w * math.cos(angle_xw)
            yr = y * math.cos(angle_yz) - z * math.sin(angle_yz)
            depth = 2.7 + 0.35 * wr
            points.append((1.9 * xr / depth, 1.9 * yr / depth))
    elif family == "helix":
        # Two strands and their rungs. A double helix, not a claim about DNA.
        count = max(6, min(MAX_POINTS // 2, 10 + symmetry * 2))
        for index in range(count):
            progress = index / max(1, count - 1)
            turn = 2.0 * math.pi * (1.5 + 0.25 * symmetry / 6.0) * progress
            y = 0.9 * progress - 0.45
            points.append((0.55 * math.cos(turn), y))
            points.append((0.55 * math.cos(turn + math.pi), y))
    elif family == "vortex":
        # Twisting arms, one per symmetry pair. A symbolic vortex, not plasma.
        arms = max(2, symmetry // 2)
        per_arm = max(4, min(MAX_POINTS // arms, 8 + symmetry))
        for arm in range(arms):
            base = 2.0 * math.pi * arm / arms
            for index in range(per_arm):
                progress = index / max(1, per_arm - 1)
                turn = 3.0 * math.pi * progress
                radius = progress ** 0.8
                twist = base + turn + 0.6 * signal * math.sin(2.0 * turn)
                points.append((radius * math.cos(twist), radius * math.sin(twist)))
    elif family == "poly":
        # A Platonic solid rotated by the tick and projected orthographically.
        solid = symmetry % 5
        _, vertices = SOLIDS[solid]
        angle = 0.22 * float(state.get("tick") or 0) + 0.5 * signal
        cos_a, sin_a = math.cos(angle), math.sin(angle)
        cos_b, sin_b = math.cos(0.7 * angle), math.sin(0.7 * angle)
        projected = []
        for x, y, z in vertices:
            xr = x * cos_a - z * sin_a
            zr = x * sin_a + z * cos_a
            yr = y * cos_b - zr * sin_b
            projected.append((xr, yr))
        reach = max(max(abs(x), abs(y)) for x, y in projected) or 1.0
        points.extend((x / reach, y / reach) for x, y in projected)
    elif family == "labyrinth":
        # A generated maze and the shortest path through it. Deterministic per seed.
        side = max(4, min(9, 4 + symmetry // 3))
        walls = {}
        visited = {(0, 0)}
        stack = [(0, 0)]
        while stack:
            cx, cy = stack[-1]
            options = [
                (cx + dx, cy + dy)
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                if 0 <= cx + dx < side and 0 <= cy + dy < side
                and (cx + dx, cy + dy) not in visited
            ]
            if not options:
                stack.pop()
                continue
            step = options[rng.randrange(len(options))]
            walls.setdefault((cx, cy), set()).add(step)
            walls.setdefault(step, set()).add((cx, cy))
            visited.add(step)
            stack.append(step)
        previous = {(0, 0): None}
        queue = deque([(0, 0)])
        goal = (side - 1, side - 1)
        while queue and goal not in previous:
            node = queue.popleft()
            for neighbour in sorted(walls.get(node, ())):
                if neighbour not in previous:
                    previous[neighbour] = node
                    queue.append(neighbour)
        path = []
        node = goal if goal in previous else (0, 0)
        while node is not None:
            path.append(node)
            node = previous.get(node)
        for x, y in reversed(path[:MAX_POINTS]):
            points.append((round(2.0 * x / (side - 1) - 1.0, 4), round(2.0 * y / (side - 1) - 1.0, 4)))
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
        "tick": int(state.get("tick") or 0),
        "model": {
            "symmetry_bias": int(model.get("symmetry_bias", 0)),
            "ratio_bias": float(model.get("ratio_bias", 0.0)),
        },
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
    length = sum(
        math.dist(points[index], points[(index + 1) % len(points)])
        for index in range(len(points))
    ) if len(points) > 1 else 0.0
    area = 0.0
    for index in range(len(points)):
        x1, y1 = points[index]
        x2, y2 = points[(index + 1) % len(points)]
        area += x1 * y2 - x2 * y1
    return {
        "points": len(points),
        "path_length": round(length, 4),
        "shoelace_area": round(abs(area) / 2.0, 4),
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


def render_svg_sequence(figures, size=200, seconds=4.0):
    """An animated SVG: one frame per figure.

    Declarative SMIL only: no script, no external references. The first frame is
    visible without animation, so a static viewer still shows a figure.
    """
    figures = [figure for figure in figures if figure.get("points")]
    if not figures:
        return render_svg({"family": "polygon", "points": [(0.0, 0.0)]}, size)
    radius = max(
        max(math.hypot(x, y) for x, y in figure["points"]) for figure in figures
    ) or 1.0
    scale = (size / 2.0 - 6.0) / radius
    centre = size / 2.0
    frames = len(figures)
    duration = max(0.5, min(30.0, float(seconds)))
    parts = []
    for index, figure in enumerate(figures):
        tag = "polygon" if figure["family"] in ("polygon", "lattice") else "polyline"
        path = " ".join(
            "%.2f,%.2f" % (centre + x * scale, centre - y * scale) for x, y in figure["points"]
        )
        start = max(0.0001, index / float(frames))
        end = min(0.9999, (index + 1) / float(frames))
        if index == 0:
            style, values, key_times = "inline", "inline;inline;none;none", "0;0.0001;%.4f;1" % end
        else:
            style, values, key_times = "none", "none;inline;none;none", "0;%.4f;%.4f;1" % (start, end)
        parts.append(
            '<g style="display:%s"><animate attributeName="display" values="%s" '
            'keyTimes="%s" dur="%.2fs" repeatCount="indefinite" calcMode="discrete"/>'
            '<%s points="%s" fill="none" stroke="#d8c07a" stroke-width="1.2"/></g>'
            % (style, values, key_times, duration, tag, path)
        )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">'
        '<title>%s over %d ticks</title>'
        '<rect width="%d" height="%d" fill="#0b0b0f"/>%s'
        '<circle cx="%.1f" cy="%.1f" r="1.6" fill="#f4e7b8"/>'
        "</svg>"
    ) % (
        size, size, size, size, figures[0]["family"], frames,
        size, size, "".join(parts), centre, centre,
    )


def animate(user=None, family="hyper", start=None, end=None, step=1, size=200, seconds=4.0):
    """The figures for a tick range, as one animated SVG."""
    data = scrub(user, family=family, start=start, end=end, step=step)
    figures = []
    ticks = []
    model = load_model(user)
    for frame in data["frames"][:24]:
        state = engine.snapshot(user, tick=frame["tick"])
        figures.append(spec(family, 0, state, model))
        ticks.append(frame["tick"])
    return {
        "ok": True,
        "family": family,
        "start": data["start"],
        "end": data["end"],
        "frames": len(figures),
        "ticks": ticks,
        "svg": render_svg_sequence(figures, size=size, seconds=seconds),
        "disclosure": DISCLOSURE,
    }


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
            "tick": int(figure.get("tick") or 0),
            "seed": figure.get("seed", "0"),
            "model": dict(figure.get("model") or {}),
            "gate": figure["gate"],
            "created_at": int(time.time()),
        }
        _save_unlocks(unlocks, user)
    return True, newly, key


def _target(text):
    """Parse a search target into weighted descriptors."""
    lower = str(text or "").lower()
    target = {"family": None, "symmetry": None, "golden": False, "harmonic": None}
    matches = [family for family in FAMILIES if family in lower]
    if matches:
        target["family"] = max(matches, key=len)
    if target["family"] is None:
        for alias, family in FAMILY_ALIASES.items():
            if alias in lower:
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


def open_families(state):
    """Which families this state unlocks."""
    return [name for name in FAMILIES if gate_ok(name, state)]


def load_history(user=None):
    """Recorded engine states, oldest first, capped at MAX_HISTORY."""
    data = _read(_path(user, "geometric_history.json"), {})
    frames = data.get("frames") if isinstance(data.get("frames"), list) else []
    clean = [frame for frame in frames if isinstance(frame, dict) and isinstance(frame.get("tick"), int)]
    return clean[-MAX_HISTORY:]


def record(user, state):
    """Append one engine state to the tick history, replacing a repeated tick."""
    tick = int(state.get("tick") or 0)
    frames = [frame for frame in load_history(user) if frame.get("tick") != tick]
    frames.append({
        "tick": tick,
        "coherence": round(float(state["coherence"]), 4),
        "stability": round(float(state["stability"]), 4),
        "resonance": round(float(state["resonance"]["signal"]), 4),
        "veil": state["veil"]["phase"],
        "energy": state["energy"]["band"],
        "open": open_families(state),
    })
    frames = frames[-MAX_HISTORY:]
    _write(_path(user, "geometric_history.json"), {"frames": frames, "updated_at": int(time.time())})
    return frames


def _clock_tick(user, tick):
    """Whether the clock, not a conversation, produced this tick."""
    try:
        from . import clock
        return clock.is_clock_tick(user, tick)
    except Exception:
        return False


def _frame_state(state):
    return {
        "tick": int(state.get("tick") or 0),
        "coherence": round(float(state["coherence"]), 4),
        "stability": round(float(state["stability"]), 4),
        "resonance": round(float(state["resonance"]["signal"]), 4),
        "veil": state["veil"]["phase"],
        "energy": state["energy"]["band"],
    }


def at(user=None, tick=0, family="polygon", seed=0):
    """The figure at one tick.

    The oscillator phases are recomputed for that tick; the layer amplitudes are
    the current ones, because PHB keeps only the latest layer state. Recorded
    history is the faithful source for a past tick.
    """
    tick = max(0, int(tick))
    state = engine.snapshot(user, tick=tick)
    figure = spec(family, seed, state, load_model(user))
    return {
        "ok": True,
        "tick": tick,
        "family": figure["family"],
        "figure": figure,
        "key": key_for(figure),
        "open": gate_ok(figure["family"], state),
        "state": _frame_state(state),
        "source": "reconstructed",
    }


def timeline(user=None, span=24, step=1):
    """The last ``span`` ticks, oldest first, recorded where possible."""
    span = max(1, min(MAX_FRAMES, int(span)))
    step = max(1, int(step))
    recorded = {frame["tick"]: frame for frame in load_history(user)}
    now = engine.snapshot(user)["tick"]
    frames = []
    for offset in range(span - 1, -1, -1):
        tick = now - offset * step
        if tick < 0:
            continue
        if tick in recorded:
            frame = dict(recorded[tick])
            frame["source"] = "recorded"
            frame["origin"] = "clock" if _clock_tick(user, tick) else "conversation"
        else:
            state = engine.snapshot(user, tick=tick)
            frame = _frame_state(state)
            frame["open"] = open_families(state)
            frame["source"] = "reconstructed"
        frames.append(frame)
    return {
        "ok": True,
        "now": now,
        "span": span,
        "step": step,
        "recorded": len(recorded),
        "frames": frames,
    }


def window(user=None, family="rosette", horizon=MAX_FRAMES):
    """Which ticks in the recent window unlock this family, and when."""
    horizon = max(1, min(MAX_FRAMES, int(horizon)))
    recorded = {frame["tick"]: frame for frame in load_history(user)}
    now = engine.snapshot(user)["tick"]
    start = max(0, now - horizon + 1)
    open_ticks, closed = [], 0
    for tick in range(start, now + 1):
        if tick in recorded:
            is_open = family in recorded[tick].get("open", [])
        else:
            is_open = gate_ok(family, engine.snapshot(user, tick=tick))
        if is_open:
            open_ticks.append(tick)
        else:
            closed += 1
    return {
        "ok": True,
        "family": family,
        "start": start,
        "end": now,
        "open_ticks": open_ticks,
        "open": len(open_ticks),
        "closed": closed,
        "currently_open": now in open_ticks,
        "first_open": open_ticks[0] if open_ticks else None,
        "last_open": open_ticks[-1] if open_ticks else None,
    }


def predict(user=None, family="rosette", horizon=MAX_FRAMES):
    """The next tick at which this family's gate opens.

    The oscillator phases are deterministic, so this is a projection of the
    current layers forward, not a forecast of what the user will do.
    """
    horizon = max(1, min(MAX_FRAMES, int(horizon)))
    now = engine.snapshot(user)["tick"]
    for tick in range(now, now + horizon + 1):
        if gate_ok(family, engine.snapshot(user, tick=tick)):
            return {
                "ok": True,
                "family": family,
                "opens_at": tick,
                "in_ticks": tick - now,
                "currently_open": tick == now,
                "horizon": horizon,
                "basis": "oscillator phases projected forward; layers held at their current values",
            }
    return {
        "ok": True,
        "family": family,
        "opens_at": None,
        "in_ticks": None,
        "currently_open": False,
        "horizon": horizon,
        "basis": "oscillator phases projected forward; layers held at their current values",
    }


def scrub(user=None, family="polygon", start=None, end=None, step=1, seed=0):
    """A bounded run of figure keys across ticks, for stepping through time."""
    now = engine.snapshot(user)["tick"]
    end = now if end is None else max(0, min(now + MAX_FRAMES, int(end)))
    start = max(0, end - 11) if start is None else max(0, min(end, int(start)))
    step = max(1, int(step))
    model = load_model(user)
    frames = []
    for tick in range(start, end + 1, step):
        state = engine.snapshot(user, tick=tick)
        figure = spec(family, seed, state, model)
        frames.append({
            "tick": tick,
            "key": key_for(figure),
            "symmetry": figure["symmetry"],
            "ratio": figure["ratio"],
            "open": gate_ok(figure["family"], state),
        })
        if len(frames) >= MAX_FRAMES:
            break
    return {
        "ok": True,
        "family": family,
        "start": start,
        "end": end,
        "step": step,
        "frames": frames,
    }


def replay(user=None, key=""):
    """Rebuild an unlocked figure at the tick and biases it was recorded with."""
    key = str(key or "").strip()
    unlocks = load_unlocks(user)
    entry = unlocks["shapes"].get(key)
    if not entry:
        return {"ok": False, "error": "unknown key: %s" % (key or "(empty)"), "key": key}
    tick = int(entry.get("tick") or 0)
    state = engine.snapshot(user, tick=tick)
    figure = spec(entry["family"], entry.get("seed", 0), state, entry.get("model") or {})
    rebuilt = key_for(figure)
    return {
        "ok": True,
        "key": key,
        "rebuilt": rebuilt,
        "matches": rebuilt == key,
        "tick": tick,
        "figure": figure,
        "recorded": entry,
    }


def snapshot(user=None, family="polygon", seed=0, state=None):
    """One full geometric packet for the current state."""
    state = state if isinstance(state, dict) else engine.snapshot(user)
    figure = spec(family, seed, state, load_model(user))
    unlocked, newly, key = unlock(figure, state, user)
    model = update_model(figure, user)
    frames = record(user, state)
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
        "tick": int(state.get("tick") or 0),
        "history": len(frames),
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
        "- tick: %d; timeline: %d recorded frames." % (
            packet.get("tick", figure.get("tick", 0)), packet.get("history", 0),
        ),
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


def _int_arg(text, default):
    for token in str(text or "").replace("-", " ").replace("+", " ").split():
        if token.isdigit():
            return int(token)
    return int(default)


def _int_args(text):
    return [int(token) for token in str(text or "").replace("-", " ").split() if token.isdigit()]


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
    if action in ("animate", "animation", "sequence"):
        family = next((name for name in FAMILIES if name in rest), "hyper")
        numbers = _int_args(rest)
        data = animate(
            user,
            family=family,
            start=numbers[0] if len(numbers) > 1 else None,
            end=numbers[-1] if numbers else None,
        )
        return data["svg"]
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
            "- gates: polygon always; cymatic and vortex need energy >= %.2f; rosette needs a "
            "THIN veil; spiral and hyper need resonance >= 0; lattice, helix, and poly need "
            "stability >= 1.0; labyrinth needs coherence >= 0.5." % engine.ENERGY_THRESHOLD,
            "- state-gated unlocking: a figure is recorded only when its gate passes in the "
            "current engine state.",
            "- time-indexed geometry: every tick has a state, and every state has a figure. "
            "`at TICK` builds the figure for that tick, `scrub FAMILY` steps through a range, "
            "`timeline` lists the recent states, `window FAMILY` shows the ticks that unlock "
            "it, and `predict FAMILY` names the next one.",
            "- find searches at most %d figures; adapt moves ratio toward golden and symmetry "
            "toward the energy band; the model records families, symmetry bias, and ratio bias." % MAX_SEARCH,
            "- replay KEY rebuilds a recorded figure at its tick and biases.",
            "- animate FAMILY [start] [end] emits one animated SVG over the tick range: "
            "declarative SMIL, no script, no external references.",
            "- poly projects one of the five Platonic solids, rotated by the tick; labyrinth "
            "generates a maze and draws its shortest path. metrics reports path_length and "
            "shoelace_area of the point sequence: descriptors, not measured areas.",
            "- hyper projects a tesseract through w with the tick as the fourth coordinate; "
            "helix is a double strand and its rungs; vortex is a twisting arm field. They are "
            "symbolic, not plasma physics and not DNA.",
            DISCLOSURE,
        ])
    if action in ("timeline", "history"):
        span = _int_arg(rest, 12)
        data = timeline(user, span=span)
        lines = ["TIMELINE (last %d cycles, now=cycle %d, recorded=%d)" % (
            len(data["frames"]), data["now"], data["recorded"],
        )]
        for frame in data["frames"]:
            origin = frame.get("origin")
            label = frame["source"][:5] + ("/" + origin[:5] if origin else "")
            lines.append("  t=%-4d C=%.3f S=%.3f R=%+.3f veil=%-11s energy=%-5s open=%d %s" % (
                frame["tick"], frame["coherence"], frame["stability"], frame["resonance"],
                frame["veil"], frame["energy"], len(frame["open"]), label,
            ))
        return "\n".join(lines)
    if action == "at":
        tick = _int_arg(rest, 0)
        family = next((name for name in FAMILIES if name in rest), "polygon")
        packet = at(user, tick=tick, family=family)
        return "\n".join([
            "AT TICK %d (%s)" % (packet["tick"], "open" if packet["open"] else "gate closed"),
            "- family: %s; key: %s." % (packet["family"], packet["key"]),
            "- state: C=%.3f S=%.3f R=%+.3f veil=%s energy=%s." % (
                packet["state"]["coherence"], packet["state"]["stability"],
                packet["state"]["resonance"], packet["state"]["veil"], packet["state"]["energy"],
            ),
            "- source: reconstructed from oscillator phases at that tick with the current layers.",
            render_ascii(packet["figure"]),
        ])
    if action == "window":
        family = next((name for name in FAMILIES if name in rest), "rosette")
        data = window(user, family=family)
        return "\n".join([
            "WINDOW %s: %d/%d ticks open (%d..%d)" % (
                family, data["open"], data["open"] + data["closed"], data["start"], data["end"],
            ),
            "- currently open: %s" % ("yes" if data["currently_open"] else "no"),
            "- first open tick: %s; last open tick: %s" % (data["first_open"], data["last_open"]),
            "- open ticks: %s" % (", ".join(str(tick) for tick in data["open_ticks"][:24]) or "none"),
        ])
    if action == "predict":
        family = next((name for name in FAMILIES if name in rest), "rosette")
        data = predict(user, family=family)
        if data["opens_at"] is None:
            return "PREDICT %s: gate does not open within %d ticks." % (family, data["horizon"])
        return "\n".join([
            "PREDICT %s: opens at tick %d (%s)." % (
                family, data["opens_at"],
                "now" if data["currently_open"] else "in %d ticks" % data["in_ticks"],
            ),
            "- basis: " + data["basis"],
        ])
    if action == "scrub":
        family = next((name for name in FAMILIES if name in rest), "polygon")
        numbers = _int_args(rest)
        data = scrub(
            user,
            family=family,
            start=numbers[0] if len(numbers) > 1 else None,
            end=numbers[-1] if numbers else None,
        )
        lines = ["SCRUB %s (%d..%d)" % (family, data["start"], data["end"])]
        for frame in data["frames"]:
            lines.append("  t=%-4d %s %d-fold ratio=%.4f %s" % (
                frame["tick"], frame["key"], frame["symmetry"], frame["ratio"],
                "open" if frame["open"] else "closed",
            ))
        return "\n".join(lines)
    if action == "replay":
        data = replay(user, rest)
        if not data["ok"]:
            return data["error"]
        return "\n".join([
            "REPLAY %s: rebuilt at tick %d; matches=%s." % (
                data["key"], data["tick"], "yes" if data["matches"] else "no",
            ),
            "- family: %s; symmetry %d; ratio %.4f." % (
                data["figure"]["family"], data["figure"]["symmetry"], data["figure"]["ratio"],
            ),
            render_ascii(data["figure"]),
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
        _write(_path(user, "geometric_history.json"), {"frames": [], "updated_at": int(time.time())})
        return "Geometric unlocks cleared."
    return (
        "Unknown geometry command. Use status, show FAMILY, svg FAMILY, find TARGET, "
        "adapt FAMILY, timeline, at TICK, scrub FAMILY, window FAMILY, predict FAMILY, "
        "replay KEY, unlocks, explain, or reset."
    )
