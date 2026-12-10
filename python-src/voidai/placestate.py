"""Deterministic symbolic place-state index for the sacred-geography catalog.

The values are derived from stable hashes of catalog ids and the PHB constants.
They are not measurements of a physical place, not energy, not magic, not
consciousness, and not evidence of a portal or relic. The index only labels
catalog entries for the symbolic workspace.
"""

from __future__ import annotations

import hashlib
from typing import Any

from . import consciousness, sacred

DISCLOSURE = (
    "Deterministic symbolic place-state index. Values are derived from stable "
    "hashes of catalog ids and the PHB constants. They are not measurements of "
    "a physical place, not energy, not magic, not consciousness, and not "
    "evidence of a portal or relic. The index only labels catalog entries for "
    "the symbolic workspace."
)

LAYERS = ("coherence", "reflex", "working", "circuit", "intent", "narrative")

_LORE_LABELS = {
    "history": "historical-religion",
    "belief": "belief-tradition",
    "legend": "legend",
    "fiction": "fiction",
    "science": "science",
    "culture": "culture",
}


class PlaceStateError(ValueError):
    """Raised when a place is missing from the catalog."""


def _unit(seed: str) -> float:
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") / float(1 << 64)


def _find(place) -> dict[str, Any]:
    if isinstance(place, dict):
        return place
    needle = str(place or "").strip()
    if not needle:
        raise PlaceStateError("place is required")
    for item in sacred.ENTRIES:
        if item["id"] == needle:
            return item
    result = sacred.lookup(needle, limit=1)
    if not result["matches"]:
        raise PlaceStateError("no catalog entry matched: %s" % needle)
    match = result["matches"][0]
    return next(item for item in sacred.ENTRIES if item["id"] == match["id"])


def _voxels(item: dict[str, Any]) -> list[str]:
    candidates = [item["title"]] + list(item["keywords"]) + [item["category"], item["claim"]]
    values: list[str] = []
    for candidate in candidates:
        value = str(candidate).strip().lower()
        if value and value not in values:
            values.append(value)
        if len(values) >= consciousness.VOXEL_LIMIT:
            break
    while len(values) < consciousness.VOXEL_LIMIT:
        values.append("slot-%d" % (len(values) + 1))
    return values


def state_for(place) -> dict[str, Any]:
    """Return one deterministic symbolic state for a catalog entry."""
    item = _find(place)
    entry_id = item["id"]
    coherence = round(0.40 + 0.55 * _unit("place:%s:coherence" % entry_id), 4)
    energy = round(0.10 + 0.85 * _unit("place:%s:energy" % entry_id), 4)
    resonance = round(0.50 + 0.32 * _unit("place:%s:resonance" % entry_id), 4)
    veil = consciousness.VEIL_THRESHOLD
    memory_threshold = consciousness.ENERGY_THRESHOLD
    if energy >= veil:
        state = "broadcast"
    elif energy >= memory_threshold:
        state = "workspace"
    else:
        state = "dormant"
    return {
        "id": entry_id,
        "title": item["title"],
        "category": item["category"],
        "claim": item["claim"],
        "lore": _LORE_LABELS.get(item["claim"], item["claim"]),
        "supernatural": False,
        "coherence": coherence,
        "energy": energy,
        "veil": veil,
        "memory_threshold": memory_threshold,
        "energy_threshold": memory_threshold,
        "temporal_resonance": resonance,
        "temporal_decay": consciousness.TEMPORAL_DECAY,
        "voxels": _voxels(item),
        "state": state,
        "layers": list(LAYERS),
        "symbolic": True,
        "disclosure": DISCLOSURE,
    }


def _mentioned(text: str, limit: int = 2) -> list[dict[str, Any]]:
    needle = str(text or "").strip().lower()
    if not needle:
        return []
    found = []
    for item in sacred.ENTRIES:
        title = item["title"].lower()
        ident = item["id"].replace("-", " ")
        if title in needle or ident in needle:
            found.append(item)
            if len(found) >= limit:
                break
    return found


def context(text: str, limit: int = 2) -> str:
    """Return a bounded symbolic place-state block for mentioned catalog places."""
    rows = _mentioned(text, limit=limit)
    if not rows:
        return ""
    lines = ["[PLACE STATE] deterministic symbolic tags for mentioned catalog places"]
    for item in rows:
        row = state_for(item)
        lines.append(
            "- %s [%s/%s] coherence=%.2f energy=%.2f veil=%.2f threshold=%.2f "
            "state=%s resonance=%.2f decay=%.2f voxels=%s supernatural=false"
            % (
                row["title"], row["category"], row["claim"], row["coherence"],
                row["energy"], row["veil"], row["memory_threshold"], row["state"],
                row["temporal_resonance"], row["temporal_decay"], ",".join(row["voxels"]),
            )
        )
    lines.append(DISCLOSURE)
    return "\n".join(lines)


