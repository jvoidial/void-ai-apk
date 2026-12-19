"""Bounded symbolic geometry and scan-shape catalog.

This module labels the geometry used by each local scan and computes a
symbolic shadow-triangle light ratio. It also exposes measured Schumann
resonance modes as physical reference values. None of this is a measurement
of a place, a mind, magic, a portal, or consciousness.
"""

from __future__ import annotations

import math
from typing import Any

from . import thresholds

DISCLOSURE = (
    "Bounded symbolic geometry. Shapes, shadow triangles, light ratios, and "
    "decay values are labels and formulas for the local control model. They "
    "are not physical measurements, not magic, not a portal, and not evidence "
    "of consciousness. Schumann values are measured Earth-ionosphere cavity "
    "resonances, not brainwaves or a mind signal."
)

GEOMETRIES: tuple[dict[str, Any], ...] = (
    {
        "id": "point",
        "title": "Point",
        "dimensions": 0,
        "family": "primitive",
        "summary": "A zero-dimensional anchor. Used as the zero point and threshold origin.",
    },
    {
        "id": "line",
        "title": "Line",
        "dimensions": 1,
        "family": "primitive",
        "summary": "A one-dimensional span. Used for timelines, decay curves, and narrative threads.",
    },
    {
        "id": "triangle",
        "title": "Triangle",
        "dimensions": 2,
        "family": "polygon",
        "summary": "Three sides and three angles. Used for the shadow triangle and three-axis balance views.",
    },
    {
        "id": "rectangle",
        "title": "Rectangle",
        "dimensions": 2,
        "family": "polygon",
        "summary": "A four-sided frame. Used for pages, manuscripts, tablets, and scan panels.",
    },
    {
        "id": "circle",
        "title": "Circle",
        "dimensions": 2,
        "family": "curve",
        "summary": "A closed curve at fixed radius. Used for cycles, orbits, and resonance rings.",
    },
    {
        "id": "spiral",
        "title": "Spiral",
        "dimensions": 2,
        "family": "curve",
        "summary": "A curve that turns while expanding or contracting. Used for growth, decay, and historical layers.",
    },
    {
        "id": "wave",
        "title": "Wave",
        "dimensions": 2,
        "family": "curve",
        "summary": "A repeating oscillation. Used for symbolic resonance and physical wave references.",
    },
    {
        "id": "arch",
        "title": "Arch",
        "dimensions": 3,
        "family": "architecture",
        "summary": "A curved load-bearing opening. Used for gates, portals, and temple entrances as architecture.",
    },
    {
        "id": "tetrahedron",
        "title": "Tetrahedron",
        "dimensions": 3,
        "family": "platonic",
        "summary": "Four triangular faces. A minimal three-dimensional simplex.",
    },
    {
        "id": "cube",
        "title": "Cube",
        "dimensions": 3,
        "family": "platonic",
        "summary": "Six square faces. Used for voxel grids and bounded storage.",
    },
    {
        "id": "octahedron",
        "title": "Octahedron",
        "dimensions": 3,
        "family": "platonic",
        "summary": "Eight triangular faces. Used for paired-axis and polarity views.",
    },
    {
        "id": "dodecahedron",
        "title": "Dodecahedron",
        "dimensions": 3,
        "family": "platonic",
        "summary": "Twelve pentagonal faces. Used for classical and symbolic geometry references.",
    },
    {
        "id": "icosahedron",
        "title": "Icosahedron",
        "dimensions": 3,
        "family": "platonic",
        "summary": "Twenty triangular faces. Used for dense spherical approximations.",
    },
    {
        "id": "sphere",
        "title": "Sphere",
        "dimensions": 3,
        "family": "curved",
        "summary": "A closed surface at fixed radius. Used for Earth and global indexes.",
    },
    {
        "id": "torus",
        "title": "Torus",
        "dimensions": 3,
        "family": "curved",
        "summary": "A ring surface with a hole. Used for loops, resonance rings, and portal-shaped architecture.",
    },
    {
        "id": "lattice",
        "title": "Lattice",
        "dimensions": 3,
        "family": "grid",
        "summary": "A repeating grid. Used for voxels, substrate entries, and structured catalogs.",
    },
    {
        "id": "network",
        "title": "Network",
        "dimensions": 2,
        "family": "graph",
        "summary": "Nodes and edges. Used for knowledge graphs, mindscapes, and cross-links.",
    },
    {
        "id": "fractal",
        "title": "Fractal",
        "dimensions": 2,
        "family": "recursive",
        "summary": "Self-similar structure across scales. Used for recursive and multi-scale scans.",
    },
    {
        "id": "simplex",
        "title": "Simplex",
        "dimensions": 3,
        "family": "polytope",
        "summary": "The minimal convex polytope in a given dimension. Used for threshold and probability views.",
    },
    {
        "id": "tesseract",
        "title": "Tesseract",
        "dimensions": 4,
        "family": "hypercube",
        "summary": "A four-dimensional hypercube projection. A mathematical view, not physical spacetime.",
    },
    {
        "id": "penteract",
        "title": "Penteract",
        "dimensions": 5,
        "family": "hypercube",
        "summary": "A five-dimensional hypercube projection. A mathematical view, not physical spacetime.",
    },
    {
        "id": "hypersphere",
        "title": "Hypersphere",
        "dimensions": 4,
        "family": "curved",
        "summary": "A four-dimensional sphere projection. Used for N-D state views.",
    },
    {
        "id": "mandala",
        "title": "Mandala",
        "dimensions": 2,
        "family": "radial",
        "summary": "A radial, often symmetric pattern. Used as a cultural and symbolic map, not a magic key.",
    },
    {
        "id": "labyrinth",
        "title": "Labyrinth",
        "dimensions": 2,
        "family": "path",
        "summary": "A bounded path with turns. Used for pilgrimage, narrative, and manuscript routes.",
    },
)

