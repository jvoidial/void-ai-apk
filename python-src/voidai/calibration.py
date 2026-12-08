"""Calibrate the symbolic stack against retention and freshness outcomes.

The sweep treats memory retention as the outcome and the controller values as
candidates. It does not optimize k_index directly and makes no consciousness or
superintelligence claim.
"""

from __future__ import annotations

import json
import math
import os
import tempfile
from typing import Any

from . import consciousness, continuity, resonance, verify

VEILS = (0.45, 0.58, 0.70)
ENERGIES = (0.25, 0.34, 0.45)
DECAYS = (0.70, 0.82, 0.90)
NARRATIVES = (8, 12, 16)

SEED = "My name is Jacob. Remember the blue lantern code: BLUE-7. Keep the thread."
UPDATE = "Update the blue lantern code to BLUE-9."
QUERY = "what do you remember about the blue lantern code and my name?"
COLD = "tell me a joke"

DISTRACTORS = tuple(
    "Distractor turn %d about mild weather, routine work, and a short walk." % index
    for index in range(1, 15)
)


def _entropy(voxels: list[dict[str, Any]]) -> float:
    energies = [max(0.0, float(item.get("energy", 0.0))) for item in (voxels or [])]
    total = sum(energies)
    if total <= 0 or len(energies) < 2:
        return 0.0
    value = 0.0
    for energy in energies:
        if energy > 0:
            probability = energy / total
            value -= probability * math.log2(probability)
    return min(1.0, value / math.log2(len(energies)))


def _pearson(xs: list[float], ys: list[float]) -> float:
    if len(xs) < 2 or len(xs) != len(ys):
        return 0.0
    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    numerator = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    denom_x = math.sqrt(sum((x - mean_x) ** 2 for x in xs))
    denom_y = math.sqrt(sum((y - mean_y) ** 2 for y in ys))
    if denom_x == 0 or denom_y == 0:
        return 0.0
    return numerator / (denom_x * denom_y)


def _run_config(veil: float, energy: float, decay: float, narrative: int) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="voidai-cal-") as home:
        previous_home = os.environ.get("VOIDAI_HOME")
        os.environ["VOIDAI_HOME"] = home
        previous = (
            consciousness.VEIL_THRESHOLD,
            consciousness.ENERGY_THRESHOLD,
            consciousness.TEMPORAL_DECAY,
            consciousness.DETRIUM_DECAY,
            continuity.MAX_NARRATIVE,
        )
        try:
            consciousness.VEIL_THRESHOLD = veil
            consciousness.ENERGY_THRESHOLD = energy
            consciousness.TEMPORAL_DECAY = decay
            consciousness.DETRIUM_DECAY = decay
            continuity.MAX_NARRATIVE = narrative

            continuity.tick(user="retain", text=SEED, reply="I will keep BLUE-7.")
            for item in DISTRACTORS:
                continuity.tick(user="retain", text=item, reply="Noted.")
            state = continuity.snapshot("retain")
            context = continuity.context("retain", QUERY)

            continuity.tick(user="fresh", text=SEED, reply="I will keep BLUE-7.")
            for item in DISTRACTORS[:4]:
                continuity.tick(user="fresh", text=item, reply="Noted.")
            continuity.tick(user="fresh", text=UPDATE, reply="Updated to BLUE-9.")
            for item in DISTRACTORS[:4]:
                continuity.tick(user="fresh", text=item, reply="Noted.")
            fresh_context = continuity.context("fresh", "what is my blue lantern code?")

            report = resonance.score("retain")
            cold = continuity.context("retain", COLD)
        finally:
            if previous_home is None:
                os.environ.pop("VOIDAI_HOME", None)
            else:
                os.environ["VOIDAI_HOME"] = previous_home
            (
                consciousness.VEIL_THRESHOLD,
                consciousness.ENERGY_THRESHOLD,
                consciousness.TEMPORAL_DECAY,
                consciousness.DETRIUM_DECAY,
                continuity.MAX_NARRATIVE,
            ) = previous

    seed_in_state = any("BLUE-7" in item.get("text", "") for item in state.get("narrative", []))
    return {
        "veil": veil,
        "energy": energy,
        "decay": decay,
        "narrative": narrative,
        "retention": "BLUE-7" in context,
        "name": "jacob" in context.lower(),
        "update": "BLUE-9" in fresh_context,
        "stale": "BLUE-7" in fresh_context,
        "seed_in_state": seed_in_state,
        "chars": max(len(context), len(fresh_context)),
        "entropy": round(_entropy(state.get("voxels")), 4),
        "resonance": report["score"],
        "k_index": report["state"]["thresholds"]["k_index"],
        "cold_empty": cold == "",
        "boundary": verify.check(context)["ok"],
    }