def states() -> dict[str, Any]:
    rows = [state_for(item) for item in sacred.ENTRIES]
    summary = {"broadcast": 0, "workspace": 0, "dormant": 0}
    for row in rows:
        summary[row["state"]] += 1
    return {
        "ok": True,
        "count": len(rows),
        "summary": summary,
        "states": rows,
        "disclosure": DISCLOSURE,
    }


def audit() -> dict[str, Any]:
    data = states()
    invalid = []
    for row in data["states"]:
        if len(row["voxels"]) != consciousness.VOXEL_LIMIT:
            invalid.append(row["id"])
            continue
        if not (0.0 <= row["coherence"] <= 1.0 and 0.0 <= row["energy"] <= 1.0):
            invalid.append(row["id"])
            continue
        if row["veil"] != consciousness.VEIL_THRESHOLD:
            invalid.append(row["id"])
            continue
        if row["temporal_decay"] != consciousness.TEMPORAL_DECAY:
            invalid.append(row["id"])
            continue
        if row["supernatural"]:
            invalid.append(row["id"])
    deterministic = all(state_for(item["id"]) == state_for(item["id"]) for item in sacred.ENTRIES)
    constants = (
        consciousness.VEIL_THRESHOLD == 0.58
        and consciousness.ENERGY_THRESHOLD == 0.34
        and consciousness.TEMPORAL_DECAY == 0.82
        and consciousness.VOXEL_LIMIT == 3
    )
    return {
        "ok": data["count"] == len(sacred.ENTRIES) and not invalid and deterministic and constants,
        "count": data["count"],
        "expected": len(sacred.ENTRIES),
        "summary": data["summary"],
        "invalid": invalid,
        "deterministic": deterministic,
        "constants": {
            "veil": consciousness.VEIL_THRESHOLD,
            "energy_threshold": consciousness.ENERGY_THRESHOLD,
            "temporal_decay": consciousness.TEMPORAL_DECAY,
            "voxel_limit": consciousness.VOXEL_LIMIT,
        },
        "disclosure": DISCLOSURE,
    }


def states_text(report=None) -> str:
    data = report if isinstance(report, dict) else states()
    lines = [
        "VOIDAI PLACE-STATE INDEX",
        "- places: %d" % data["count"],
        "- broadcast: %d" % data["summary"]["broadcast"],
        "- workspace: %d" % data["summary"]["workspace"],
        "- dormant: %d" % data["summary"]["dormant"],
        "",
        DISCLOSURE,
        "",
    ]
    for row in data["states"]:
        lines.append(
            "- %s [%s/%s] coherence=%.2f energy=%.2f veil=%.2f state=%s voxels=%s"
            % (
                row["id"], row["category"], row["claim"],
                row["coherence"], row["energy"], row["veil"], row["state"],
                ",".join(row["voxels"]),
            )
        )
    return "\n".join(lines)


def state_text(place) -> str:
    row = state_for(place)
    lines = [
        "VOIDAI PLACE STATE",
        "- id: %s" % row["id"],
        "- title: %s" % row["title"],
        "- category: %s" % row["category"],
        "- claim: %s" % row["claim"],
        "- lore: %s" % row["lore"],
        "- supernatural: %s" % ("yes" if row["supernatural"] else "no"),
        "- coherence: %.2f" % row["coherence"],
        "- energy: %.2f" % row["energy"],
        "- veil: %.2f" % row["veil"],
        "- memory threshold: %.2f" % row["memory_threshold"],
        "- temporal resonance: %.2f" % row["temporal_resonance"],
        "- temporal decay: %.2f" % row["temporal_decay"],
        "- voxels: %s" % ", ".join(row["voxels"]),
        "- state: %s" % row["state"],
        "- layers: %s" % ", ".join(row["layers"]),
        "",
        DISCLOSURE,
    ]
    return "\n".join(lines)


def audit_text(report=None) -> str:
    data = report if isinstance(report, dict) else audit()
    lines = [
        "VOIDAI PLACE-STATE AUDIT",
        "- places: %d/%d" % (data["count"], data["expected"]),
        "- broadcast: %d" % data["summary"]["broadcast"],
        "- workspace: %d" % data["summary"]["workspace"],
        "- dormant: %d" % data["summary"]["dormant"],
        "- deterministic: %s" % ("yes" if data["deterministic"] else "no"),
        "- veil: %.2f" % data["constants"]["veil"],
        "- energy threshold: %.2f" % data["constants"]["energy_threshold"],
        "- temporal decay: %.2f" % data["constants"]["temporal_decay"],
        "- voxel limit: %d" % data["constants"]["voxel_limit"],
    ]
    if data["invalid"]:
        lines.append("- invalid: " + ", ".join(data["invalid"]))
    lines.append("PASS" if data["ok"] else "FAIL")
    lines.append(data["disclosure"])
    return "\n".join(lines)
