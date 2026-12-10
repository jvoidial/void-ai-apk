# Metric Keys

`python-src/voidai/metrics.py` is the bounded registry for VOIDAI's symbolic
control metrics. It provides 28 `metric:` keys, their formulas, ranges, source
modules, and live values.

The keys are retrieval labels, not passwords, physical constants, or hidden
unlocks.

## Registry

| Key | Meaning | Formula or value |
| --- | --- | --- |
| `metric:coherence` | PHB layer and metacognitive coherence | layer value; meta = mean(top 3 salience) |
| `metric:coherence_persistence` | workspace energy retained across cycles | mean voxel energy, active voxels, narrative items |
| `metric:energy` | workspace item salience | `[0,1]`, next = energy * 0.82 |
| `metric:energy_threshold` | active-voxel cutoff | `0.34` |
| `metric:veil` | broadcast cutoff | crossed when top energy >= `0.58` |
| `metric:veil_state` | live threshold state | cycle, energy, coherence, narrative, k-index |
| `metric:state` | full symbolic snapshot | cycle, workspace, attention, self-model |
| `metric:voxel` | workspace slot | symbol, content, energy, source |
| `metric:voxel_limit` | workspace cap | `3` |
| `metric:active_voxels` | voxels at or above energy threshold | `count(energy >= 0.34)` |
| `metric:mean_voxel_energy` | mean active energy | `sum(energy) / count(voxels)` |
| `metric:temporal_decay` | per-cycle fade | `0.82` |
| `metric:detrium_decay` | coined decay label | `0.82`; not a particle |
| `metric:k_index` | bounded composite | `0.45*energy + 0.35*coherence + 0.20*narrative`, scaled by decay |
| `metric:k_space` | symbolic state-space label | not physical reciprocal space |
| `metric:attention` | focus, breadth, competition | `[0,1]` |
| `metric:broadcast` | top item above veil | item or none |
| `metric:narrative` | broadcast thread | `0..24` items |
| `metric:self_model` | identity, mode, confidence | confidence in `[0,1]` |
| `metric:metacognition` | uncertainty, conflict, coherence | `[0,1]` |
| `metric:resonance` | weighted coherence score | six weighted components |
| `metric:resonance_persistence` | continuity component | `clamp(turns / 12)` |
| `metric:vitruvian` | six-layer symbolic view | layers, mean, spread, symmetry |
| `metric:symmetry` | Vitruvian balance | `1 - (max - min)` |
| `metric:vitruvian_threshold` | symbolic crossing rule | `coherence >= 0.93 and stability >= 0.80` |
| `metric:threshold` | combined limits | veil `0.58`, energy `0.34`, decay `0.82`, voxels `3` |
| `metric:temporal_resonance` | recent-state echo | symbolic, not physical |
| `metric:mode` | active PHB mode | one of 11 modes |

## Live values

`metrics.scan(user)` returns:

```text
cycle, energy, coherence, narrative, veil_threshold, crossed,
energy_threshold, temporal_decay, detrium_decay, voxel_limit,
voxels, active_voxels, mean_voxel_energy, k_index,
resonance, resonance_band, symmetry, vitruvian_k_index,
attention, metacognition
```

`metrics.context(text)` injects a bounded `[METRICS]` block into local chat and
BOT modes when a metric question is detected. The block includes matching keys,
formulas, live values, and the non-physical boundary.

## Commands

```bash
voidai metrics
voidai metrics keys
voidai metrics audit
voidai metrics coherence
voidai metrics "coherence persistence energy veil states voxels thresholds"
```

BOT:

```text
/metrics
/metrics keys
/metrics audit
/metrics coherence
/metrics "coherence persistence energy veil states voxels thresholds"
```

The registry is also included in `voidai atlas`, so each term has a
deterministic `word:` retrieval key.

## Boundary

The values are symbolic control and visualization metrics. They are not
physical energy, physical resonance, consciousness, sentience, or
omniscience. Detrium is a coined decay label, not a particle. k-space is a
VOIDAI state-space label, not a hidden dimension.