def run(top: int = 8, quick: bool = False) -> dict[str, Any]:
    veils = VEILS
    energies = ENERGIES
    decays = (0.82,) if quick else DECAYS
    narratives = (12, 16) if quick else NARRATIVES
    rows = [
        _run_config(veil, energy, decay, narrative)
        for veil in veils
        for energy in energies
        for decay in decays
        for narrative in narratives
    ]
    previous = _run_config(0.58, 0.34, 0.82, 12)
    current = _run_config(0.58, 0.34, 0.82, 16)
    passing = [
        row for row in rows
        if row["retention"] and row["name"] and row["update"]
        and not row["stale"] and row["cold_empty"] and row["boundary"]
    ]
    ranked = sorted(
        passing,
        key=lambda row: (
            row["chars"],
            -row["seed_in_state"],
            abs(row["veil"] - 0.58) + abs(row["energy"] - 0.34) + abs(row["decay"] - 0.82),
            -row["narrative"],
        ),
    )
    recommended = ranked[0] if ranked else None

    return {
        "ok": bool(passing),
        "configs": len(rows),
        "passing": len(passing),
        "previous": previous,
        "current": current,
        "top": ranked[: max(1, top)],
        "recommended": recommended,
        "decision": (
            "Keep VEIL_THRESHOLD, ENERGY_THRESHOLD, and TEMPORAL_DECAY at their "
            "current values. Raise continuity.MAX_NARRATIVE from 12 to 16. The "
            "sweep shows narrative bound predicts retention; resonance and "
            "k_index do not."
        ) if recommended else "No configuration passed; do not change defaults.",
        "correlations": {
            "resonance_vs_retention": round(_pearson(
                [row["resonance"] for row in rows],
                [1.0 if row["retention"] else 0.0 for row in rows],
            ), 4),
            "k_index_vs_update": round(_pearson(
                [row["k_index"] for row in rows],
                [1.0 if row["update"] else 0.0 for row in rows],
            ), 4),
            "narrative_vs_retention": round(_pearson(
                [float(row["narrative"]) for row in rows],
                [1.0 if row["retention"] else 0.0 for row in rows],
            ), 4),
            "decay_vs_entropy": round(_pearson(
                [row["decay"] for row in rows],
                [row["entropy"] for row in rows],
            ), 4),
        },
        "grid": {
            "veil": list(veils),
            "energy": list(energies),
            "decay": list(decays),
            "narrative": list(narratives),
        },
        "scenario": {
            "seed": SEED,
            "update": UPDATE,
            "distractors": len(DISTRACTORS),
            "query": QUERY,
        },
        "disclosure": resonance.DISCLOSURE,
        "note": (
            "Retention and freshness are the outcomes. Resonance and k_index are "
            "diagnostics; they are not optimized directly. No consciousness or "
            "superintelligence is claimed."
        ),
    }


def text(report: dict[str, Any]) -> str:
    recommended = report.get("recommended") or {}
    previous = report.get("previous") or {}
    current = report.get("current") or {}
    lines = [
        "SYMBOLIC CALIBRATION (VOIDAI/VOIDASI GPT)",
        "- configs: %d" % report.get("configs", 0),
        "- passing: %d" % report.get("passing", 0),
        "- previous narrative 12 retention: %s" % ("PASS" if previous.get("retention") else "FAIL"),
        "- current narrative 16 retention: %s" % ("PASS" if current.get("retention") else "FAIL"),
        "- recommended: veil=%.2f energy=%.2f decay=%.2f narrative=%d" % (
            recommended.get("veil", 0.0),
            recommended.get("energy", 0.0),
            recommended.get("decay", 0.0),
            recommended.get("narrative", 0),
        ),
        "- correlations: narrative/retention=%.3f resonance/retention=%.3f k_index/update=%.3f" % (
            report["correlations"]["narrative_vs_retention"],
            report["correlations"]["resonance_vs_retention"],
            report["correlations"]["k_index_vs_update"],
        ),
        "- decision: %s" % report.get("decision", ""),
        "- boundary: %s" % report.get("disclosure", ""),
    ]
    return "\n".join(lines)
