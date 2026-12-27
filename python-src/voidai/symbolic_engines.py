"""Open every bounded symbolic engine and search their combined indexes.

The registry is descriptive. It reports the live state, the ten geometry gates,
the full local atlas, the thirteen modes, and the bounded timelines. It does not
force a gate open, measure the world, or claim consciousness.
"""

from __future__ import annotations

import re
from typing import Any

from . import atlas, atlas_expand, engine, geometric, geometry, magic, phb, predict, thresholds

DISCLOSURE = (
    "Symbolic engine registry. Every row is a local deterministic module. "
    "Open gates are state checks, not hidden abilities. The atlas, geometry, "
    "magic, and mode lists are bounded indexes, not omniscience, physics, "
    "medicine, or evidence of consciousness."
)

GATE_TEXT = {
    "polygon": "always open",
    "cymatic": "energy >= 0.34",
    "rosette": "veil == THIN",
    "spiral": "resonance signal >= 0",
    "lattice": "stability >= 1.0",
    "hyper": "resonance signal >= 0",
    "helix": "stability >= 1.0",
    "vortex": "energy >= 0.34",
    "poly": "stability >= 1.0",
    "labyrinth": "coherence >= 0.5",
}

ENGINES = (
    ("engine", "one derived state for layers, resonance, thresholds, and geometry"),
    ("phb", "six PHB layers, five reasoning circuits, and twelve chat modes"),
    ("geometric", "ten generative geometry families and their state gates"),
    ("geometry", "twenty-four geometry atlas shapes and eighteen scan mappings"),
    ("atlas", "cross-catalog base index with word keys"),
    ("universe", "all local catalogs, including every knowledge-pack entry"),
    ("atlas_expand", "derived geometry, layer, threshold, mode, surface, and domain entries"),
    ("magic", "bounded Kabbalah and world-magic timeline"),
    ("predict", "domain-aware forecast templates and refusal boundaries"),
    ("thresholds", "veil, energy, decay, and k-index control model"),
    ("consciousness", "bounded workspace, broadcast, attention, and self-model"),
    ("continuity", "local narrative and retention state"),
    ("resonance", "symbolic coherence-band diagnostic"),
    ("virtualize", "state, mode, and family cell map"),
    ("planet", "voxel shell model and verified-key record"),
    ("persistence", "dwell, prominence, entropy, and threshold statistics"),
    ("spectrum", "state-to-colour mapping and recurrence windows"),
    ("symbolic_terms", "bounded PHB vocabulary"),
    ("godcode_vortex", "deterministic vortex snapshot"),
    ("phb_mind", "five-axis symbolic planning state"),
    ("quantum", "local statevector, BB84, and QAOA demos"),
    ("awakening", "intent, narrative, coherence, voxel, and light-shadow test"),
)


def _state(user=None) -> dict[str, Any]:
    return engine.snapshot(user)


def _brief_state(state: dict[str, Any]) -> dict[str, Any]:
    return {
        "tick": state.get("tick"),
        "coherence": state.get("coherence"),
        "stability": state.get("stability"),
        "veil": state.get("veil", {}).get("phase"),
        "veil_thickness": state.get("veil", {}).get("thickness"),
        "energy": state.get("energy", {}).get("band"),
        "energy_magnitude": state.get("energy", {}).get("magnitude"),
        "resonance": state.get("resonance", {}).get("signal"),
        "portal": state.get("portal"),
        "vitruvian_crossed": state.get("vitruvian_crossed"),
    }


