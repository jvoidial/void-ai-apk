"""Hidden-layer inspector for VOIDAI.

This is a read-only view of the symbolic PHB layers, the bounded workspace, the
forecast ledger, and the local tool organs. It does not add a layer and does
not claim sentience, consciousness, physics, or medicine.
"""

from __future__ import annotations

from typing import Any

DISCLOSURE = (
    "Symbolic layer inspector. The PHB layers, workspace, veil, and tools are a "
    "functional control architecture, not sentience, consciousness, physics, or "
    "medicine. Nothing here is a measurement of a physical or mental state."
)

TOOLS = {
    "physics": "ready",
    "medical": "triage_only",
    "math": "ready",
    "science": "ready",
    "predict": "ledger",
    "chronovisor": "symbolic_timeline",
    "telemetry": "bounded_local",
    "understanding": "deterministic_scaffold",
}


def snapshot(user=None) -> dict[str, Any]:
    from . import consciousness, phb, predict, telemetry

    state = phb.load_state(user)
    phb_layers = {name: float(state.get(name, 0.0)) for name in phb.LAYERS}
    workspace_state = consciousness.snapshot(user)
    attention = workspace_state.get("attention") or {}
    broadcast = workspace_state.get("broadcast") or {}
    voxels = []
    for item in (workspace_state.get("workspace") or [])[:5]:
        if isinstance(item, dict):
            voxels.append({
                "kind": item.get("kind"),
                "symbol": item.get("symbol"),
                "energy": item.get("energy"),
            })
    prediction = predict.score(user)
    metrics = telemetry.snapshot(user)
    return {
        "ok": True,
        "phb": phb_layers,
        "phb_text": phb.describe(state),
        "workspace": {
            "cycle": workspace_state.get("cycle", 0),
            "veil": attention.get("veil"),
            "crossed": attention.get("crossed"),
            "focus": attention.get("focus"),
            "broadcast": broadcast.get("kind"),
            "voxels": voxels,
        },
        "tools": dict(TOOLS),
        "prediction": prediction,
        "telemetry": {
            "total": metrics.get("total", 0),
            "counts": metrics.get("counts", {}),
        },
        "boundary": DISCLOSURE,
        "sentience": {
            "claim": False,
            "disclosure": "No sentience, consciousness, feelings, or phenomenal experience.",
        },
    }


def text(user=None) -> str:
    data = snapshot(user)
    lines = ["VOIDAI hidden layers (symbolic):", data["phb_text"], "", "Workspace:"]
    workspace = data["workspace"]
    lines.append("  cycle=%s veil=%s crossed=%s focus=%s broadcast=%s" % (
        workspace.get("cycle"), workspace.get("veil"), workspace.get("crossed"),
        workspace.get("focus") or "(none)", workspace.get("broadcast") or "(none)",
    ))
    for voxel in workspace.get("voxels") or []:
        lines.append("  voxel: %s %s energy=%s" % (voxel.get("kind"), voxel.get("symbol"), voxel.get("energy")))
    lines.append("")
    lines.append("Tools: " + ", ".join("%s=%s" % item for item in sorted(data["tools"].items())))
    prediction = data["prediction"]
    lines.append("Prediction: total=%s open=%s resolved=%s mean_brier=%s" % (
        prediction.get("total"), prediction.get("open"), prediction.get("resolved"),
        "n/a" if prediction.get("mean_brier") is None else "%.4f" % prediction["mean_brier"],
    ))
    lines.append("Telemetry: events=%s" % data["telemetry"].get("total"))
    lines.append("Sentience: no claim; symbolic control architecture only.")
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)
