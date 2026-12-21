"""Cross-surface coherence report for the symbolic and release surfaces.

The report checks that the engine, continuity, workspace, thresholds,
chronovisor, Vitruvian view, atlas, geometry, modes, and persona surfaces are
present and internally connected. It is a wiring audit, not a measurement and
not a sentience claim.
"""

from __future__ import annotations

import math
from typing import Any

from . import (
    atlas,
    chronovisor,
    consciousness,
    continuity,
    engine,
    geometry,
    nora,
    ownmodel,
    phb,
)

VERSION = "0.1"

REQUIRED_TERMS = (
    "coherence", "persistence", "voxels", "energy", "thresholds",
    "chronovisor", "vitruvian", "persona", "alice", "consciousness",
    "phb", "continuity", "atlas", "geometry", "portal", "hydrogen",
    "collider", "science", "maths", "coding", "scriptures",
)

DISCLOSURE = (
    "A local cross-surface wiring audit. It checks that the symbolic modules, "
    "mode labels, atlas entries, and release-facing surfaces agree. It does not "
    "measure the world, prove sentience, or make any symbolic value physical."
)


def _check(name: str, ok: bool, detail: str = "") -> dict[str, Any]:
    return {"name": name, "ok": bool(ok), "detail": detail}


def _finite(value: Any) -> bool:
    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def _term_rows(term: str, limit: int = 2) -> list[dict[str, Any]]:
    return atlas.universe_lookup(term, limit=limit)


def report(user: str | None = None) -> dict[str, Any]:
    state = engine.snapshot(user)
    workspace = consciousness.snapshot(user)
    cont = continuity.detail(user)
    chrono = chronovisor.timeline(user=user, limit=3)
    universe = atlas.universe_stats(user)
    geometry_scan = geometry.scan()
    persona = nora.snapshot(user)
    model = ownmodel.status()

    thresholds = state.get("thresholds") or {}
    energy = state.get("energy") or {}
    veil = state.get("veil") or {}
    vitruvian = {
        "crossed": bool(state.get("vitruvian_crossed")),
        "gate": state.get("vitruvian_gate"),
        "systems": _term_rows("Vitruvian systems", limit=1),
    }
    voxels = workspace.get("workspace") or []

    checks = [
        _check(
            "engine state is finite",
            all(_finite(state.get(key)) for key in ("coherence", "stability", "tick")),
            "coherence=%s stability=%s tick=%s" % (
                state.get("coherence"), state.get("stability"), state.get("tick")),
        ),
        _check(
            "energy and veil are connected",
            _finite(energy.get("magnitude")) and bool(energy.get("band"))
            and _finite(veil.get("thickness")) and bool(veil.get("phase")),
            "%s %.3f; %s %.3f" % (
                energy.get("band"), float(energy.get("magnitude") or 0.0),
                veil.get("phase"), float(veil.get("thickness") or 0.0)),
        ),
        _check(
            "thresholds expose veil, energy, decay, and voxel limits",
            all(key in thresholds for key in (
                "veil_threshold", "energy_threshold", "worker_temporal_decay",
                "python_temporal_decay", "voxel_limit",
            )),
            ", ".join(sorted(thresholds)),
        ),
        _check(
            "workspace voxels stay bounded",
            len(voxels) <= int(thresholds.get("max_workspace") or 9),
            "voxels=%d" % len(voxels),
        ),
        _check(
            "continuity and PHB share a state",
            bool(cont.get("ok")) and bool(cont.get("engine")),
            "continuity=%s" % (cont.get("score") or {}),
        ),
        _check(
            "chronovisor timeline is readable",
            bool(chrono.get("ok")) and isinstance(chrono.get("events"), list),
            "events=%d" % len(chrono.get("events") or []),
        ),
        _check(
            "Vitruvian view is present",
            "crossed" in vitruvian and bool(vitruvian.get("gate")),
            "crossed=%s gate=%s" % (
                vitruvian.get("crossed"),
                (vitruvian.get("gate") or {}).get("crossed")
                if isinstance(vitruvian.get("gate"), dict) else vitruvian.get("gate"),
            ),
        ),
        _check(
            "atlas universe includes knowledge packs",
            universe.get("pack_entries", 0) > 0 and universe.get("entries", 0) > 0,
            "entries=%d packs=%d words=%d" % (
                universe.get("entries", 0), universe.get("pack_entries", 0),
                universe.get("word_keys", 0)),
        ),
        _check(
            "geometry families and scans are present",
            geometry_scan.get("count", 0) > 0 and len(geometry_scan.get("scan_geometries") or {}) > 0,
            "shapes=%d scans=%d" % (
                geometry_scan.get("count", 0), len(geometry_scan.get("scan_geometries") or {})),
        ),
        _check(
            "modes expose science, maths, coding, and scripture routes",
            len(phb.MODES) >= 12
            and all(_term_rows(term, limit=1) for term in ("science", "maths", "coding", "scriptures")),
            "modes=%d" % len(phb.MODES),
        ),
        _check(
            "persona and Alice continuity are readable",
            bool(persona.get("persona") or persona.get("name"))
            and bool(_term_rows("Alice continuity", limit=1)),
            "persona=%s" % (persona.get("persona") or persona.get("name")),
        ),
    ]

    terms = {}
    missing = []
    for term in REQUIRED_TERMS:
        rows = _term_rows(term, limit=2)
        terms[term] = {
            "count": len(rows),
            "titles": [row.get("title") for row in rows],
            "sources": sorted({row.get("source") for row in rows if row.get("source")}),
        }
        if not rows:
            missing.append(term)
    checks.append(_check(
        "every requested concept resolves in the universal index",
        not missing,
        "missing=" + (", ".join(missing) if missing else "none"),
    ))

    return {
        "ok": all(item["ok"] for item in checks),
        "version": VERSION,
        "user": user or "guest",
        "checks": checks,
        "terms": terms,
        "missing": missing,
        "counts": {
            "atlas_entries": universe.get("entries", 0),
            "pack_entries": universe.get("pack_entries", 0),
            "word_keys": universe.get("word_keys", 0),
            "geometry": geometry_scan.get("count", 0),
            "geometry_scans": len(geometry_scan.get("scan_geometries") or {}),
            "modes": len(phb.MODES),
            "voxels": len(voxels),
            "chronovisor_events": len(chrono.get("events") or []),
        },
        "model": {
            "base_model": (model.get("base_model") or {}).get("id"),
            "ready": model.get("ready"),
            "production_ready": bool((model.get("ready") or {}).get("train")
                                     and (model.get("ready") or {}).get("serve")),
            "dataset": model.get("dataset"),
            "cuda": bool(model.get("cuda")),
            "missing": list(model.get("missing") or []),
            "ondevice_bridge": bool(model.get("ondevice_bridge")),
        },
        "state": {
            "coherence": state.get("coherence"),
            "stability": state.get("stability"),
            "energy": energy,
            "veil": veil,
            "portal": state.get("portal"),
            "thresholds": thresholds,
            "vitruvian": vitruvian,
        },
        "disclosure": DISCLOSURE,
    }


