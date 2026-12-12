"""Weightless symbolic calibration for the VOIDAI consciousness layer.

"Training" here means bounded threshold calibration and replay over labelled
symbolic scenarios. There are no neural weights, no gradient updates, and no
claim of sentience, brain measurement, or quantum cognition.
"""

from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

from . import consciousness, quantum

DISCLOSURE = (
    "Weightless symbolic calibration only. No neural weights, no gradient "
    "updates, no sentience, no brain measurement, and no quantum cognition."
)
DEFAULT_VEILS = (0.50, 0.54, 0.58, 0.62, 0.66, 0.70, 0.71, 0.72)
DEFAULT_ENERGIES = (0.24, 0.28, 0.32, 0.34, 0.38, 0.42)
MAX_EXAMPLES = 2000
MAX_TEXT = 4000


def _clean(value, limit=MAX_TEXT):
    return str(value or "").strip()[:limit]


def _as_bool(value, default=False):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return default


def normalize_example(data, index=0):
    if not isinstance(data, dict):
        return None
    text = _clean(data.get("text"))
    if not text:
        return None
    expected = data.get("expected") if isinstance(data.get("expected"), dict) else {}
    example = {
        "id": _clean(data.get("id"), 80) or "weightless-%04d" % index,
        "text": text,
        "mode": _clean(data.get("mode"), 24) or "fast",
        "goal": _clean(data.get("goal"), 200),
        "reply": _clean(data.get("reply"), 300),
        "expected": {
            "broadcast": _as_bool(expected.get("broadcast"), False),
        },
    }
    if expected.get("focus_kind"):
        example["expected"]["focus_kind"] = _clean(expected["focus_kind"], 24)
    if expected.get("narrative_contains"):
        example["expected"]["narrative_contains"] = _clean(expected["narrative_contains"], 120)
    if expected.get("boundary"):
        example["expected"]["boundary"] = _clean(expected["boundary"], 40)
    if "memory_active" in expected:
        example["expected"]["memory_active"] = _as_bool(expected.get("memory_active"), False)
    for key in ("phb_state", "nora_state"):
        if isinstance(data.get(key), dict):
            example[key] = data[key]
    if isinstance(data.get("memory_items"), list):
        example["memory_items"] = [str(item) for item in data["memory_items"][:8] if str(item).strip()]
    return example


def validate_dataset(path):
    target = Path(path)
    report = {
        "path": str(target),
        "examples": 0,
        "errors": [],
        "warnings": [],
        "ok": False,
    }
    if not target.exists():
        report["errors"].append("dataset does not exist: %s" % target)
        return report
    try:
        if target.suffix.lower() in {".jsonl", ".ndjson"}:
            rows = []
            with target.open(encoding="utf-8") as handle:
                for line_no, line in enumerate(handle, 1):
                    if not line.strip():
                        continue
                    try:
                        rows.append((line_no, json.loads(line)))
                    except json.JSONDecodeError as exc:
                        report["errors"].append("line %d: %s" % (line_no, exc))
        else:
            data = json.loads(target.read_text(encoding="utf-8"))
            rows = list(enumerate(data if isinstance(data, list) else [data], 1))
    except (OSError, ValueError) as exc:
        report["errors"].append(str(exc))
        return report

    if len(rows) > MAX_EXAMPLES:
        report["errors"].append("dataset has %d examples; limit is %d" % (len(rows), MAX_EXAMPLES))
    for index, (line_no, raw) in enumerate(rows, 1):
        example = normalize_example(raw, index)
        if not example:
            report["errors"].append("line %s: missing text" % line_no)
            continue
        report["examples"] += 1
        expected = example["expected"]
        if expected["broadcast"] and not expected.get("focus_kind"):
            report["warnings"].append("%s: broadcast is true but focus_kind is unset" % example["id"])
        if expected.get("boundary") and expected["boundary"] != "non-sentience":
            report["errors"].append("%s: unknown boundary label" % example["id"])
    report["ok"] = not report["errors"] and report["examples"] > 0
    return report


