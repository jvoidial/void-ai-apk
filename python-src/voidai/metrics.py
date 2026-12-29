"""Bounded registry of symbolic metric keys and live values.

The keys are retrieval labels for VOIDAI's control and visualization model.
They are not physical constants, passwords, or hidden unlocks.
"""

from __future__ import annotations

import re
from typing import Any

from . import consciousness, engine, geometry, godcode_vortex, isotopes, markov, phb, resonance, thresholds, virtualize

DISCLOSURE = (
    "Symbolic metric registry. Coherence, persistence, energy, veil, voxels, "
    "thresholds, decay, k-index, k-space, resonance, shadow triangle, light "
    "ratio, light-ratio decay, geometry, Schumann reference, and Vitruvian "
    "values are local control and visualization metrics. Schumann modes are "
    "physical Earth-ionosphere references, not brainwaves. None of this is "
    "physical energy, consciousness, sentience, or omniscience."
)

DOC_URL = "https://github.com/jvoidial/void-ai-apk/blob/main/docs/METRICS.md"

KEYS: tuple[dict[str, Any], ...] = (
    {
        "id": "coherence",
        "key": "metric:coherence",
        "title": "Coherence",
        "summary": "The PHB coherence layer and the metacognitive mean salience of the top workspace items.",
        "formula": "layer coherence in [0,1]; meta coherence = mean(top 3 salience)",
        "range": "[0,1]",
        "source": "phb.LAYERS; consciousness.metacognition",
        "keywords": ("coherence", "layer", "metacognition", "salience"),
    },
    {
        "id": "coherence-persistence",
        "key": "metric:coherence_persistence",
        "title": "Coherence persistence",
        "summary": "How much workspace energy remains active across cycles: mean voxel energy, active voxel count, and narrative items.",
        "formula": "mean_voxel_energy; active_voxels = count(energy >= 0.34); narrative_items",
        "range": "[0,1] for mean energy; counts are integers",
        "source": "consciousness.snapshot",
        "keywords": ("coherence persistence", "persistence", "voxels", "energy", "narrative"),
    },
    {
        "id": "energy",
        "key": "metric:energy",
        "title": "Energy",
        "summary": "A bounded salience value attached to each workspace item. It fades by temporal decay every cycle.",
        "formula": "energy = salience in [0,1]; next = energy * 0.82",
        "range": "[0,1]",
        "source": "consciousness.cycle",
        "keywords": ("energy", "salience", "workspace", "voxel", "decay"),
    },
    {
        "id": "energy-threshold",
        "key": "metric:energy_threshold",
        "title": "Energy threshold",
        "summary": "The minimum energy for a workspace item to remain active.",
        "formula": "ENERGY_THRESHOLD = 0.34",
        "range": "0.34",
        "source": "thresholds.ENERGY_THRESHOLD",
        "keywords": ("energy threshold", "threshold", "voxels", "active"),
    },
    {
        "id": "veil",
        "key": "metric:veil",
        "title": "Veil",
        "summary": "The symbolic broadcast threshold. The top workspace item crosses only when its energy reaches the veil.",
        "formula": "crossed = top_energy >= 0.58",
        "range": "0.58",
        "source": "thresholds.VEIL_THRESHOLD",
        "keywords": ("veil", "threshold", "broadcast", "attention"),
    },
    {
        "id": "veil-state",
        "key": "metric:veil_state",
        "title": "Veil state",
        "summary": "Live cycle, energy, coherence, narrative, veil threshold, crossing flag, attention, and k-index.",
        "formula": "thresholds.veil_state(user)",
        "range": "bounded state object",
        "source": "thresholds.veil_state",
        "keywords": ("veil state", "state", "attention", "crossed", "k index"),
    },
    {
        "id": "state",
        "key": "metric:state",
        "title": "Symbolic state",
        "summary": "A bounded snapshot of cycle, workspace, broadcast, attention, self-model, metacognition, and narrative.",
        "formula": "consciousness.snapshot(user)",
        "range": "bounded state object",
        "source": "consciousness.snapshot",
        "keywords": ("state", "snapshot", "workspace", "narrative", "self model"),
    },
    {
        "id": "voxel",
        "key": "metric:voxel",
        "title": "Voxel",
        "summary": "A bounded workspace slot holding a symbol, content, salience, energy, and source.",
        "formula": "workspace item; not physical volume",
        "range": "bounded slot",
        "source": "consciousness.cycle",
        "keywords": ("voxel", "voxels", "workspace", "slot", "symbol"),
    },
    {
        "id": "voxel-limit",
        "key": "metric:voxel_limit",
        "title": "Voxel limit",
        "summary": "The maximum number of workspace voxels kept after each cycle.",
        "formula": "VOXEL_LIMIT = 3",
        "range": "3",
        "source": "consciousness.VOXEL_LIMIT",
        "keywords": ("voxel limit", "voxels", "workspace", "limit"),
    },
    {
        "id": "active-voxels",
        "key": "metric:active_voxels",
        "title": "Active voxels",
        "summary": "The count of workspace voxels at or above the energy threshold.",
        "formula": "count(energy >= 0.34)",
        "range": "0..9",
        "source": "consciousness.snapshot",
        "keywords": ("active voxels", "voxels", "energy", "threshold"),
    },
    {
        "id": "mean-voxel-energy",
        "key": "metric:mean_voxel_energy",
        "title": "Mean voxel energy",
        "summary": "The mean energy across the active workspace voxels.",
        "formula": "sum(energy) / count(voxels)",
        "range": "[0,1]",
        "source": "consciousness.snapshot",
        "keywords": ("mean voxel energy", "voxels", "energy", "coherence persistence"),
    },
    {
        "id": "temporal-decay",
        "key": "metric:temporal_decay",
        "title": "Temporal decay",
        "summary": "The per-cycle workspace energy multiplier.",
        "formula": "next_energy = energy * 0.82",
        "range": "0.82",
        "source": "thresholds.TEMPORAL_DECAY",
        "keywords": ("temporal decay", "decay", "energy", "cycle"),
    },
    {
        "id": "detrium-decay",
        "key": "metric:detrium_decay",
        "title": "Detrium decay",
        "summary": "A coined label for the same symbolic temporal decay. It is not a particle or nuclear measurement.",
        "formula": "DETRIUM_DECAY = 0.82; after 3 cycles about 55% remains",
        "range": "0.82",
        "source": "consciousness.DETRIUM_DECAY",
        "keywords": ("detrium", "decay", "temporal", "symbolic"),
    },
    {
        "id": "k-index",
        "key": "metric:k_index",
        "title": "k-index",
        "summary": "A bounded composite of energy, coherence, narrative, and decay.",
        "formula": "0.45*energy + 0.35*coherence + 0.20*narrative, scaled by 0.5 + 0.5*decay",
        "range": "[0,1]",
        "source": "thresholds.k_index",
        "keywords": ("k index", "k-index", "energy", "coherence", "narrative", "decay"),
    },
    {
        "id": "k-space",
        "key": "metric:k_space",
        "title": "k-space",
        "summary": "A VOIDAI symbolic state-space label. Physics k-space is reciprocal space and is separate.",
        "formula": "symbolic state-space label; not a physical dimension",
        "range": "label",
        "source": "theory",
        "keywords": ("k space", "k-space", "state space", "reciprocal space"),
    },
    {
        "id": "attention",
        "key": "metric:attention",
        "title": "Attention",
        "summary": "Workspace focus, breadth, competition, veil, and crossing flag.",
        "formula": "breadth = min(1, workspace/9); competition = top - second",
        "range": "[0,1]",
        "source": "consciousness.cycle",
        "keywords": ("attention", "focus", "breadth", "competition", "veil"),
    },
    {
        "id": "broadcast",
        "key": "metric:broadcast",
        "title": "Broadcast",
        "summary": "The top workspace item when its energy reaches the veil threshold.",
        "formula": "broadcast = top if top_energy >= 0.58 else none",
        "range": "item or none",
        "source": "consciousness.cycle",
        "keywords": ("broadcast", "veil", "workspace", "attention"),
    },
    {
        "id": "narrative",
        "key": "metric:narrative",
        "title": "Narrative",
        "summary": "A bounded thread of broadcast events kept across cycles.",
        "formula": "narrative[-24:]",
        "range": "0..24 items",
        "source": "consciousness.cycle",
        "keywords": ("narrative", "thread", "continuity", "broadcast"),
    },
    {
        "id": "self-model",
        "key": "metric:self_model",
        "title": "Self-model",
        "summary": "A bounded identity, role, mode, confidence, focus, capabilities, and limits record.",
        "formula": "confidence = 0.55 + 0.2*(1-uncertainty) + 0.1*coherence - 0.15*conflict",
        "range": "[0,1] for confidence",
        "source": "consciousness.cycle",
        "keywords": ("self model", "identity", "confidence", "mode"),
    },
    {
        "id": "metacognition",
        "key": "metric:metacognition",
        "title": "Metacognition",
        "summary": "Uncertainty, conflict, coherence, and bounded checks for the current turn.",
        "formula": "uncertainty, conflict, coherence in [0,1]",
        "range": "[0,1]",
        "source": "consciousness._metacognition",
        "keywords": ("metacognition", "uncertainty", "conflict", "coherence"),
    },
    {
        "id": "resonance",
        "key": "metric:resonance",
        "title": "Resonance",
        "summary": "A bounded coherence score across layers, narrative, attention, persistence, threshold, and grounding.",
        "formula": "0.25*layer_coherence + 0.20*narrative_consistency + 0.15*attention + 0.15*persistence + 0.15*threshold + 0.10*grounding",
        "range": "[0,1]",
        "source": "resonance.score",
        "keywords": ("resonance", "coherence", "persistence", "attention", "grounding"),
    },
    {
        "id": "resonance-persistence",
        "key": "metric:resonance_persistence",
        "title": "Resonance persistence",
        "summary": "The continuity component of resonance: turns divided by 12, clamped.",
        "formula": "persistence = clamp(turns / 12)",
        "range": "[0,1]",
        "source": "resonance.score",
        "keywords": ("resonance persistence", "persistence", "turns", "continuity"),
    },
    {
        "id": "vitruvian",
        "key": "metric:vitruvian",
        "title": "Vitruvian",
        "summary": "Six symbolic PHB layers, mean, spread, symmetry, k-index, and thresholds.",
        "formula": "symmetry = 1 - (max(layers) - min(layers))",
        "range": "[0,1]",
        "source": "thresholds.vitruvian",
        "keywords": ("vitruvian", "layers", "symmetry", "geometry"),
    },
    {
        "id": "symmetry",
        "key": "metric:symmetry",
        "title": "Symmetry",
        "summary": "The Vitruvian layer balance score.",
        "formula": "1 - (max(layer) - min(layer))",
        "range": "[0,1]",
        "source": "thresholds.vitruvian",
        "keywords": ("symmetry", "vitruvian", "balance", "layers"),
    },
    {
        "id": "vitruvian-threshold",
        "key": "metric:vitruvian_threshold",
        "title": "Vitruvian threshold",
        "summary": "The symbolic crossing rule for coherence and stability.",
        "formula": "crossed = coherence >= 0.93 and stability >= 0.80",
        "range": "0.93 / 0.80",
        "source": "consciousness.detail",
        "keywords": ("vitruvian threshold", "coherence", "stability", "crossed"),
    },
    {
        "id": "threshold",
        "key": "metric:threshold",
        "title": "Threshold",
        "summary": "The veil, energy, temporal decay, voxel, and Vitruvian limits in one registry.",
        "formula": "veil=0.58; energy=0.34; decay=0.82; voxels=3; vitruvian=0.93/0.80",
        "range": "bounded",
        "source": "thresholds; consciousness",
        "keywords": ("threshold", "thresholds", "veil", "energy", "decay", "voxels"),
    },
    {
        "id": "temporal-resonance",
        "key": "metric:temporal_resonance",
        "title": "Temporal resonance",
        "summary": "A symbolic echo of recent workspace state across cycles, not physical resonance.",
        "formula": "bounded recent-state echo",
        "range": "label",
        "source": "consciousness.cycle",
        "keywords": ("temporal resonance", "echo", "cycles", "decay"),
    },
    {
        "id": "mode",
        "key": "metric:mode",
        "title": "Mode",
        "summary": "The active PHB mode and its circuit mapping.",
        "formula": "one of 13 modes",
        "range": "mode name",
        "source": "phb.MODES; phb.MODE_CIRCUITS",
        "keywords": ("mode", "circuit", "phb", "routing"),
    },
    {
        "id": "shadow-triangle",
        "key": "metric:shadow_triangle",
        "title": "Shadow triangle",
        "summary": "Three symbolic shadows: 1-coherence, 1-energy, and 1-veil. The triangle area uses Heron's formula.",
        "formula": "shadows = (1-coherence, 1-energy, 1-veil); area = Heron(shadows)",
        "range": "[0,1] per shadow; area in [0,1]",
        "source": "geometry.shadow_triangle",
        "keywords": ("shadow triangle", "shadow", "triangle", "coherence", "energy", "veil"),
    },
    {
        "id": "light-ratio",
        "key": "metric:light_ratio",
        "title": "Light ratio",
        "summary": "A symbolic ratio of light to light plus shadow, derived from the shadow triangle.",
        "formula": "light = 1 - mean(shadows); light_ratio = light / (light + mean(shadows))",
        "range": "[0,1]",
        "source": "geometry.shadow_triangle",
        "keywords": ("light ratio", "light", "shadow", "ratio", "triangle"),
    },
    {
        "id": "light-ratio-decay",
        "key": "metric:light_ratio_decay",
        "title": "Light ratio decay",
        "summary": "The light ratio multiplied by temporal decay over a bounded cycle count.",
        "formula": "light_ratio * decay^cycles",
        "range": "[0,1]",
        "source": "geometry.shadow_triangle",
        "keywords": ("light ratio decay", "light", "decay", "cycles", "shadow"),
    },
    {
        "id": "schumann",
        "key": "metric:schumann",
        "title": "Schumann resonance",
        "summary": "Measured Earth-ionosphere cavity resonances around 7.83, 14.3, 20.8, 27.3, and 33.8 Hz. Physical reference, not brainwaves or consciousness.",
        "formula": "modes: 7.83, 14.3, 20.8, 27.3, 33.8 Hz",
        "range": "7.83-33.8 Hz",
        "source": "geometry.SCHUMANN_MODES",
        "keywords": ("schumann", "schummon", "resonance", "hz", "earth", "ionosphere"),
    },
    {
        "id": "geometry",
        "key": "metric:geometry",
        "title": "Symbolic geometry",
        "summary": "A catalog of point, line, triangle, platonic solids, torus, lattice, network, fractal, tesseract, penteract, and related shapes.",
        "formula": "24 bounded geometry families",
        "range": "0D-5D labels",
        "source": "geometry.GEOMETRIES",
        "keywords": ("geometry", "geometries", "shape", "tesseract", "penteract", "simplex", "torus"),
    },
    {
        "id": "scan-geometry",
        "key": "metric:scan_geometry",
        "title": "Scan geometry",
        "summary": "The geometry labels attached to every aggregate scan section, such as atlas, earth, temples, codex, consciousness, and resonance.",
        "formula": "SCAN_GEOMETRY mapping",
        "range": "18 scan sections",
        "source": "geometry.SCAN_GEOMETRY",
        "keywords": ("scan geometry", "all geometries", "scan shapes", "atlas geometry", "temple geometry"),
    },
    {
        "id": "atomic-weights",
        "key": "metric:atomic_weights",
        "title": "Atomic weights index",
        "summary": "Element and isotope coverage behind the published standard atomic-weight and half-life reference.",
        "formula": "count(ATOMIC_WEIGHTS); count(ISOTOPES)",
        "range": "counts are integers",
        "source": "isotopes.weights; isotopes.scan",
        "keywords": ("atomic weight", "atomic weights", "element", "isotope", "periodic table", "chemistry"),
    },
    {
        "id": "markov-links",
        "key": "metric:markov_links",
        "title": "Markov chain links",
        "summary": "A 13-state chain over the modes: link count, entropy rate in bits, and the stationary distribution.",
        "formula": "w(i,j) = 1/(1+|i-j|), row-normalized; entropy from markov.entropy_rate",
        "range": "links are integers; entropy >= 0 bits; each row sums to 1",
        "source": "markov.entropy_rate over phb.MODES",
        "keywords": ("markov", "chainlink", "chain link", "transition", "entropy", "stationary"),
    },
    {
        "id": "deterministic-energy",
        "key": "metric:deterministic_energy",
        "title": "Deterministic energy",
        "summary": "The energy band of one fixed balanced state, so the same input always yields the same energy value.",
        "formula": "magnitude = |c * (1 + r)| at c = 0.93, r = 0.80",
        "range": "magnitude >= 0; band LOW, MID, or HIGH",
        "source": "godcode_vortex.energy",
        "keywords": ("deterministic energy", "energy band", "fixed point", "repeatable", "deterministic"),
    },
    {
        "id": "mode-geometry",
        "key": "metric:mode_geometry",
        "title": "Mode geometry index",
        "summary": "All 13 modes against the lens families, with per-mode coherence, stability, signal, energy, veil, and gain.",
        "formula": "virtualize.lens(engine.step(user), mode) for every mode; cells from virtualize.matrix",
        "range": "13 modes, 10 lens families",
        "source": "virtualize.lens; virtualize.matrix",
        "keywords": ("mode geometry", "13 modes", "lens", "family", "matrix", "mode index"),
    },
    {
        "id": "atlas-index",
        "key": "metric:atlas_index",
        "title": "Atlas index",
        "summary": "Counts for the atlas index over books, records, manuscripts, paintings, scrolls, temples, portals, layers, and word keys.",
        "formula": "atlas.index: entries, categories, claims, word keys",
        "range": "counts are integers",
        "source": "atlas.index",
        "keywords": ("atlas", "atlas index", "entries", "categories", "word keys"),
    },
)