def text(user: str | None = None) -> str:
    data = report(user)
    lines = [
        "VOIDAI CROSS-SURFACE COHERENCE",
        "- user: %s" % data["user"],
        "- wiring status: %s (production model readiness is reported separately)" % (
            "PASS" if data["ok"] else "ATTENTION"),
        "- counts: atlas=%d packs=%d words=%d; geometry=%d/%d; modes=%d; voxels=%d; chronovisor=%d" % (
            data["counts"]["atlas_entries"], data["counts"]["pack_entries"],
            data["counts"]["word_keys"], data["counts"]["geometry"],
            data["counts"]["geometry_scans"], data["counts"]["modes"],
            data["counts"]["voxels"], data["counts"]["chronovisor_events"],
        ),
        "- engine: coherence=%s stability=%s portal=%s" % (
            data["state"]["coherence"], data["state"]["stability"],
            data["state"]["portal"],
        ),
        "- production model: base=%s production_ready=%s cuda=%s dataset=%s missing=%s" % (
            data["model"]["base_model"], data["model"]["production_ready"],
            data["model"]["cuda"], data["model"]["dataset"],
            ", ".join(data["model"]["missing"]) or "none",
        ),
        "",
        "CHECKS",
    ]
    for item in data["checks"]:
        lines.append("- %s: %s%s" % (
            item["name"], "PASS" if item["ok"] else "FAIL",
            (" (" + item["detail"] + ")") if item.get("detail") else "",
        ))
    lines.append("")
    lines.append("CONCEPTS")
    for name, row in data["terms"].items():
        lines.append("- %s: %d match(es)%s" % (
            name, row["count"],
            ("; " + ", ".join(row["titles"][:2])) if row["titles"] else "",
        ))
    lines.append("")
    lines.append(data["disclosure"])
    return "\n".join(lines)


__all__ = ("VERSION", "REQUIRED_TERMS", "DISCLOSURE", "report", "text")