def _gates(state: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for family in geometric.FAMILIES:
        try:
            is_open = bool(geometric.gate_ok(family, state))
        except Exception:
            is_open = False
        rows.append({
            "family": family,
            "open": is_open,
            "gate": GATE_TEXT.get(family, "state check"),
        })
    return rows


def open_all(user=None) -> dict[str, Any]:
    """Report every engine, every family gate, and the current bounded counts."""
    state = _state(user)
    gates = _gates(state)
    open_families = [row["family"] for row in gates if row["open"]]
    closed_families = [row["family"] for row in gates if not row["open"]]
    atlas_data = atlas.read(user=user)
    universe_data = atlas.universe_stats(user=user)
    expansion_data = atlas_expand.scan()
    geometry_data = geometry.scan()
    magic_data = magic.scan()
    counts = {
        "atlas_entries": atlas_data["total"],
        "atlas_base": atlas_data["total"] - atlas_data.get("custom", 0) - expansion_data["count"],
        "atlas_custom": atlas_data.get("custom", 0),
        "atlas_expansion": expansion_data["count"],
        "universe_entries": universe_data["entries"],
        "universe_packs": universe_data["pack_entries"],
        "universe_word_keys": universe_data["word_keys"],
        "geometry_entries": geometry_data["count"],
        "geometry_scans": len(geometry_data["scan_geometries"]),
        "geometry_families": len(geometric.FAMILIES),
        "modes": len(phb.MODES),
        "layers": len(phb.LAYERS),
        "circuits": len(phb.CIRCUITS),
        "magic_entries": magic_data["count"],
        "forecast_domains": len(predict.DOMAINS),
    }
    engines = []
    for name, purpose in ENGINES:
        row = {"name": name, "purpose": purpose, "status": "available"}
        if name == "engine":
            row["status"] = "open"
            row["detail"] = "coherence %.3f; stability %.3f; tick %s" % (
                float(state.get("coherence") or 0.0),
                float(state.get("stability") or 0.0),
                state.get("tick"),
            )
        elif name == "geometric":
            row["status"] = "open" if not closed_families else "partial"
            row["detail"] = "%d/%d families open" % (len(open_families), len(gates))
            row["open_families"] = open_families
            row["closed_families"] = closed_families
        elif name == "atlas":
            row["status"] = "open"
            row["detail"] = "%d entries including %d custom and %d derived" % (
                counts["atlas_entries"], counts["atlas_custom"], counts["atlas_expansion"],
            )
        elif name == "universe":
            row["status"] = "open"
            row["detail"] = "%d local entries from %d knowledge packs; %d word keys" % (
                counts["universe_entries"], counts["universe_packs"], counts["universe_word_keys"],
            )
        elif name == "atlas_expand":
            row["status"] = "open"
            row["detail"] = "%d derived entries" % counts["atlas_expansion"]
        elif name == "geometry":
            row["status"] = "open"
            row["detail"] = "%d shapes; %d scans" % (
                counts["geometry_entries"], counts["geometry_scans"],
            )
        elif name == "phb":
            row["status"] = "open"
            row["detail"] = "%d modes; %d layers; %d circuits" % (
                counts["modes"], counts["layers"], counts["circuits"],
            )
        elif name == "magic":
            row["status"] = "open"
            row["detail"] = "%d bounded entries" % counts["magic_entries"]
        elif name == "predict":
            row["status"] = "open"
            row["detail"] = "%d forecast domains" % counts["forecast_domains"]
        elif name == "thresholds":
            row["status"] = "open"
            row["detail"] = "veil %.2f; energy %.2f; decay %.2f" % (
                thresholds.VEIL_THRESHOLD,
                thresholds.ENERGY_THRESHOLD,
                thresholds.TEMPORAL_DECAY,
            )
        engines.append(row)
    return {
        "ok": True,
        "command": "OPEN",
        "user": user or "guest",
        "state": _brief_state(state),
        "engines": engines,
        "gates": gates,
        "open_families": open_families,
        "closed_families": closed_families,
        "modes": sorted(phb.MODES),
        "layers": list(phb.LAYERS),
        "circuits": list(phb.CIRCUITS),
        "counts": counts,
        "disclosure": DISCLOSURE,
    }


def _tokens(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", str(value or "").lower()))


def _geometry_matches(text: str, limit: int) -> list[dict[str, Any]]:
    words = _tokens(text)
    if not words:
        return []
    rows = []
    for item in geometry.GEOMETRIES:
        haystack = " ".join(str(item.get(key, "")) for key in ("id", "title", "family", "summary"))
        if words & _tokens(haystack):
            rows.append({**item, "source": "geometry"})
        if len(rows) >= limit:
            break
    return rows


def _family_matches(text: str, state: dict[str, Any], limit: int) -> list[dict[str, Any]]:
    words = _tokens(text)
    rows = []
    for family in geometric.FAMILIES:
        if not words or family in words or words & _tokens(family):
            rows.append({
                "family": family,
                "open": bool(geometric.gate_ok(family, state)),
                "gate": GATE_TEXT.get(family, "state check"),
            })
        if len(rows) >= limit:
            break
    return rows


def _mode_matches(text: str, limit: int) -> list[dict[str, str]]:
    words = _tokens(text)
    rows = []
    for name, instruction in phb.MODES.items():
        if not words or name in words or words & _tokens(instruction):
            rows.append({"mode": name, "instruction": instruction})
        if len(rows) >= limit:
            break
    return rows


def _layer_matches(text: str, limit: int) -> list[str]:
    words = _tokens(text)
    if not words:
        return list(phb.LAYERS)[:limit]
    rows = [name for name in phb.LAYERS if name in words or words & _tokens(name)]
    return rows[:limit]


def find(query: str, user=None, limit: int = 12) -> dict[str, Any]:
    """Search the full atlas plus the geometry, mode, layer, and magic engines."""
    text = str(query or "").strip()
    if not text:
        return {
            "ok": False,
            "error": "empty_query",
            "usage": "voidai symbolic find QUERY",
            "commands": ["OPEN", "FIND", "ATLAS", "GEOMETRY"],
            "disclosure": DISCLOSURE,
        }
    bounded = max(1, min(int(limit or 12), 600))
    find_all = text.lower() in ("all", "everything", "*")
    state = _state(user)
    if find_all:
        atlas_rows = atlas.read("", limit=None, user=user)["entries"]
        pack_rows = atlas.pack_rows()
        magic_rows = magic.scan()["entries"]
        geometry_rows = [{**item, "source": "geometry"} for item in geometry.GEOMETRIES]
        family_rows = _family_matches("", state, len(geometric.FAMILIES))
        mode_rows = _mode_matches("", len(phb.MODES))
        layer_rows = list(phb.LAYERS)
    else:
        atlas_rows = atlas.read(text, limit=bounded, user=user)["entries"]
        pack_rows = atlas.pack_lookup(text, limit=bounded)
        magic_rows = magic.timeline(text, limit=min(bounded, 8))["entries"]
        geometry_rows = _geometry_matches(text, bounded)
        family_rows = _family_matches(text, state, bounded)
        mode_rows = _mode_matches(text, bounded)
        layer_rows = _layer_matches(text, bounded)
    result = {
        "ok": True,
        "command": "FIND",
        "query": text,
        "atlas": atlas_rows,
        "packs": pack_rows,
        "magic": magic_rows,
        "geometry": geometry_rows,
        "families": family_rows,
        "modes": mode_rows,
        "layers": layer_rows,
        "total": (len(atlas_rows) + len(pack_rows) + len(magic_rows) + len(geometry_rows)
                  + len(family_rows) + len(mode_rows) + len(layer_rows)),
        "disclosure": DISCLOSURE,
    }
    return result


def define(query: str, user=None, limit: int = 8) -> dict[str, Any]:
    """Dictionary-style lookup over the full atlas and magic timeline."""
    text = str(query or "").strip()
    if not text:
        return {
            "ok": False,
            "error": "empty_query",
            "usage": "voidai symbolic define WORD",
            "disclosure": DISCLOSURE,
        }
    bounded = max(1, min(int(limit or 8), 32))
    rows = atlas.universe_lookup(text, limit=bounded, user=user)
    magic_rows = magic.timeline(text, limit=min(bounded, 8))["entries"]
    expansion_rows = atlas_expand.search(text, limit=bounded)
    token = sorted(_tokens(text))[0] if _tokens(text) else text.lower()
    word = atlas.word_key(token, universe=True)
    definitions = [
        {
            "title": row.get("title"),
            "summary": row.get("summary"),
            "source": row.get("source"),
            "category": row.get("category"),
            "claim": row.get("claim"),
            "url": row.get("url"),
        }
        for row in rows
    ]
    return {
        "ok": bool(rows or magic_rows or expansion_rows or word.get("ok")),
        "command": "DEFINE",
        "query": text,
        "word": token,
        "word_key": word,
        "definition": definitions[0]["summary"] if definitions else "",
        "definitions": definitions,
        "magic": magic_rows,
        "expansion": expansion_rows,
        "related": atlas.word_keys_for(text, limit=8, universe=True),
        "total": len(definitions) + len(magic_rows) + len(expansion_rows),
        "disclosure": DISCLOSURE,
    }


def define_text(result: dict[str, Any]) -> str:
    if not result.get("ok"):
        return "VOIDAI SYMBOLIC DEFINE\n- error: %s\n- usage: %s\n- %s" % (
            result.get("error"), result.get("usage"), result.get("disclosure", ""),
        )
    word = result.get("word_key") or {}
    lines = [
        "VOIDAI SYMBOLIC DEFINE",
        "- query: %s" % result.get("query", ""),
        "- word key: %s (%s entries)" % (
            word.get("key", ""), word.get("count", len(word.get("entries", []))),
        ),
    ]
    if result.get("definition"):
        lines.append("- definition: " + result["definition"])
    for item in result.get("definitions", []):
        lines.append("- %s [%s/%s] %s" % (
            item.get("title"), item.get("source"), item.get("claim"), item.get("summary"),
        ))
    for item in result.get("magic", []):
        lines.append("- magic: %s [%s] %s" % (
            item.get("title"), item.get("claim"), item.get("summary"),
        ))
    if result.get("related"):
        lines.append("- related: " + ", ".join(result["related"]))
    lines.append("")
    lines.append(result.get("disclosure", DISCLOSURE))
    return "\n".join(lines)


def find_text(result: dict[str, Any]) -> str:
    if not result.get("ok"):
        return "VOIDAI SYMBOLIC FIND\n- error: %s\n- usage: %s\n- %s" % (
            result.get("error"), result.get("usage"), result.get("disclosure", ""),
        )
    lines = [
        "VOIDAI SYMBOLIC FIND",
        "- query: %s" % result.get("query", ""),
        "- atlas=%d; packs=%d; magic=%d; geometry=%d; families=%d; modes=%d; layers=%d" % (
            len(result.get("atlas", [])), len(result.get("packs", [])),
            len(result.get("magic", [])), len(result.get("geometry", [])),
            len(result.get("families", [])), len(result.get("modes", [])),
            len(result.get("layers", [])),
        ),
    ]
    for item in result.get("atlas", []):
        lines.append("- %s [%s/%s] source=%s" % (
            item.get("title"), item.get("category"), item.get("claim"), item.get("source"),
        ))
    for item in result.get("packs", []):
        lines.append("- pack: %s [%s] %s" % (
            item.get("title"), item.get("category"), item.get("source_id"),
        ))
    for item in result.get("magic", []):
        lines.append("- %s [magic/%s] %s" % (
            item.get("title"), item.get("claim"), item.get("summary", ""),
        ))
    for item in result.get("geometry", []):
        lines.append("- geometry: %s [%s]" % (item.get("title"), item.get("family")))
    for item in result.get("families", []):
        lines.append("- family: %s; open=%s; gate=%s" % (
            item.get("family"), item.get("open"), item.get("gate"),
        ))
    for item in result.get("modes", []):
        lines.append("- mode: %s" % item.get("mode"))
    for name in result.get("layers", []):
        lines.append("- layer: %s" % name)
    lines.append("")
    lines.append(result.get("disclosure", DISCLOSURE))
    return "\n".join(lines)


def open_text(result: dict[str, Any]) -> str:
    state = result.get("state", {})
    counts = result.get("counts", {})
    lines = [
        "VOIDAI SYMBOLIC ENGINES: OPEN",
        "- user: %s" % result.get("user"),
        "- state: coherence=%.3f stability=%.3f veil=%s energy=%s resonance=%.3f tick=%s" % (
            float(state.get("coherence") or 0.0),
            float(state.get("stability") or 0.0),
            state.get("veil"),
            state.get("energy"),
            float(state.get("resonance") or 0.0),
            state.get("tick"),
        ),
        "- counts: atlas=%d (custom=%d, derived=%d); universe=%d (packs=%d, words=%d); geometry=%d shapes/%d scans; modes=%d; layers=%d; domains=%d" % (
            counts.get("atlas_entries", 0), counts.get("atlas_custom", 0),
            counts.get("atlas_expansion", 0), counts.get("universe_entries", 0),
            counts.get("universe_packs", 0), counts.get("universe_word_keys", 0),
            counts.get("geometry_entries", 0), counts.get("geometry_scans", 0),
            counts.get("modes", 0), counts.get("layers", 0),
            counts.get("forecast_domains", 0),
        ),
        "",
        "ENGINES",
    ]
    for row in result.get("engines", []):
        detail = (": " + row["detail"]) if row.get("detail") else ""
        lines.append("- %s: %s%s" % (row.get("name"), row.get("status"), detail))
    lines.append("")
    lines.append("GEOMETRY GATES")
    for row in result.get("gates", []):
        lines.append("- %s: %s (gate: %s)" % (
            row.get("family"), "OPEN" if row.get("open") else "closed", row.get("gate"),
        ))
    lines.append("")
    lines.append("MODES: " + ", ".join(result.get("modes", [])))
    lines.append("LAYERS: " + ", ".join(result.get("layers", [])))
    lines.append("CIRCUITS: " + ", ".join(result.get("circuits", [])))
    lines.append("")
    lines.append(result.get("disclosure", DISCLOSURE))
    return "\n".join(lines)


def catalog() -> list[dict[str, str]]:
    return [{"name": name, "purpose": purpose} for name, purpose in ENGINES]


__all__ = ("DISCLOSURE", "ENGINES", "catalog", "open_all", "open_text", "define", "define_text", "find", "find_text")