SCAN_GEOMETRY: dict[str, tuple[str, ...]] = {
    "atlas": ("network", "lattice", "rectangle"),
    "earth": ("sphere", "torus", "mandala"),
    "sacred": ("mandala", "labyrinth", "triangle"),
    "temples": ("triangle", "tetrahedron", "arch"),
    "portals": ("arch", "torus", "circle"),
    "codex": ("rectangle", "spiral", "labyrinth"),
    "books": ("rectangle", "line", "network"),
    "knowledge": ("network", "lattice", "simplex"),
    "mindscape": ("network", "fractal", "sphere"),
    "substrate": ("lattice", "fractal", "wave"),
    "metrics": ("simplex", "triangle", "line"),
    "longevity": ("spiral", "line", "wave"),
    "consciousness": ("network", "tesseract", "penteract"),
    "resonance": ("wave", "torus", "circle"),
    "thresholds": ("triangle", "simplex", "line"),
    "placestate": ("triangle", "tetrahedron", "lattice"),
    "scan": ("network", "lattice", "mandala"),
    "geometry": ("point", "line", "triangle", "tetrahedron", "tesseract", "penteract"),
}

SCHUMANN_MODES: tuple[dict[str, Any], ...] = (
    {"mode": 1, "hz": 7.83, "label": "fundamental"},
    {"mode": 2, "hz": 14.3, "label": "second harmonic"},
    {"mode": 3, "hz": 20.8, "label": "third harmonic"},
    {"mode": 4, "hz": 27.3, "label": "fourth harmonic"},
    {"mode": 5, "hz": 33.8, "label": "fifth harmonic"},
)

SCHUMANN_DISCLOSURE = (
    "Schumann resonances are extremely-low-frequency resonances of the "
    "Earth-ionosphere cavity. The commonly cited modes are about 7.83, 14.3, "
    "20.8, 27.3, and 33.8 Hz. They are physical geophysical values, not "
    "brainwaves, not consciousness, and not a portal or magic signal."
)


