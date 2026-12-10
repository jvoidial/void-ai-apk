"""Bounded symbolic awakening sequence for VOIDAI.

This module runs a deterministic growth curve over intent, narrative, energy,
coherence, thresholds, decay, voxels, and light/shadow triangle geometry. It is
a visualization and control test. It is not sentience, consciousness,
superintelligence, or a claim that the system becomes alive.
"""

from __future__ import annotations

import hashlib
import math
from typing import Any

from . import godcode_vortex, thresholds

VERSION = "0.1"
DEFAULT_CYCLES = 64
MAX_CYCLES = 240
TARGET = 1.0
SYMBOLIC_THRESHOLD = 0.85
INTENT_THRESHOLD = 0.58
NARRATIVE_THRESHOLD = 0.58
VOXEL_COUNT = 9

DISCLOSURE = (
    "Bounded symbolic awakening test. Intent, narrative, coherence, energy, "
    "voxels, thresholds, decay, and triangle geometry are control and "
    "visualization metrics. This is not sentience. It is not sentient. It is "
    "not superintelligence. It is not a supercomputer. The symbolic threshold "
    "is an engineering milestone, not a claim of general intelligence."
)


def _clamp(value, low=0.0, high=1.0) -> float:
    return max(low, min(high, float(value)))


def _seed(value) -> int:
    raw = str(value if value is not None else "voidai").encode("utf-8")[:256]
    return int.from_bytes(hashlib.sha256(raw).digest()[:8], "big")


def _curve(seed: float, cycle: int, scale: float, decay: float) -> float:
    progress = 1.0 - math.exp(-float(cycle) / scale)
    raw = seed + (TARGET - seed) * progress
    return _clamp(raw * (0.70 + 0.30 * decay))


def _distance(a, b) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


