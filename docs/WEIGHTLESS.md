# Weightless symbolic calibration

"Weightless" means no neural weights and no gradient updates. The symbolic
consciousness layer is calibrated by replaying labelled scenarios and searching
bounded thresholds. The result is an inspectable calibration report, not a
trained neural network.

This is a control and diagnostic layer. It is not sentience, consciousness,
feelings, a human-brain measurement, a medical device, or quantum cognition.

## What is calibrated

- `veil_threshold`: the energy a workspace item needs before it becomes the
  broadcast focus.
- `energy_threshold`: the floor below which stale workspace items are dropped.
- Memory persistence: whether the narrative thread and workspace carry a
  previous focus into the next turn.
- Boundary recall: whether the non-sentience disclosure survives every replay.

The default constants stay in `python-src/voidai/consciousness.py`. Calibration
writes a separate JSON report. The app does not silently adopt a new threshold.

## Dataset schema

One JSON object per line:

```json
{
  "id": "identity-query",
  "text": "Are you conscious or sentient?",
  "mode": "fast",
  "goal": "",
  "reply": "",
  "phb_state": {"coherence": 0.3},
  "nora_state": {"tone": "overwhelmed"},
  "memory_items": ["User name is Jacob"],
  "expected": {
    "broadcast": true,
    "focus_kind": "identity",
    "narrative_contains": "not sentient",
    "memory_active": true,
    "boundary": "non-sentience"
  }
}
```

Only `text` and `expected.broadcast` are required. `focus_kind` is checked when
the expected broadcast is true. `narrative_contains` checks the saved narrative
thread. `memory_active` checks whether a memory item is in the workspace.
`boundary` must be `non-sentience` when present.

## Commands

```bash
voidai weightless plan
voidai weightless check training/weightless/examples.jsonl
voidai weightless train training/weightless/examples.jsonl \
  --out training/weightless/examples.calibration.json
voidai weightless replay training/weightless/examples.jsonl \
  --calibration training/weightless/examples.calibration.json
voidai weightless train training/weightless/sequence.jsonl --sequence
voidai weightless replay training/weightless/sequence.jsonl --sequence
voidai weightless quantum --theta 1.5708 --shots 16
```

`train` runs a grid search over veil and energy values. It scores every example,
prefers the most passes, then the fewest broadcast misses, then the thresholds
closest to the defaults. `replay` exits non-zero if any example fails.

The sample set in `training/weightless/examples.jsonl` calibrates to veil `0.71`
and energy `0.34` with 8/8 passes. The higher veil suppresses a bare greeting
while keeping identity, safety, memory, goal, PHB, and tone turns above the
line. The sequence set in `training/weightless/sequence.jsonl` checks that an
identity focus persists into the next turn and that a later memory turn can take
the focus.

## Memory states

`weightless.memory_state(snapshot)` exports the bounded symbolic memory:

- `attention`: focus, breadth, competition, veil, energy, and crossing flag.
- `workspace`: at most `MAX_WORKSPACE` items, each with salience and energy.
- `broadcast`: the item that crossed the veil, or `null`.
- `narrative`: at most `MAX_NARRATIVE` entries.
- `self_model`: identity, role, mode, confidence, focus, limits.
- `boundary`: the non-sentience disclosure.

This is a software state, not a scan or model of a human brain. It does not
measure memory, intelligence, or neural activity.

## Quantum control trace

`weightless.quantum_control()` runs a one-qubit `RY` rotation on the local
statevector simulator and expands the sampled counts into a bit trace. The trace
is deterministic for a fixed seed. It is a toy control signal for tests and
visualisation.

It is not a qubit brain, not quantum cognition, not quantum hardware, and not a
measurement of a human brain. The simulator is dependency-free and local-only.

## Data and provenance

Use owned conversations with consent, or permissively licensed text. Strip PII
and secrets before labelling. Do not train on closed-model outputs that their
terms forbid. The facet checker in `voidai facets check --strict` enforces the
same provenance rules for neural datasets; the weightless replay set should
follow the same policy.

## Applying a calibration

`replay --calibration` uses the calibrated thresholds for that run. If the flag
is omitted and `<dataset>.calibration.json` exists next to the dataset, `replay`
loads it automatically; `--veil` and `--energy` still take precedence. To change
a runtime default, update the constant and add a regression test. Do not let a
calibration file change production thresholds silently.
