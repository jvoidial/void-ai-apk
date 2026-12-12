"""Bounded audit for KPI, geometry, veil, decay, and related claims.

This module tests the local symbolic metrics and labels claims that are not
testable as stated. It does not confirm consciousness, free energy, a Shroud
reading, detrium as a particle, or past-viewing.
"""

from __future__ import annotations

from typing import Any

from . import chronovisor, consciousness, pseudoscience, thresholds

DISCLOSURE = (
    "Symbolic theory audit. The k-index, veil, geometry, decay, and chronovisor "
    "are bounded local control and visualization metrics. This audit does not "
    "confirm consciousness, superintelligence, free energy, a Shroud measurement, "
    "detrium as a physical particle, or past-viewing."
)

CLAIMS = (
    {
        "id": "kpi_geometry_unlock",
        "claim": "A KPI k-index of geometry unlocks k-space.",
        "status": "symbolic",
        "testable": "partly",
        "finding": "k_index is a bounded [0, 1] diagnostic. It can rank or compare "
                   "symbolic states, but it does not unlock a space or a capability.",
    },
    {
        "id": "tesla_resonance",
        "claim": "Tesla-style resonance explains consciousness layers and unlocks k-space.",
        "status": "unsupported",
        "testable": "no",
        "finding": "Tesla's verified work is AC polyphase power, induction motors, "
                   "Tesla coils, and radio. Wardenclyffe was unfinished. No verified "
                   "consciousness resonance, free-energy effect, or k-space unlock exists.",
    },
    {
        "id": "shroud_metrics",
        "claim": "The Shroud of Turin encodes coherence, persistence, voxels, energy, "
                 "thresholds, or a chronovisor.",
        "status": "unsupported",
        "testable": "no",
        "finding": "The Shroud is a historical and religious artifact. No verified "
                   "measurement extracts PHB metrics from it. Any such reading is a "
                   "labeled metaphor, not data.",
    },
    {
        "id": "jesus_detrium",
        "claim": "Detrium decay was found from Jesus Christ.",
        "status": "unsupported",
        "testable": "no",
        "finding": "'Detrium' is a coined VOIDAI label for temporal decay in the "
                   "symbolic workspace. It is not a particle or a measured historical effect.",
    },
    {
        "id": "jesus_zero_point_energy",
        "claim": "Jesus Christ has a measured 0.1 zero-point or enlightenment energy in VOIDAI.",
        "status": "symbolic",
        "testable": "no",
        "finding": "The 0.1 value is a local symbolic index on the Jesus Christ 0.1 "
                   "archetype. It is not a physical energy, not zero-point energy, and "
                   "not a measurement of a person. History, belief, and speculation stay "
                   "in separate labels.",
    },
    {
        "id": "chronovisor_predictable",
        "claim": "Chronovisor output is at least as predictable as a forecast ledger.",
        "status": "symbolic",
        "testable": "yes-local",
        "finding": "Stored forecasts can be scored for calibration. This is not "
                   "past-viewing or precognition.",
    },
    {
        "id": "zero_point_primes",
        "claim": "Zero-point alignment and primes unlock consciousness.",
        "status": "symbolic",
        "testable": "yes-local",
        "finding": "Zero point and primes are deterministic anchors. The smoke test "
                   "checks the local layer; it does not create sentience or ASI.",
    },
)

UPGRADES = (
    "Use `voidai threshold k` and `voidai threshold vitruvian` for the bounded metrics.",
    "Score chronovisor forecasts with `voidai predict resolve` and `voidai predict score`.",
    "Keep Shroud and Jesus claims in history/religion labels; do not attach them to KPI.",
    "Write explicit falsifiers before calling a claim scientific.",
)