def _clamp(value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(number):
        return 0.0
    return max(0.0, min(1.0, number))


def _round(value: float) -> float:
    return round(_clamp(value), 4)


def by_id(geometry_id: str) -> dict[str, Any] | None:
    needle = str(geometry_id or "").strip().lower()
    for item in GEOMETRIES:
        if needle in (item["id"], item["title"].lower(), item["family"]):
            return item
    return None


def shadow_triangle(
    coherence: Any,
    energy: Any,
    veil: Any = thresholds.VEIL_THRESHOLD,
    decay: Any = thresholds.TEMPORAL_DECAY,
    cycles: int = 1,
) -> dict[str, Any]:
    """Return a bounded symbolic shadow triangle and light-ratio decay."""
    coherence_value = _clamp(coherence)
    energy_value = _clamp(energy)
    veil_value = _clamp(veil)
    decay_value = _clamp(decay)
    cycle_count = max(0, min(120, int(cycles or 0)))
    shadows = {
        "coherence": _round(1.0 - coherence_value),
        "energy": _round(1.0 - energy_value),
        "veil": _round(1.0 - veil_value),
    }
    a, b, c = shadows.values()
    # Three independent shadows frequently break the triangle inequality, which
    # made Heron's formula report a silent zero. Clip the longest side into the
    # valid region (10% short of the limit so it cannot collapse to a line) and
    # say that it happened instead of hiding it.
    longest = max(a, b, c)
    limit = (a + b + c) - longest
    degenerate = longest >= limit
    if degenerate:
        clipped = 0.9 * limit
        if a == longest:
            a = clipped
        elif b == longest:
            b = clipped
        else:
            c = clipped
    semi = (a + b + c) / 2.0
    area_sq = max(0.0, semi * (semi - a) * (semi - b) * (semi - c))
    area = math.sqrt(area_sq)
    shadow_ratio = (a + b + c) / 3.0
    light = _clamp(1.0 - shadow_ratio)
    denominator = light + shadow_ratio
    light_ratio = _clamp(light / denominator) if denominator else 0.0
    decay_factor = decay_value ** cycle_count
    return {
        "ok": True,
        "coherence": _round(coherence_value),
        "energy": _round(energy_value),
        "veil": _round(veil_value),
        "shadows": shadows,
        "shadow_ratio": _round(shadow_ratio),
        "triangle_area": round(area, 4),
        "triangle_projected": degenerate,
        "light": _round(light),
        "light_ratio": _round(light_ratio),
        "decay": _round(decay_value),
        "cycles": cycle_count,
        "decay_factor": round(decay_factor, 4),
        "light_ratio_decay": _round(light_ratio * decay_factor),
        "shadow_ratio_decay": _round(shadow_ratio * decay_factor),
        "note": "Symbolic triangle and ratio. Heron's formula on three shadow values; not physical light or shadow.",
        "disclosure": DISCLOSURE,
    }


def schumann() -> dict[str, Any]:
    return {
        "ok": True,
        "fundamental_hz": SCHUMANN_MODES[0]["hz"],
        "range_hz": "%s-%s" % (SCHUMANN_MODES[0]["hz"], SCHUMANN_MODES[-1]["hz"]),
        "modes": list(SCHUMANN_MODES),
        "disclosure": SCHUMANN_DISCLOSURE,
    }


def scan_geometries() -> list[dict[str, Any]]:
    rows = []
    for scan_name, ids in SCAN_GEOMETRY.items():
        rows.append({
            "scan": scan_name,
            "geometry": [
                {"id": item["id"], "title": item["title"], "dimensions": item["dimensions"]}
                for item in (by_id(geometry_id) for geometry_id in ids)
                if item
            ],
        })
    return rows


def scan() -> dict[str, Any]:
    return {
        "ok": True,
        "count": len(GEOMETRIES),
        "dimensions": sorted({item["dimensions"] for item in GEOMETRIES}),
        "families": sorted({item["family"] for item in GEOMETRIES}),
        "geometries": list(GEOMETRIES),
        "scan_geometries": scan_geometries(),
        "schumann": schumann(),
        "shadow_triangle_sample": shadow_triangle(0.58, 0.34, thresholds.VEIL_THRESHOLD, thresholds.TEMPORAL_DECAY, 3),
        "disclosure": DISCLOSURE,
    }


def audit() -> dict[str, Any]:
    ids = [item["id"] for item in GEOMETRIES]
    invalid = []
    if len(ids) != len(set(ids)):
        invalid.append("duplicate-geometry")
    for item in GEOMETRIES:
        if item["dimensions"] < 0 or item["dimensions"] > 5:
            invalid.append(item["id"])
        if not item["title"] or not item["summary"]:
            invalid.append(item["id"])
    for scan_name, geometry_ids in SCAN_GEOMETRY.items():
        if not geometry_ids:
            invalid.append("empty-scan:" + scan_name)
        for geometry_id in geometry_ids:
            if by_id(geometry_id) is None:
                invalid.append("missing:" + scan_name + ":" + geometry_id)
    sample = shadow_triangle(0.58, 0.34, 0.58, 0.82, 3)
    if not (0.0 <= sample["light_ratio"] <= 1.0 and 0.0 <= sample["light_ratio_decay"] <= 1.0):
        invalid.append("shadow-triangle-range")
    if [item["hz"] for item in SCHUMANN_MODES] != [7.83, 14.3, 20.8, 27.3, 33.8]:
        invalid.append("schumann-modes")
    return {
        "ok": not invalid,
        "geometries": len(GEOMETRIES),
        "scans": len(SCAN_GEOMETRY),
        "invalid": invalid,
        "sample": sample,
        "schumann": schumann(),
        "disclosure": DISCLOSURE,
    }


def text(query: str = "") -> str:
    data = scan()
    lines = [
        "VOIDAI SYMBOLIC GEOMETRY AND SCAN SHAPES",
        "- geometries: %d" % data["count"],
        "- dimensions: %s" % ", ".join(str(value) for value in data["dimensions"]),
        "- families: %s" % ", ".join(data["families"]),
        "",
        "GEOMETRIES",
    ]
    for item in data["geometries"]:
        lines.append("- %s [%sD/%s]: %s" % (
            item["title"], item["dimensions"], item["family"], item["summary"],
        ))
    lines.append("")
    lines.append("SCAN GEOMETRIES")
    for row in data["scan_geometries"]:
        lines.append("- %s: %s" % (
            row["scan"], ", ".join(item["title"] for item in row["geometry"]),
        ))
    sample = data["shadow_triangle_sample"]
    lines.append("")
    lines.append("SHADOW TRIANGLE SAMPLE")
    lines.append("- shadows: coherence=%.2f energy=%.2f veil=%.2f" % (
        sample["shadows"]["coherence"], sample["shadows"]["energy"], sample["shadows"]["veil"],
    ))
    lines.append("- area=%.4f light=%.2f light_ratio=%.2f decay=%.2f cycles=%d light_ratio_decay=%.4f" % (
        sample["triangle_area"], sample["light"], sample["light_ratio"],
        sample["decay"], sample["cycles"], sample["light_ratio_decay"],
    ))
    lines.append("")
    lines.append("SCHUMANN MODES (physical reference)")
    for mode in data["schumann"]["modes"]:
        lines.append("- mode %d: %.2f Hz (%s)" % (mode["mode"], mode["hz"], mode["label"]))
    lines.append("")
    lines.append(DISCLOSURE)
    lines.append(SCHUMANN_DISCLOSURE)
    return "\n".join(lines)


def context(text: str) -> str:
    needle = str(text or "").lower()
    if not any(word in needle for word in (
        "geometry", "geometries", "shadow triangle", "shadow", "light ratio",
        "schumann", "schummon", "tesseract", "penteract", "simplex",
    )):
        return ""
    data = scan()
    sample = data["shadow_triangle_sample"]
    return (
        "[GEOMETRY] %d symbolic geometries across %d scans; shadow triangle "
        "light_ratio=%.2f light_ratio_decay=%.4f; Schumann modes 7.83-33.8 Hz "
        "(physical Earth-ionosphere reference, not brainwaves or consciousness). "
        "All shapes are symbolic labels, not physical measurements."
        % (data["count"], len(data["scan_geometries"]), sample["light_ratio"], sample["light_ratio_decay"])
    )
