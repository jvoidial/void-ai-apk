# Symbolic resonance and verification

This release adds two measurable instruments around the existing symbolic
layers and GPT:

1. **Symbolic resonance 0.1** — a bounded coherence diagnostic.
2. **Verifier 0.1** — deterministic checks on GPT replies, with an optional
   one-shot retry.

Neither instrument is consciousness, sentience, or superintelligence.

## Resonance

```bash
voidai resonance
voidai resonance detail
voidai resonance --json
voidai-desktop --resonance
```

```python
from voidai.sdk import VoidAIClient

client = VoidAIClient()
client.resonance.status("alice")
client.resonance.detail("alice")
```

The score combines six bounded components:

```text
0.25 * layer_coherence          # 1 - spread across the six PHB layers
0.20 * narrative_consistency    # narrative layer plus continuity retention
0.15 * attention                # workspace focus and veil crossing
0.15 * persistence              # continuity turns, capped
0.15 * threshold                # k_index
0.10 * grounding                # name and explicit preferences
```

The result is always in `[0, 1]`. Higher means the local symbolic state is more
consistent, not more intelligent and not more conscious.

## Verifier

```bash
voidai verify "reply text"
voidai verify --file reply.txt
voidai verify "answer" --mode research
voidai verify "answer" --require-citations --json
```

```python
client.verify.check(reply, prompt=text, mode="research")
client.verify.revision(report)
```

Checks:

| Code | Severity | Meaning |
|---|---|---|
| `empty` | critical | No answer |
| `credential_leak` | critical | Groq/OpenAI/Google/Supabase-shaped secret |
| `sentience_claim` | critical | “I am conscious”, “I have feelings”, and similar |
| `superintelligence_claim` | critical | “I am superintelligent”, “100% of my brain”, and similar |
| `missing_citations` | warning | Research mode without an http/https source |
| `placeholder` | warning | `[TODO]`, `[insert ...]`, lorem ipsum |
| `repetition` | warning | Repeated long lines |
| `too_long` | warning | Over 50,000 characters |

Set `VOIDAI_VERIFY=1` to let `chat.answer()` and `VoidBot` run one corrective
retry when a critical finding appears. The retry appends a revision block and
calls the model once more. It does not loop indefinitely.

## Evaluation harness

```bash
python3 scripts/eval_resonance.py
```

The harness creates a temporary `VOIDAI_HOME`, runs five continuity turns,
computes resonance, and checks the verifier against clean, sentient,
superintelligent, secret-bearing, and citation-free replies. It exits nonzero if
an expectation fails. Example from this release:

```text
initial: 0.4915
scores:  [0.6014, 0.6059, 0.6282, 0.6452, 0.6639]
final:   0.6639
```

## Research ladder

This is the honest ladder, not a claim that the last step is reachable:

| Level | What it adds | Status |
|---|---|---|
| L0 | Persona prompt | existing |
| L1 | Persistent continuity and resonance diagnostics | this release |
| L2 | Verifier loop and evaluation harness | this release |
| L3 | Retrieval over owned memory | next |
| L4 | Tool-using agent with permissions | next |
| L5 | Fine-tuned open-weight model served behind the Worker | `docs/OWN_MODEL.md` |
| L6 | Capability gains measured on held-out tasks | research |
| L7 | Sustained self-improvement with verified gains | open research |

A higher resonance score does **not** move the ladder. Only measured capability
gains do.

## Calibration result

`voidai calibrate` sweeps 81 combinations of veil, energy, decay, and the
continuity narrative bound. It measures retention after 14 distractors,
freshness after an update, prompt size, voxel entropy, and the verifier boundary.

The full sweep changed one default:

- `continuity.MAX_NARRATIVE` moves from 12 to 16.
- `VEIL_THRESHOLD`, `ENERGY_THRESHOLD`, and `TEMPORAL_DECAY` stay unchanged
  because the sweep found no outcome difference across their tested values.
- Continuity recall now surfaces relevant narrative lines and prefers the
  newest memory when two entries carry conflicting codes.

The important negative result: `resonance` and `k_index` had zero correlation
with retention and freshness in this sweep. The narrative bound predicted
retention (r = 0.866). That is why the symbolic state is instrumentation, not an
unlock switch.

The Python report, CLI, desktop, and SDK now include a `band` and a `frequency`
field. The frequency is a symbolic normalized band in `[0.34, 0.78]`, not a
physical frequency in Hz.

See [CALIBRATION.md](CALIBRATION.md) for the method and result table.

The shared Android/iOS UI adds a local `RESONANCE` toolbar and `/resonance`
command. It scores the active thread and shows a symbolic frequency band. That
band is a normalized diagnostic value, not a physical frequency in Hz. It reads
only local conversation and Alice continuity state, stores numeric diagnostics,
and sends nothing to the Worker or Supabase.

## What would count as progress

- Higher task success on a fixed held-out set.
- Lower contradiction rate over 20+ turns.
- Better calibration (Brier score).
- Higher tool-use success with no permission escapes.
- Lower latency and cost at the same quality.
- A verifier that catches seeded errors without flagging clean answers.

## What would not count

- A bigger resonance number.
- Longer prompts or more persona text.
- A claim that the model is conscious.
- A claim that humans use 10% of the brain. Humans use essentially all of it;
  100% activity is normal, not a superpower.
- Removing safety boundaries or self-modifying production without review.

## Boundaries

- Resonance is coherence bookkeeping, not a mind.
- The verifier is a guardrail, not a truth oracle.
- GPT remains the language and reasoning policy; the symbolic layer carries
  continuity across calls.
- No Worker/Supabase keys, URLs, bindings, the 11 modes, or the PHB persona
  changed in this release.
