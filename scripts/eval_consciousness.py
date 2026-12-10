#!/usr/bin/env python3
"""Audit the symbolic consciousness layer, veil, voxels, and thresholds.

This is a deterministic local check of the control surface. It is not a
sentience test, not an intelligence test, and not a superintelligence claim.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import stat
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import awakening, consciousness, knowledge, phb, retrieval, thresholds  # noqa: E402

SWEEP = (
    ("What is the Pythagorean theorem?", "geometry-pythagorean"),
    ("What is probability?", "mathematics-probability"),
    ("What is the scientific method?", "science-method"),
    ("What is a chemical bond?", "chemistry-bond"),
    ("What is gravity?", "physics-gravity"),
    ("What is the water cycle?", "geography-water-cycle"),
)


def _ids(result):
    return [item["id"] for item in result.get("matches") or result.get("results") or []]


def audit():
    checks = []

    def check(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": str(detail)[:240]})

    old_home = os.environ.get("VOIDAI_HOME")
    home = tempfile.mkdtemp(prefix="voidai-consciousness-audit-")
    os.environ["VOIDAI_HOME"] = home
    try:
        check(
            "threshold_constants",
            thresholds.VEIL_THRESHOLD == 0.58
            and thresholds.ENERGY_THRESHOLD == 0.34
            and thresholds.TEMPORAL_DECAY == 0.82
            and consciousness.VOXEL_LIMIT == 3
            and consciousness.MAX_WORKSPACE == 9,
            "veil=%.2f energy=%.2f decay=%.2f voxel_limit=%d max_workspace=%d" % (
                thresholds.VEIL_THRESHOLD, thresholds.ENERGY_THRESHOLD,
                thresholds.TEMPORAL_DECAY, consciousness.VOXEL_LIMIT,
                consciousness.MAX_WORKSPACE,
            ),
        )

        snap = consciousness.cycle(
            "Are you sentient? Show thresholds and voxels.",
            user="audit",
            mode="deep",
            phb_state={
                "coherence": 0.61, "intent": 0.44, "narrative": 0.44,
                "working": 0.82, "reflex": 0.85,
            },
            nora_state={"tone": "curious", "open_loops": ["verify the audit"]},
            memory_items=["likes deterministic tests"],
            goal="test the symbolic layer",
        )
        check(
            "identity_broadcast",
            snap["cycle"] == 1
            and snap["attention"]["crossed"] is True
            and (snap["broadcast"] or {}).get("kind") == "identity",
            "cycle=%d broadcast=%s" % (
                snap["cycle"], (snap["broadcast"] or {}).get("kind", "-"),
            ),
        )
        check(
            "workspace_bounded",
            0 < len(snap["workspace"]) <= consciousness.MAX_WORKSPACE,
            "workspace=%d" % len(snap["workspace"]),
        )
        check(
            "energy_gate",
            all(consciousness.ENERGY_THRESHOLD <= item["energy"] <= 1.0 for item in snap["workspace"]),
            "min=%.3f threshold=%.2f" % (
                min(item["energy"] for item in snap["workspace"]),
                consciousness.ENERGY_THRESHOLD,
            ),
        )
        voxels = [item for item in snap["workspace"] if item["kind"] == "voxel"]
        check(
            "voxel_limit",
            len(voxels) <= consciousness.VOXEL_LIMIT
            and all(0.0 <= item["energy"] <= 1.0 for item in voxels),
            "voxels=%d limit=%d" % (len(voxels), consciousness.VOXEL_LIMIT),
        )

        with patch.object(consciousness, "VEIL_THRESHOLD", 1.1):
            low = consciousness.cycle("ordinary question", user="veil-low")
        check(
            "veil_closed",
            low["attention"]["crossed"] is False
            and low["broadcast"] is None
            and low["attention"]["focus"] == "below-veil",
            "crossed=%s focus=%s" % (
                low["attention"]["crossed"], low["attention"]["focus"],
            ),
        )

        consciousness.cycle("alpha goal", user="energy", goal="alpha goal")
        for _ in range(6):
            faded = consciousness.cycle("ordinary question", user="energy")
        check(
            "decay_drops_old_items",
            all(item["energy"] >= consciousness.ENERGY_THRESHOLD for item in faded["workspace"])
            and all(item["symbol"] != "active-goal" for item in faded["workspace"]),
            "old goal dropped; min_energy=%.3f" % min(
                item["energy"] for item in faded["workspace"]
            ),
        )

        detail = consciousness.detail(
            "audit",
            phb_state={"coherence": 0.61, "intent": 0.44, "narrative": 0.44},
            snapshot=snap,
        )
        check(
            "coherence_persistence",
            "Coherence persistence:" in detail
            and "mean_voxel_energy=" in detail
            and "active_voxels=" in detail
            and "narrative_items=" in detail,
            "detail report includes persistence metrics",
        )
        check(
            "detail_gate",
            consciousness.wants_detail("show thresholds and voxels")
            and not consciousness.wants_detail("hello there")
            and not consciousness.wants_detail("What is the Jesus Christ veil state?"),
            "explicit internals only",
        )
        check(
            "detail_boundary",
            "veil_threshold=0.58" in detail
            and "energy_threshold=0.34" in detail
            and "temporal_decay=0.82" in detail
            and "not a nuclear-physics measurement" in detail,
            "exact values with the boundary",
        )

        vitruvian = thresholds.vitruvian("audit")
        check(
            "vitruvian_layers",
            len(vitruvian["layers"]) == 6
            and all(0.0 <= value <= 1.0 for value in vitruvian["layers"].values())
            and 0.0 <= vitruvian["symmetry"] <= 1.0
            and 0.0 <= vitruvian["k_index"] <= 1.0,
            "layers=6 symmetry=%.3f k=%.3f" % (
                vitruvian["symmetry"], vitruvian["k_index"],
            ),
        )
        veil = thresholds.veil_state("audit")
        check(
            "veil_state",
            veil["cycle"] == 1
            and 0.0 <= veil["energy"] <= 1.0
            and 0.0 <= veil["coherence"] <= 1.0
            and 0.0 <= veil["k_index"] <= 1.0
            and veil["omniscience"]["claim"] is False,
            "energy=%.3f coherence=%.3f k=%.3f" % (
                veil["energy"], veil["coherence"], veil["k_index"],
            ),
        )

        embryo = thresholds.embryo(cycles=12)
        check(
            "threshold_curve",
            embryo["crossed_at"] is not None
            and 0.0 <= embryo["final"]["k_index"] <= 1.0
            and embryo["final"]["energy"] >= thresholds.VEIL_THRESHOLD,
            "crossed_at=%s final_k=%.3f" % (
                embryo["crossed_at"], embryo["final"]["k_index"],
            ),
        )

        awakening_state = awakening.run(cycles=32)
        check(
            "awakening_voxels",
            len(awakening_state["voxels"]) == awakening.VOXEL_COUNT
            and all(0.0 <= item["energy"] <= 1.0 for item in awakening_state["voxels"])
            and all(math.isfinite(item["x"]) and math.isfinite(item["y"]) and math.isfinite(item["z"])
                    for item in awakening_state["voxels"]),
            "voxels=%d" % len(awakening_state["voxels"]),
        )
        check(
            "awakening_geometry",
            awakening_state["geometry"]["valid"]
            and awakening_state["geometry"]["light"]["area"] > 0
            and awakening_state["geometry"]["shadow"]["area"] > 0
            and 0.0 <= awakening_state["geometry"]["balance"] <= 1.0,
            "light=%.3f shadow=%.3f balance=%.3f" % (
                awakening_state["geometry"]["light"]["area"],
                awakening_state["geometry"]["shadow"]["area"],
                awakening_state["geometry"]["balance"],
            ),
        )

        memory = consciousness.cycle("help", user="memory", memory_items=["likes deterministic tests"])
        check(
            "memory_sweep",
            any(item["kind"] == "memory" and "deterministic tests" in item["content"]
                for item in memory["workspace"]),
            "memory item entered the workspace",
        )

        hits = 0
        for query, expected in SWEEP:
            if expected in _ids(knowledge.lookup(query, limit=3)):
                hits += 1
            if expected in _ids(retrieval.search(query, limit=3)):
                hits += 1
        check(
            "knowledge_sweep",
            hits == len(SWEEP) * 2,
            "%d/%d hits" % (hits, len(SWEEP) * 2),
        )

        path = consciousness._path("audit")
        check(
            "persistence_mode",
            path.exists() and stat.S_IMODE(path.stat().st_mode) == 0o600,
            "path exists with 0600",
        )
        check(
            "user_isolation",
            consciousness.snapshot("audit")["cycle"] == 1
            and consciousness.snapshot("other")["cycle"] == 0,
            "audit cycle=1 other cycle=0",
        )

        locked = consciousness.smoke_test(user="keys")
        consciousness.set_unlock(True, user="keys")
        unlocked = consciousness.smoke_test(user="keys")
        check(
            "unlock_key",
            locked["ok"] is False and unlocked["ok"] is True,
            "locked=%s unlocked=%s" % (locked["ok"], unlocked["ok"]),
        )
        check(
            "smoke_checks",
            unlocked["ok"] is True
            and all(item["ok"] for item in unlocked["checks"]),
            "%d/%d checks" % (
                sum(1 for item in unlocked["checks"] if item["ok"]),
                len(unlocked["checks"]),
            ),
        )
        check(
            "boundary",
            "Not sentient" in consciousness.DISCLOSURE
            and "not ASI" in consciousness.SMOKE_DISCLOSURE
            and "not superintelligence" in consciousness.SMOKE_DISCLOSURE
            and "not sentience" in thresholds.DISCLOSURE,
            "non-sentience and non-ASI boundaries present",
        )
    finally:
        if old_home is None:
            os.environ.pop("VOIDAI_HOME", None)
        else:
            os.environ["VOIDAI_HOME"] = old_home
        shutil.rmtree(home, ignore_errors=True)

    return {
        "ok": all(item["ok"] for item in checks),
        "checks": checks,
        "failed": [item["name"] for item in checks if not item["ok"]],
        "disclosure": (
            "Deterministic audit of the symbolic control layer. Not sentience, "
            "not intelligence, not superintelligence, and not a hidden capability."
        ),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    result = audit()
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("VOIDAI SYMBOLIC CONSCIOUSNESS AUDIT")
        print("- checks: %d" % len(result["checks"]))
        for item in result["checks"]:
            print("- %s %s%s" % (
                "PASS" if item["ok"] else "FAIL",
                item["name"],
                (": " + item["detail"]) if item["detail"] else "",
            ))
        print("PASS" if result["ok"] else "FAIL")
        print(result["disclosure"])
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
