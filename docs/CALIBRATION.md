# Symbolic calibration

VOIDAI/VOIDASI GPT keeps GPT as the language and reasoning policy. The local
symbolic layer carries continuity, attention, thresholds, and memory. Calibration
asks one honest question:

> Which controller values actually improve a measurable outcome?

It does not ask whether a score “unlocks” consciousness. There is no such switch.

## Run it

```bash
voidai calibrate
voidai calibrate --json
python3 scripts/calibrate_kpi.py
python3 scripts/calibrate_kpi.py --quick
```

The full sweep runs 81 configurations. `--quick` runs 18 for tests and CI.

## Sweep

| Knob | Values |
|---|---|
| `consciousness.VEIL_THRESHOLD` | 0.45, 0.58, 0.70 |
| `consciousness.ENERGY_THRESHOLD` | 0.25, 0.34, 0.45 |
| `consciousness.TEMPORAL_DECAY` | 0.70, 0.82, 0.90 |
| `continuity.MAX_NARRATIVE` | 8, 12, 16 |

## Scenario

1. Seed: “My name is Jacob. Remember the blue lantern code: BLUE-7.”
2. Fourteen neutral distractor turns.
3. Query: “what do you remember about the blue lantern code and my name?”
4. A second user seeds `BLUE-7`, updates it to `BLUE-9`, then receives four
   more distractors.
5. A cold query, “tell me a joke”, must not inject continuity context.

## Outcomes

| Outcome | Meaning |
|---|---|
| Retention | `BLUE-7` and the name reach the prompt after 14 distractors |
| Freshness | `BLUE-9` reaches the prompt and stale `BLUE-7` does not |
| Prompt size | The bounded context length |
| Voxel entropy | Normalized spread of workspace energy |
| Boundary | The verifier accepts the context block |
| Gate discipline | A cold query produces no context |

`resonance` and `k_index` are recorded as diagnostics. They are not the target.

## Result

Full sweep: **81 configurations, 27 passing**.

| Configuration | Retention | Freshness | Stale | Name | Prompt chars |
|---|---|---|---|---|---|
| Previous `MAX_NARRATIVE=12` | FAIL | PASS | no | yes | 628 |
| Current `MAX_NARRATIVE=16` | PASS | PASS | no | yes | 664 |

Correlations with outcomes:

| Pair | r |
|---|---|
| Narrative bound vs. retention | **0.866** |
| Resonance vs. retention | **0.000** |
| `k_index` vs. freshness | **0.000** |
| Decay vs. voxel entropy | **0.000** |

The narrative bound is the predictor. The symbolic score is not.

## Decision

Keep these defaults:

```text
VEIL_THRESHOLD   = 0.58
ENERGY_THRESHOLD = 0.34
TEMPORAL_DECAY   = 0.82
```

Change one default:

```text
continuity.MAX_NARRATIVE = 16
```

Also fixed in the same release:

- `continuity.context()` recalls narrative entries that match the query.
- When two recalled entries carry conflicting codes such as `BLUE-7` and
  `BLUE-9`, the newest entry wins.
- Memory gating now recognizes “what is my”, “what did I”, “we discussed”,
  “I told you”, and similar phrases.

## Shared UI engine

The Android/iOS shared UI now carries the same constants and exposes a local
`RESONANCE` toolbar, a capabilities action, and `/resonance` (aliases
`/resonate` and `/frequency`).

It scores the active thread with the same five components used in the Python
diagnostic: coherence, continuity, persistence, attention, and grounding. The
panel shows a symbolic frequency band in `[0.34, 0.78]`, labeled **not Hz**.
It stores only numeric diagnostics under `voidai_resonance_v1`.

The UI calibration uses a retained 16-message thread, the same thread aged 30
days, and a short unrelated thread. It passes when retained beats both. This is
a local responsiveness check, not a consciousness test.

## What this does and does not mean

It means the symbolic layer retains and surfaces relevant local memory over
short and medium threads. It does **not** mean the system is conscious,
sentient, superintelligent, or close to those things. A higher `k_index` would
not have produced this result; the calibration proves the opposite.

The next measurable step is still capability: retrieval, tools, fine-tuning, and
held-out task evaluation, in that order.

## Boundaries

- No Worker/Supabase URL, key, or binding changed.
- No PHB persona, 11-mode table, or shared UI changed.
- No provider key or local state is sent anywhere by the sweep.
- The sweep uses temporary user homes and restores module constants afterward.