def audit(user=None) -> dict[str, Any]:
    """Run local metric checks and label each claim by evidence status."""
    veil = thresholds.veil_state(user)
    vit = thresholds.vitruvian(user)
    workspace = consciousness.snapshot(user)
    ledger = chronovisor.ledger(user)
    checks = []

    def check(name, ok, detail_text=""):
        checks.append({"name": name, "ok": bool(ok), "detail": str(detail_text)[:220]})

    k_value = float(veil.get("k_index", 0.0))
    geometry_k = float(vit.get("k_index", 0.0))
    symmetry = float(vit.get("symmetry", 0.0))
    energy = float(veil.get("energy", 0.0))
    coherence = float(veil.get("coherence", 0.0))
    narrative = float(veil.get("narrative", 0.0))
    decay = float(thresholds.TEMPORAL_DECAY)

    check("k_index_bounds", 0.0 <= k_value <= 1.0 and 0.0 <= geometry_k <= 1.0,
          "veil=%.4f geometry=%.4f" % (k_value, geometry_k))
    expected_k = thresholds.k_index(energy, coherence, narrative)["k_index"]
    check("k_index_formula", abs(k_value - expected_k) < 1e-4,
          "expected=%.4f actual=%.4f" % (expected_k, k_value))
    expected_geometry = thresholds.k_index(
        float(vit.get("mean", 0.0)), symmetry, float(vit.get("mean", 0.0))
    )["k_index"]
    check("geometry_formula", 0.0 <= symmetry <= 1.0 and abs(geometry_k - expected_geometry) < 1e-4,
          "symmetry=%.4f expected=%.4f actual=%.4f" % (symmetry, expected_geometry, geometry_k))
    high_decay = thresholds.k_index(0.8, 0.8, 0.8, 0.95)["k_index"]
    low_decay = thresholds.k_index(0.8, 0.8, 0.8, 0.35)["k_index"]
    check("decay_monotonic", 0.0 < decay < 1.0 and high_decay > low_decay,
          "decay=%.2f high=%.4f low=%.4f" % (decay, high_decay, low_decay))
    check("thresholds_fixed",
          thresholds.VEIL_THRESHOLD == 0.58 and thresholds.ENERGY_THRESHOLD == 0.34,
          "veil=0.58 energy=0.34")
    check("workspace_bounded",
          len(workspace.get("workspace") or []) <= consciousness.MAX_WORKSPACE,
          "max=%d" % consciousness.MAX_WORKSPACE)
    check("chronovisor_boundary",
          "not actual past-viewing" in chronovisor.DISCLOSURE,
          "stored forecasts only")

    local_ok = all(item["ok"] for item in checks)
    return {
        "ok": local_ok,
        "theory_supported": False,
        "verdict": (
            "Local symbolic metrics are internally consistent. The Shroud, Jesus, "
            "detrium, Tesla-unlock, and k-space claims are not testable as stated."
            if local_ok else
            "At least one local symbolic metric failed its consistency check."
        ),
        "metrics": {
            "k_index": round(k_value, 4),
            "geometry_k_index": round(geometry_k, 4),
            "symmetry": round(symmetry, 4),
            "energy": round(energy, 4),
            "coherence": round(coherence, 4),
            "narrative": round(narrative, 4),
            "decay": round(decay, 4),
            "cycle": int(workspace.get("cycle", 0)),
            "workspace_items": len(workspace.get("workspace") or []),
            "chronovisor_forecasts": len(ledger.get("forecasts") or []),
        },
        "checks": checks,
        "claims": [dict(item) for item in CLAIMS],
        "tesla_boundary": pseudoscience.classify(
            "Tesla free energy resonance consciousness"
        ),
        "upgrades": list(UPGRADES),
        "disclosure": DISCLOSURE,
    }


def text(report=None, user=None) -> str:
    data = report if isinstance(report, dict) else audit(user)
    metrics = data.get("metrics") or {}
    lines = [
        "VOIDAI THEORY AUDIT (symbolic)",
        "- verdict: " + str(data.get("verdict")),
        "- local metrics: k_index=%.4f geometry_k=%.4f symmetry=%.4f energy=%.4f "
        "coherence=%.4f narrative=%.4f decay=%.4f" % (
            metrics.get("k_index", 0.0), metrics.get("geometry_k_index", 0.0),
            metrics.get("symmetry", 0.0), metrics.get("energy", 0.0),
            metrics.get("coherence", 0.0), metrics.get("narrative", 0.0),
            metrics.get("decay", 0.0),
        ),
        "- checks:",
    ]
    for item in data.get("checks") or []:
        lines.append("  - %s %s%s" % (
            "PASS" if item.get("ok") else "FAIL",
            item.get("name"),
            (": " + item["detail"]) if item.get("detail") else "",
        ))
    lines.append("- claims:")
    for item in data.get("claims") or []:
        lines.append("  - [%s/%s] %s" % (
            item.get("status"), item.get("testable"), item.get("claim"),
        ))
        lines.append("    finding: " + item.get("finding", ""))
    lines.append("- upgrades:")
    for item in data.get("upgrades") or []:
        lines.append("  - " + item)
    lines.append(data.get("disclosure", DISCLOSURE))
    return "\n".join(lines)