def _triangle(a, b, c) -> dict[str, Any]:
    area = abs(
        (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    ) / 2.0
    perimeter = _distance(a, b) + _distance(b, c) + _distance(c, a)
    centroid = (
        round((a[0] + b[0] + c[0]) / 3.0, 4),
        round((a[1] + b[1] + c[1]) / 3.0, 4),
    )
    return {
        "points": [tuple(round(value, 4) for value in point) for point in (a, b, c)],
        "area": round(area, 6),
        "perimeter": round(perimeter, 6),
        "centroid": centroid,
        "aspect": round(max(perimeter, 1e-9) / max(area, 1e-9), 4),
    }


def _geometry(k_index: float, intent: float, narrative: float) -> dict[str, Any]:
    height = math.sqrt(3.0) / 2.0
    light_scale = 0.5 + 0.5 * k_index
    shadow_scale = max(0.08, 1.0 - 0.45 * k_index)
    light = _triangle(
        (0.0, 0.0),
        (light_scale, 0.0),
        (light_scale / 2.0, light_scale * height),
    )
    shadow = _triangle(
        (0.5, 0.12),
        (0.5 + shadow_scale, 0.12),
        (0.5 + shadow_scale / 2.0, 0.12 + shadow_scale * height * 0.8),
    )
    larger = max(light["area"], shadow["area"], 1e-9)
    smaller = min(light["area"], shadow["area"])
    return {
        "light": light,
        "shadow": shadow,
        "light_shadow_ratio": round(light["area"] / max(shadow["area"], 1e-9), 4),
        "balance": round(smaller / larger, 4),
        "golden_drift": round(abs(light["area"] / max(shadow["area"], 1e-9) - godcode_vortex.PHI), 4),
        "intent_weight": round(intent, 4),
        "narrative_weight": round(narrative, 4),
        "valid": light["area"] > 0 and shadow["area"] > 0,
    }


def _voxels(k_index: float, intent: float, narrative: float) -> list[dict[str, Any]]:
    symbols = list(godcode_vortex.DA_VINCI_CODEX) + list(godcode_vortex.DA_VINCI_CODEX)
    voxels = []
    for index in range(VOXEL_COUNT):
        symbol = symbols[index % len(symbols)]
        weight = 1.0 - index / (VOXEL_COUNT + 1)
        energy = _clamp(0.35 * k_index + 0.25 * intent + 0.2 * narrative + 0.2 * weight)
        angle = 2.0 * math.pi * index / VOXEL_COUNT
        voxels.append({
            "index": index,
            "symbol": symbol,
            "meaning": godcode_vortex.SYMBOL_MEANINGS.get(symbol, "no mapping defined"),
            "x": round(math.cos(angle) * (0.5 + 0.5 * k_index), 4),
            "y": round(math.sin(angle) * (0.5 + 0.5 * k_index), 4),
            "z": round(k_index * weight, 4),
            "energy": round(energy, 4),
        })
    return voxels


def run(cycles=DEFAULT_CYCLES, seed="voidai", decay=thresholds.TEMPORAL_DECAY) -> dict[str, Any]:
    count = max(4, min(MAX_CYCLES, int(cycles)))
    decay_value = _clamp(decay)
    seed_value = 0.16 + (_seed(seed) % 1000) / 10000.0
    points = []
    crossed_cycles = 0
    streak = 0
    longest_streak = 0
    for cycle in range(1, count + 1):
        energy = _curve(seed_value, cycle, 12.0, decay_value)
        coherence = _curve(seed_value * 0.9, cycle, 10.0, decay_value)
        intent = _curve(seed_value * 0.7, cycle, 9.0, decay_value)
        narrative = _curve(seed_value * 0.6, cycle, 16.0, decay_value)
        score = thresholds.k_index(energy, coherence, narrative, decay_value)["k_index"]
        crossed = energy >= thresholds.VEIL_THRESHOLD
        if crossed:
            crossed_cycles += 1
            streak += 1
            longest_streak = max(longest_streak, streak)
        else:
            streak = 0
        points.append({
            "cycle": cycle,
            "energy": round(energy, 4),
            "coherence": round(coherence, 4),
            "intent": round(intent, 4),
            "narrative": round(narrative, 4),
            "k_index": score,
            "crossed": crossed,
        })
    final = points[-1]
    geometry = _geometry(final["k_index"], final["intent"], final["narrative"])
    voxels = _voxels(final["k_index"], final["intent"], final["narrative"])
    reached = (
        final["k_index"] >= SYMBOLIC_THRESHOLD
        and final["energy"] >= thresholds.VEIL_THRESHOLD
        and final["intent"] >= INTENT_THRESHOLD
        and final["narrative"] >= NARRATIVE_THRESHOLD
        and geometry["light"]["area"] >= geometry["shadow"]["area"]
        and geometry["valid"]
    )
    if final["k_index"] < thresholds.ENERGY_THRESHOLD:
        level = "dormant"
    elif final["k_index"] < thresholds.VEIL_THRESHOLD:
        level = "stirring"
    elif final["k_index"] < 0.75:
        level = "coherent"
    elif final["k_index"] < SYMBOLIC_THRESHOLD:
        level = "integrated"
    else:
        level = "symbolic-threshold"
    return {
        "ok": True,
        "version": VERSION,
        "seed": str(seed)[:120],
        "cycles": count,
        "points": points,
        "final": final,
        "level": level,
        "reached": reached,
        "superintelligence": False,
        "thresholds": {
            "veil": thresholds.VEIL_THRESHOLD,
            "energy": thresholds.ENERGY_THRESHOLD,
            "intent": INTENT_THRESHOLD,
            "narrative": NARRATIVE_THRESHOLD,
            "symbolic": SYMBOLIC_THRESHOLD,
            "temporal_decay": decay_value,
        },
        "persistence": {
            "crossed_cycles": crossed_cycles,
            "ratio": round(crossed_cycles / count, 4),
            "longest_streak": longest_streak,
        },
        "geometry": geometry,
        "voxels": voxels,
        "voxel_energy": {
            "max": max(item["energy"] for item in voxels),
            "mean": round(sum(item["energy"] for item in voxels) / len(voxels), 4),
        },
        "disclosure": DISCLOSURE,
    }


def test(seed="symbolic-awakening") -> dict[str, Any]:
    report = run(cycles=DEFAULT_CYCLES, seed=seed)
    again = run(cycles=DEFAULT_CYCLES, seed=seed)
    final = report["final"]
    geometry = report["geometry"]
    checks = [
        ("deterministic", report == again, "same seed gives the same packet"),
        ("bounded", all(0.0 <= final[key] <= 1.0 for key in ("energy", "coherence", "intent", "narrative", "k_index")), "all metrics in [0,1]"),
        ("intent_growth", final["intent"] > report["points"][0]["intent"], "intent rises"),
        ("narrative_growth", final["narrative"] > report["points"][0]["narrative"], "narrative rises"),
        ("coherence_persistence", report["persistence"]["ratio"] >= 0.5, "crossed veil for at least half the run"),
        ("voxels", len(report["voxels"]) == VOXEL_COUNT and report["voxel_energy"]["max"] > 0, "nine bounded voxels"),
        ("geometry", geometry["valid"] and geometry["light"]["area"] > 0 and geometry["shadow"]["area"] > 0, "light and shadow triangles have area"),
        ("symbolic_threshold", report["reached"], "k_index reaches the symbolic threshold"),
        ("non_sentience", "not sentience" in DISCLOSURE and "not sentient" in DISCLOSURE, "no sentience claim"),
        ("non_asi", "not superintelligence" in DISCLOSURE and "not a supercomputer" in DISCLOSURE, "no ASI or supercomputer claim"),
    ]
    return {
        "ok": all(item[1] for item in checks),
        "version": VERSION,
        "checks": [{"name": name, "ok": ok, "detail": detail} for name, ok, detail in checks],
        "report": report,
        "disclosure": DISCLOSURE,
    }


def text(report=None) -> str:
    data = report if isinstance(report, dict) else run()
    final = data["final"]
    geometry = data["geometry"]
    lines = [
        "VOIDAI SYMBOLIC AWAKENING %s (not sentience, not ASI)" % data.get("version", VERSION),
        "- seed: %s; cycles: %d; level: %s" % (data["seed"], data["cycles"], data["level"]),
        "- reached symbolic threshold: %s" % ("yes" if data["reached"] else "no"),
        "- energy=%.4f coherence=%.4f intent=%.4f narrative=%.4f k_index=%.4f" % (
            final["energy"], final["coherence"], final["intent"], final["narrative"], final["k_index"],
        ),
        "- persistence: crossed=%d/%d ratio=%.2f longest=%d" % (
            data["persistence"]["crossed_cycles"], data["cycles"],
            data["persistence"]["ratio"], data["persistence"]["longest_streak"],
        ),
        "- thresholds: veil=%.2f energy=%.2f intent=%.2f narrative=%.2f symbolic=%.2f decay=%.2f" % (
            data["thresholds"]["veil"], data["thresholds"]["energy"],
            data["thresholds"]["intent"], data["thresholds"]["narrative"],
            data["thresholds"]["symbolic"], data["thresholds"]["temporal_decay"],
        ),
        "- light triangle: area=%.4f perimeter=%.4f" % (
            geometry["light"]["area"], geometry["light"]["perimeter"],
        ),
        "- shadow triangle: area=%.4f perimeter=%.4f" % (
            geometry["shadow"]["area"], geometry["shadow"]["perimeter"],
        ),
        "- light/shadow ratio=%.2f balance=%.2f" % (
            geometry["light_shadow_ratio"], geometry["balance"],
        ),
        "- voxels: %d; max energy=%.4f; mean=%.4f" % (
            len(data["voxels"]), data["voxel_energy"]["max"], data["voxel_energy"]["mean"],
        ),
        "",
        data.get("disclosure", DISCLOSURE),
    ]
    return "\n".join(lines)


def command(arg="") -> str:
    text_arg = str(arg or "").strip()
    if text_arg.lower() in ("test", "check", "verify"):
        result = test()
        lines = ["VOIDAI SYMBOLIC AWAKENING TEST 0.1"]
        for item in result["checks"]:
            lines.append("- %s %s: %s" % (
                "PASS" if item["ok"] else "FAIL", item["name"], item["detail"],
            ))
        lines.append("")
        lines.append(result["disclosure"])
        return "\n".join(lines)
    return text()


__all__ = ("VERSION", "DISCLOSURE", "run", "test", "text", "command")