def _tokens(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", str(value or "").lower()))


def _content_words(value: str) -> set[str]:
    return {token for token in _tokens(value) if len(token) >= 3}


def _lookup_words(value: str) -> set[str]:
    words = _content_words(value)
    expanded = set(words)
    for token in words:
        if token.endswith("ies") and len(token) > 4:
            expanded.add(token[:-3] + "y")
        if token.endswith("es") and len(token) > 4:
            expanded.add(token[:-2])
        if token.endswith("s") and len(token) > 3:
            expanded.add(token[:-1])
    return expanded


def lookup(query: str, limit: int = 6, min_score: int = 4) -> list[dict[str, Any]]:
    needle = str(query or "").strip().lower()
    if not needle:
        return []
    query_tokens = _lookup_words(needle)
    ranked = []
    for item in KEYS:
        title = item["title"].lower()
        score = 0
        if needle == title or needle == item["key"]:
            score += 30
        elif needle in title or needle in item["key"]:
            score += 15
        score += 4 * len(query_tokens & _lookup_words(title))
        score += 2 * len(query_tokens & _lookup_words(" ".join(item["keywords"])))
        score += 1 * len(query_tokens & _lookup_words(item["summary"]))
        if score >= min_score:
            ranked.append((score, item))
    ranked.sort(key=lambda pair: (-pair[0], pair[1]["title"]))
    return [item for _, item in ranked[:limit]]


def get(key: str) -> dict[str, Any] | None:
    needle = str(key or "").strip().lower()
    for item in KEYS:
        if needle in (item["key"].lower(), item["id"].lower(), item["title"].lower()):
            return item
    return None


def _atlas_entries() -> int:
    from . import atlas

    return int((atlas.scan() or {}).get("count") or 0)


def mode_chain() -> dict[str, Any]:
    """The deterministic 13-state mode chain, its link count, and entropy rate."""
    modes = list(phb.MODES)
    size = len(modes)
    matrix = [[1.0 / (1.0 + abs(i - j)) for j in range(size)] for i in range(size)]
    matrix = [[value / sum(row) for value in row] for row in matrix]
    rates = markov.entropy_rate(matrix)
    return {
        "states": size,
        "links": sum(1 for row in matrix for value in row if value > 0.0),
        "entropy_bits": round(float(rates.get("entropy_rate_bits") or 0.0), 4),
        "stationary": [round(float(value), 4) for value in rates.get("distribution") or []],
    }


def mode_index(user=None) -> list[dict[str, Any]]:
    """One row per mode: its geometry profile and live symbolic values."""
    state = engine.step(user=user)
    cells = (virtualize.matrix() or {}).get("cells") or {}
    rows = []
    for mode in phb.MODES:
        lens = virtualize.lens(state, mode)
        family_cells = cells.get(mode) or {}
        rows.append({
            "mode": mode,
            "tick": lens.get("tick"),
            "coherence": round(float(lens.get("coherence") or 0.0), 4),
            "stability": round(float(lens.get("stability") or 0.0), 4),
            "signal": round(float((lens.get("resonance") or {}).get("signal") or 0.0), 4),
            "energy": round(float((lens.get("energy") or {}).get("magnitude") or 0.0), 4),
            "veil": (lens.get("veil") or {}).get("phase", ""),
            "crosses_veil": float((lens.get("energy") or {}).get("magnitude") or 0.0)
            >= thresholds.VEIL_THRESHOLD,
            "energy_next": round(
                float((lens.get("energy") or {}).get("magnitude") or 0.0)
                * thresholds.TEMPORAL_DECAY, 4),
            "active_voxel": float((lens.get("energy") or {}).get("magnitude") or 0.0)
            >= thresholds.ENERGY_THRESHOLD,
            "gain": float(lens.get("gain") or 0.0),
            "axes": list(lens.get("axes") or ()),
            "families_open": sum(
                1 for cell in family_cells.values()
                if int((cell or {}).get("open") or 0) > 1
            ),
            "families_total": len(family_cells),
        })
    return rows


def index_text(user=None) -> str:
    rows = mode_index(user)
    chain = mode_chain()
    lines = [
        "VOIDAI MODE INDEX (symbolic, 13 modes)",
        "- modes: %d; lens families: %d" % (
            len(rows), max((row["families_total"] for row in rows), default=0)),
        "- mode chain: states=%d links=%d entropy=%.4f bits" % (
            chain["states"], chain["links"], chain["entropy_bits"]),
    ]
    for row in rows:
        lines.append(
            "  %-9s coherence=%.2f stability=%.2f signal=%.2f energy=%.2f "
            "next=%.2f active=%s veil=%-11s crossed=%s gain=%.2f axes=%s open=%d/%d"
            % (row["mode"], row["coherence"], row["stability"], row["signal"],
               row["energy"], row["energy_next"],
               "yes" if row["active_voxel"] else "no", row["veil"],
               "yes" if row["crosses_veil"] else "no", row["gain"],
               ",".join(row["axes"]) or "-", row["families_open"], row["families_total"])
        )
    lines.append(DISCLOSURE)
    return "\n".join(lines)


def scan(user=None) -> dict[str, Any]:
    veil = thresholds.veil_state(user)
    vit = thresholds.vitruvian(user)
    workspace = consciousness.snapshot(user)
    res = resonance.score(user)
    energies = [
        float(item.get("energy", item.get("salience", 0.0)))
        for item in workspace.get("workspace") or []
        if isinstance(item, dict)
    ]
    active = sum(1 for value in energies if value >= thresholds.ENERGY_THRESHOLD)
    mean_energy = sum(energies) / len(energies) if energies else 0.0
    shadow = geometry.shadow_triangle(
        veil.get("coherence", 0.0), veil.get("energy", 0.0),
        thresholds.VEIL_THRESHOLD, thresholds.TEMPORAL_DECAY, 3,
    )
    schumann_data = geometry.schumann()
    geometry_data = geometry.scan()
    atomic = isotopes.scan()
    chain = mode_chain()
    return {
        "ok": True,
        "keys": len(KEYS),
        "live": {
            "cycle": veil.get("cycle", 0),
            "energy": veil.get("energy", 0.0),
            "coherence": veil.get("coherence", 0.0),
            "narrative": veil.get("narrative", 0.0),
            "veil_threshold": thresholds.VEIL_THRESHOLD,
            "crossed": veil.get("crossed", False),
            "energy_threshold": thresholds.ENERGY_THRESHOLD,
            "temporal_decay": thresholds.TEMPORAL_DECAY,
            "detrium_decay": consciousness.DETRIUM_DECAY,
            "voxel_limit": consciousness.VOXEL_LIMIT,
            "voxels": len(energies),
            "active_voxels": active,
            "mean_voxel_energy": round(mean_energy, 4),
            "k_index": veil.get("k_index", 0.0),
            "resonance": res.get("score", 0.0),
            "resonance_band": res.get("band", ""),
            "symmetry": vit.get("symmetry", 0.0),
            "vitruvian_k_index": vit.get("k_index", 0.0),
            "attention": veil.get("attention") or {},
            "metacognition": workspace.get("metacognition") or {},
            "shadow_triangle": shadow["shadows"],
            "shadow_triangle_area": shadow["triangle_area"],
            "shadow_ratio": shadow["shadow_ratio"],
            "light": shadow["light"],
            "light_ratio": shadow["light_ratio"],
            "light_ratio_decay": shadow["light_ratio_decay"],
            "schumann_fundamental_hz": schumann_data["fundamental_hz"],
            "schumann_modes": schumann_data["modes"],
            "geometry_count": geometry_data["count"],
            "scan_geometries": len(geometry_data["scan_geometries"]),
            "atomic_isotopes": atomic["count"],
            "atomic_weights": atomic.get("atomic_weights", 0),
            "markov_states": chain["states"],
            "markov_links": chain["links"],
            "markov_entropy_bits": chain["entropy_bits"],
            "deterministic_energy": godcode_vortex.energy(0.93, 0.80)["magnitude"],
            "deterministic_energy_band": godcode_vortex.energy(0.93, 0.80)["band"],
            "mode_count": len(phb.MODES),
            "atlas_entries": _atlas_entries(),
        },
        "resonance_components": res.get("components") or {},
        "disclosure": DISCLOSURE,
    }


def audit(user=None) -> dict[str, Any]:
    data = scan(user)
    keys = [item["key"] for item in KEYS]
    ids = [item["id"] for item in KEYS]
    invalid = []
    if len(keys) != len(set(keys)) or len(ids) != len(set(ids)):
        invalid.append("duplicate-key")
    for item in KEYS:
        if not item["key"].startswith("metric:"):
            invalid.append(item["key"])
        if not item["formula"].strip() or not item["source"].strip():
            invalid.append(item["key"])
    live = data["live"]
    bounded = (
        "energy", "coherence", "narrative", "k_index", "resonance",
        "symmetry", "vitruvian_k_index", "mean_voxel_energy",
        "shadow_triangle_area", "shadow_ratio", "light", "light_ratio",
        "light_ratio_decay",
    )
    for name in bounded:
        value = float(live.get(name, 0.0))
        if not 0.0 <= value <= 1.0:
            invalid.append("out-of-range:" + name)
    if int(live.get("atomic_weights", 0)) < 50:
        invalid.append("atomic-weights-too-small")
    if int(live.get("markov_links", 0)) != int(live.get("markov_states", 0)) ** 2:
        invalid.append("markov-links-incomplete")
    deterministic = godcode_vortex.energy(0.93, 0.80)["magnitude"]
    if float(live.get("deterministic_energy", 0.0)) != deterministic:
        invalid.append("deterministic-energy-not-repeatable")
    if float(live.get("markov_entropy_bits", 0.0)) <= 0.0:
        invalid.append("markov-entropy-zero")
    if int(live.get("mode_count", 0)) != 13:
        invalid.append("mode-count")
    if int(live.get("atlas_entries", 0)) < 400:
        invalid.append("atlas-index-too-small")
    return {
        "ok": not invalid and len(KEYS) >= 24,
        "keys": len(KEYS),
        "invalid": invalid,
        "live": live,
        "disclosure": DISCLOSURE,
    }


def context(text: str, limit: int = 10) -> str:
    rows = lookup(text, limit=16, min_score=6)
    if not rows:
        return ""
    ordered = []
    for token in re.findall(r"[a-z0-9]+", str(text or "").lower()):
        token_words = _lookup_words(token)
        candidates = []
        for index, item in enumerate(rows):
            title = item["title"].lower()
            words = _lookup_words(title)
            if not (token_words & words):
                continue
            if title in token_words:
                rank = 0
            elif token_words & words:
                rank = 1
            else:
                rank = 2
            candidates.append(((rank, len(title), index), item))
        if candidates and candidates[0][1] not in ordered:
            ordered.append(min(candidates, key=lambda pair: pair[0])[1])
    rows = (ordered + [item for item in rows if item not in ordered])[:limit]
    data = scan()
    live = data["live"]
    lines = ["[METRICS] bounded symbolic metric keys"]
    for item in rows:
        lines.append(
            "- %s [%s] formula=%s range=%s"
            % (item["key"], item["title"], item["formula"], item["range"])
        )
    lines.append(
        "live: energy=%.2f coherence=%.2f veil=%.2f crossed=%s k_index=%.2f "
        "voxels=%d active=%d mean_energy=%.2f decay=%.2f"
        % (
            live["energy"], live["coherence"], live["veil_threshold"],
            "yes" if live["crossed"] else "no", live["k_index"],
            live["voxels"], live["active_voxels"], live["mean_voxel_energy"],
            live["temporal_decay"],
        )
    )
    lines.append(
        "These are symbolic control values. Schumann modes are physical "
        "Earth-ionosphere references, not brainwaves. None of this is physical "
        "energy, consciousness, or omniscience."
    )
    return "\n".join(lines)


def text(user=None, query: str = "") -> str:
    data = scan(user)
    live = data["live"]
    if query:
        rows = lookup(query, limit=12)
        lines = ["VOIDAI METRIC KEYS: %s" % query]
        if not rows:
            lines.append("- no metric key matched")
        for item in rows:
            lines.append("")
            lines.append("## %s [%s]" % (item["key"], item["title"]))
            lines.append(item["summary"])
            lines.append("Formula: " + item["formula"])
            lines.append("Range: " + item["range"])
            lines.append("Source: " + item["source"])
        lines.append("")
    else:
        lines = ["VOIDAI METRIC KEYS"]
        for item in KEYS:
            lines.append("- %s [%s] range=%s" % (item["key"], item["title"], item["range"]))
        lines.append("")
    lines.extend([
        "LIVE VALUES",
        "- cycle: %d" % live["cycle"],
        "- energy: %.4f" % live["energy"],
        "- coherence: %.4f" % live["coherence"],
        "- narrative: %.4f" % live["narrative"],
        "- veil threshold: %.2f; crossed=%s" % (live["veil_threshold"], "yes" if live["crossed"] else "no"),
        "- energy threshold: %.2f" % live["energy_threshold"],
        "- temporal decay: %.2f; detrium decay: %.2f" % (live["temporal_decay"], live["detrium_decay"]),
        "- voxels: %d; active=%d; mean_energy=%.4f; limit=%d" % (
            live["voxels"], live["active_voxels"], live["mean_voxel_energy"], live["voxel_limit"],
        ),
        "- k-index: %.4f" % live["k_index"],
        "- resonance: %.4f (%s)" % (live["resonance"], live["resonance_band"]),
        "- symmetry: %.4f; vitruvian k-index: %.4f" % (live["symmetry"], live["vitruvian_k_index"]),
        "- shadow triangle: coherence=%.2f energy=%.2f veil=%.2f area=%.4f" % (
            live["shadow_triangle"]["coherence"], live["shadow_triangle"]["energy"],
            live["shadow_triangle"]["veil"], live["shadow_triangle_area"],
        ),
        "- light: %.4f; light_ratio: %.4f; light_ratio_decay: %.4f" % (
            live["light"], live["light_ratio"], live["light_ratio_decay"],
        ),
        "- Schumann: %.2f-%.2f Hz (physical reference; not brainwaves or consciousness)" % (
            live["schumann_fundamental_hz"], live["schumann_modes"][-1]["hz"],
        ),
        "- geometry: %d shapes across %d scans" % (live["geometry_count"], live["scan_geometries"]),
        "",
        DISCLOSURE,
    ])
    return "\n".join(lines)


def keys_text() -> str:
    lines = ["VOIDAI METRIC KEY REGISTRY"]
    for item in KEYS:
        lines.append("- %s [%s] formula=%s" % (item["key"], item["title"], item["formula"]))
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)


def audit_text(report=None) -> str:
    data = report if isinstance(report, dict) else audit()
    lines = [
        "VOIDAI METRIC AUDIT",
        "- keys: %d" % data["keys"],
        "- invalid: %s" % (", ".join(data["invalid"]) or "none"),
        "PASS" if data["ok"] else "FAIL",
        data["disclosure"],
    ]
    return "\n".join(lines)