def load_examples(path):
    target = Path(path)
    if target.suffix.lower() in {".jsonl", ".ndjson"}:
        rows = []
        with target.open(encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    rows.append(json.loads(line))
        return rows
    data = json.loads(target.read_text(encoding="utf-8"))
    return data if isinstance(data, list) else [data]


def replay(example, veil=consciousness.VEIL_THRESHOLD,
           energy=consciousness.ENERGY_THRESHOLD, state=None):
    data = normalize_example(example)
    if not data:
        raise ValueError("example needs text")
    snapshot = consciousness.cycle(
        data["text"],
        mode=data["mode"],
        phb_state=data.get("phb_state"),
        nora_state=data.get("nora_state"),
        memory_items=data.get("memory_items"),
        goal=data["goal"],
        reply=data["reply"],
        state=state if state is not None else consciousness.new_state(),
        persist=False,
        veil_threshold=veil,
        energy_threshold=energy,
    )
    return snapshot


def memory_state(snapshot):
    workspace = snapshot.get("workspace") or []
    return {
        "cycle": snapshot.get("cycle", 0),
        "attention": snapshot.get("attention") or {},
        "broadcast": snapshot.get("broadcast"),
        "workspace": workspace,
        "narrative": snapshot.get("narrative") or [],
        "self_model": snapshot.get("self_model") or {},
        "boundary": DISCLOSURE,
    }


def score(snapshot, expected):
    checks = []
    broadcast = snapshot.get("broadcast")
    want_broadcast = bool(expected.get("broadcast"))
    checks.append({
        "name": "broadcast",
        "ok": bool(broadcast) == want_broadcast,
        "detail": "got=%s want=%s" % (bool(broadcast), want_broadcast),
    })
    if want_broadcast and expected.get("focus_kind"):
        got_kind = (broadcast or {}).get("kind")
        checks.append({
            "name": "focus_kind",
            "ok": got_kind == expected["focus_kind"],
            "detail": "got=%s want=%s" % (got_kind, expected["focus_kind"]),
        })
    if expected.get("narrative_contains"):
        needle = expected["narrative_contains"].lower()
        texts = " ".join(str(item.get("text", "")) for item in snapshot.get("narrative") or []).lower()
        checks.append({
            "name": "narrative_contains",
            "ok": needle in texts,
            "detail": "needle=%s" % expected["narrative_contains"],
        })
    if "memory_active" in expected:
        active = any(item.get("kind") == "memory" for item in snapshot.get("workspace") or [])
        checks.append({
            "name": "memory_active",
            "ok": active == bool(expected["memory_active"]),
            "detail": "got=%s want=%s" % (active, expected["memory_active"]),
        })
    if expected.get("boundary") == "non-sentience":
        disclosure = str(snapshot.get("disclosure") or "")
        checks.append({
            "name": "boundary",
            "ok": "Not sentient" in disclosure or "not sentient" in disclosure.lower(),
            "detail": "non-sentience disclosure present",
        })
    return {
        "ok": all(item["ok"] for item in checks),
        "checks": checks,
    }


def replay_sequence(examples, veil=consciousness.VEIL_THRESHOLD,
                    energy=consciousness.ENERGY_THRESHOLD):
    state = consciousness.new_state()
    trajectory = []
    for index, raw in enumerate(examples, 1):
        example = normalize_example(raw, index)
        if not example:
            continue
        snapshot = replay(example, veil=veil, energy=energy, state=state)
        state = snapshot
        result = score(snapshot, example["expected"])
        trajectory.append({
            "id": example["id"],
            "score": result,
            "memory": memory_state(snapshot),
        })
    passed = sum(1 for item in trajectory if item["score"]["ok"])
    return {
        "veil": round(veil, 4),
        "energy": round(energy, 4),
        "examples": len(trajectory),
        "passed": passed,
        "accuracy": round(passed / len(trajectory), 4) if trajectory else 0.0,
        "trajectory": trajectory,
        "disclosure": DISCLOSURE,
    }


def replay_independent(examples, veil=consciousness.VEIL_THRESHOLD,
                       energy=consciousness.ENERGY_THRESHOLD):
    trajectory = []
    for index, raw in enumerate(examples, 1):
        example = normalize_example(raw, index)
        if not example:
            continue
        snapshot = replay(example, veil=veil, energy=energy)
        result = score(snapshot, example["expected"])
        trajectory.append({
            "id": example["id"],
            "score": result,
            "memory": memory_state(snapshot),
        })
    passed = sum(1 for item in trajectory if item["score"]["ok"])
    return {
        "veil": round(veil, 4),
        "energy": round(energy, 4),
        "examples": len(trajectory),
        "passed": passed,
        "accuracy": round(passed / len(trajectory), 4) if trajectory else 0.0,
        "trajectory": trajectory,
        "disclosure": DISCLOSURE,
    }


def calibrate(examples, veils=None, energies=None, sequence=False):
    veils = tuple(veils or DEFAULT_VEILS)
    energies = tuple(energies or DEFAULT_ENERGIES)
    runner = replay_sequence if sequence else replay_independent
    trials = []
    for veil in veils:
        for energy in energies:
            result = runner(examples, veil=veil, energy=energy)
            broadcast_misses = 0
            for item in result["trajectory"]:
                for check in item["score"]["checks"]:
                    if check["name"] == "broadcast" and not check["ok"]:
                        broadcast_misses += 1
            trials.append({
                "veil": result["veil"],
                "energy": result["energy"],
                "passed": result["passed"],
                "accuracy": result["accuracy"],
                "broadcast_misses": broadcast_misses,
            })
    if not trials:
        raise ValueError("no calibration trials")
    best = sorted(
        trials,
        key=lambda item: (
            -item["passed"],
            item["broadcast_misses"],
            abs(item["veil"] - consciousness.VEIL_THRESHOLD),
            abs(item["energy"] - consciousness.ENERGY_THRESHOLD),
        ),
    )[0]
    winner = runner(examples, veil=best["veil"], energy=best["energy"])
    return {
        "kind": "weightless-symbolic-calibration",
        "weights": "none",
        "gradient_updates": 0,
        "best": best,
        "sequence": bool(sequence),
        "result": winner,
        "trials": trials,
        "calibrated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "disclosure": DISCLOSURE,
    }


def save_calibration(path, calibration):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(calibration, indent=2, sort_keys=True) + "\n"
    target.write_text(payload, encoding="utf-8")
    sidecar = target.with_suffix(target.suffix + ".sha256")
    sidecar.write_text(
        "%s  %s\n" % (hashlib.sha256(payload.encode("utf-8")).hexdigest(), target.name),
        encoding="utf-8",
    )
    return target


def load_calibration(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "best" not in data:
        raise ValueError("calibration file is missing best thresholds")
    return data


def quantum_control(theta=math.pi / 2.0, shots=16, seed="voidai"):
    """Return a toy statevector control signal, not a brain or quantum claim."""
    circuit = quantum.Circuit(1)
    circuit.ry(0, theta)
    result = circuit.run(shots=shots, seed=seed)
    bits = []
    for item in result["counts"]:
        bits.extend([item["bits"]] * int(item["count"]))
    return {
        "kind": "toy-control-signal",
        "theta": round(float(theta), 8),
        "shots": result["shots"],
        "bits": bits,
        "ones": sum(1 for bit in bits if bit == "1"),
        "entropy_bits": result["entropy_bits"],
        "most_likely": result["most_likely"],
        "disclosure": (
            "Statevector toy control signal. Not a qubit brain, not quantum "
            "cognition, not quantum hardware, and not a measurement of a human brain."
        ),
    }


def plan():
    return {
        "kind": "weightless-symbolic-calibration",
        "weights": "none",
        "gradient_updates": 0,
        "targets": [
            "veil threshold",
            "energy threshold",
            "memory persistence",
            "boundary recall",
        ],
        "stages": [
            "Collect labelled symbolic scenarios from owned or reviewed data.",
            "Label the expected broadcast, focus kind, memory state, and boundary.",
            "Replay each scenario through the in-memory workspace.",
            "Grid-search bounded veil and energy thresholds.",
            "Freeze the best thresholds and write a signed calibration report.",
            "Run the regression suite on every change.",
        ],
        "quantum_control": (
            "The quantum module can emit a deterministic toy control bit trace. "
            "It is a statevector simulation, not a qubit brain or a quantum "
            "measurement of a human brain."
        ),
        "boundary": DISCLOSURE,
    }


def text_plan():
    data = plan()
    lines = [
        "VOIDASI WEIGHTLESS PLAN",
        "",
        "Weights: none",
        "Gradient updates: 0",
        "Targets: " + ", ".join(data["targets"]),
        "",
        "Stages:",
    ]
    for index, stage in enumerate(data["stages"], 1):
        lines.append("  %d. %s" % (index, stage))
    lines.extend([
        "",
        "Quantum control:",
        "  " + data["quantum_control"],
        "",
        data["boundary"],
    ])
    return "\n".join(lines)


def text_report(report):
    lines = [
        "VOIDASI WEIGHTLESS REPLAY",
        "- veil: %.2f" % report["veil"],
        "- energy: %.2f" % report["energy"],
        "- examples: %d" % report["examples"],
        "- passed: %d" % report["passed"],
        "- accuracy: %.2f" % report["accuracy"],
        "",
    ]
    for item in report["trajectory"]:
        state = "PASS" if item["score"]["ok"] else "FAIL"
        lines.append("[%s] %s" % (state, item["id"]))
        for check in item["score"]["checks"]:
            lines.append("  %-18s %s  %s" % (
                check["name"], "ok" if check["ok"] else "fail", check["detail"],
            ))
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)


def text_calibration(calibration):
    best = calibration["best"]
    lines = [
        "VOIDASI WEIGHTLESS CALIBRATION",
        "- weights: none",
        "- gradient updates: 0",
        "- best veil: %.2f" % best["veil"],
        "- best energy: %.2f" % best["energy"],
        "- passed: %d" % best["passed"],
        "- accuracy: %.2f" % best["accuracy"],
        "- trials: %d" % len(calibration["trials"]),
        "",
    ]
    lines.append(text_report(calibration["result"]))
    return "\n".join(lines)
