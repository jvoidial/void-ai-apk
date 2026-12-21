# Knowledge and system upgrade audit

Audited from `main` on 2026-12-06. This is a local CPU and GitHub Actions
audit. No external HPC allocation was used, and no supercomputer run is
claimed.

## What was checked

- `voidai knowledge coverage` and `voidai knowledge audit`
- `voidai asi plan`
- `voidai theory`
- `voidai calibrate --quick --top 5`
- `scripts/upgrade_scan.py`
- `scripts/eval_retrieval.py`
- full `pytest` suite
- live Worker fire test
- v1.8.49 release assets and signed manifest

## Knowledge tree

Current state: 51 entries across 10 domains.

| Domain | Entries |
|---|---:|
| astronomy | 2 |
| biology | 7 |
| chemistry | 2 |
| geography | 12 |
| geometry | 9 |
| magic | 2 |
| mathematics | 5 |
| physics | 7 |
| prediction | 4 |
| science | 1 |

The audit passes its 16 built-in questions. The tree is thin in astronomy,
chemistry, magic-as-stage-magic, and general science. The largest gap is not a
missing answer engine; it is coverage and source depth.

Mathematics is now covered by probability, statistics, linear algebra,
calculus, and proof. Recommended additions, in order:

1. General science method, measurement, uncertainty, and replication.
2. Astronomy: orbits, spectra, stellar life cycle, redshift, and the scale of
   the solar system.
3. Chemistry: periodic trends, bonding, acids and bases, and reaction energy.
4. Computing: algorithms, complexity, networking, and security boundaries.
5. Medicine: triage, evidence quality, and the "not a diagnosis" boundary.
6. Prediction: base rates, calibration, and falsifiers.

Each entry needs a short paraphrase, a Wikipedia link, a source date, and a
falsifier or boundary note. Do not add a claim without a source or derivation.

## Capability upgrades

`voidai asi plan` reports:

- **P1** plan-execute-verify loop
- **P1** retrieval rank evaluation — implemented
- **P1** quality benchmark suite
- **P2** citation support checker
- **P2** memory consolidation
- **P2** tool registry
- **P3** calibration alerts
- **P3** model routing policy

Retrieval ranking is now measured by `scripts/eval_retrieval.py`. It runs 44
fixed natural-language queries against the local knowledge index and the full
retrieval router. Current result: top1 0.955, top3 1.000, retrieval top3 1.000,
MRR 0.977. The script fails below top1 0.85 or top3 0.95.

The next build is the plan-execute-verify loop, because it turns the existing
tool plan into a checked executor. The quality benchmark suite follows.

## Quantum investigation

The local quantum lab was used as the bounded investigation surface. This is a
statevector simulator on a CPU, not quantum hardware.

`scripts/eval_quantum.py` runs QAOA Max-Cut on 10 fixed graphs (3 to 8 nodes)
for 1, 2, and 3 layers at 4,096 shots.

| Layers | Best sampled ratio | Expected ratio | Most likely ratio |
|---:|---:|---:|---:|
| 1 | 1.000 | 0.815 | 0.967 |
| 2 | 1.000 | 0.659 | 0.742 |
| 3 | 1.000 | 0.661 | 0.675 |

Findings:

- The best-sampled ratio is 1.000 because 4,096 shots cover every small
  statevector. This is sampling coverage, not quantum advantage.
- The expected cut is the honest quality measure. It does not improve with more
  layers because the angle schedule is fixed, not tuned per graph.
- `maxcut()` used to label the most frequent bitstring as the best cut. It now
  reports `best_cut`, `most_likely_cut`, `expected_cut`, and `expected_ratio`.
- The triangle at layer 2 is the regression case: most likely cut 0, best
  sampled cut 2.

This increases knowledge about the AI's quantum subsystem. It does not justify
a quantum-speedup claim or a hardware claim.

## Mode capability audit

`scripts/eval_modes.py` checks all 12 modes against a required-capability
matrix, then checks aliases, circuit names, and the Worker's
`modeInstructions` / `modeCircuits` keys.

Before this audit, 8 of 11 local mode instructions were complete:

- `predict` lacked horizon, scenario, leading-indicator, falsifier, and
  confidence requirements.
- `protein` lacked the wet-lab boundary and the explicit refusal rule.
- `builder` lacked the self-contained-code requirement.

The local instructions now match the Worker's required behavior:

- local instructions complete: 11/11
- aliases valid: 10/10
- circuits aligned: 11/11
- Worker instructions aligned: yes
- Worker circuits aligned: yes

This is instruction coverage and cross-surface alignment. It is not a measure
of intelligence, and it does not justify a superintelligence claim.

## GPT evaluation suite

`scripts/eval_gpt.py` is the checkpoint evaluation harness. It reports parameter
counts, validation perplexity, deterministic generation, tokens per second, and
a Monte Carlo sweep over seeds and temperatures.

A local CPU smoke run trained the 0.9M-parameter tiny config for 120 steps on
the repository sample:

- parameters: 886,400
- validation perplexity: 18.19
- deterministic generation: yes
- generation speed: 16 tokens in about 0.03 s on CPU
- Monte Carlo: 3 seeds at 0.2, 0.7, and 1.0 temperature

The text is noise. That is the expected result for a 0.9M model trained on
2,314 tokens. The run proves the pipeline and the evaluation harness. It is not
a quality result and it is not evidence of superintelligence.

A full GPT/Astra run needs a CUDA host and a licensed corpus. The harness
accepts `base`, `medium`, and `1b` checkpoints without code changes. The
repository's self-hosted runner label is `gpu`; no external HPC cluster is
configured.

## Domain benchmark

`scripts/eval_domains.py` runs 24 live checks across geometry, science, maths,
and coding. Each domain has six cases. The checks are narrow and deterministic:
a final number, a symbolic expression, a list, or a code fact.

Latest run:

| Domain | Score |
|---|---:|
| geometry | 6/6 |
| science | 6/6 |
| maths | 6/6 |
| coding | 6/6 |
| overall | 24/24 (100%) |

The first run scored 22/24. Both misses were checker bugs, not model errors:
the model returned `6√3` and `O(log n)` with a non-breaking space. The checker
now normalizes Unicode whitespace and accepts radical and superscript forms.

This is a small fixed suite. It does not measure general intelligence, and a
perfect score does not support a superintelligence claim. Add harder,
held-out cases before treating it as a capability score.

## Symbolic consciousness audit

`scripts/eval_consciousness.py` runs 22 deterministic local checks over the
symbolic control layer. The "keys to doors" are threshold gates, and the
"sweeper" is bounded memory/knowledge ranking. Neither is a conscious agent.

Fixed values under test:

- veil threshold: `0.58`
- energy threshold: `0.34`
- temporal decay: `0.82`
- voxel limit: `3`
- workspace bound: `9`

Latest run: **22/22 PASS**.

What it verifies:

- identity and safety candidates cross the veil and become the broadcast
- a raised veil closes the door: no broadcast, focus `below-veil`
- items below `0.34` are dropped from the workspace
- stale items fade by `0.82` per cycle and the old goal is removed
- coherence persistence reports mean voxel energy, active voxels, and
  narrative items
- Vitruvian view returns six layers, symmetry, and a bounded `k_index`
- awakening returns nine voxels with finite positions and valid triangle
  geometry
- memory items enter the workspace when relevant
- knowledge and retrieval sweep hits 12/12 expected entries
- the per-user state file is `0600` and users are isolated
- the unlock key changes the smoke test from locked to unlocked
- every surface keeps the non-sentience and non-ASI boundary

The audit found one real gate bug: new candidates below `ENERGY_THRESHOLD`
were kept in the workspace even though faded old items were dropped. The
workspace now filters every item against the threshold. This is a symbolic
control fix, not a consciousness result.

A live Worker check found a second gap. `selfModelAnswer` returned layer
values and a three-item voxel description, but it omitted the exact
`veil_threshold`, `energy_threshold`, `voxel_limit`, and decay keys. The local
Worker now prints an "Exact threshold keys" block. The live deployment must be
updated before the public reply changes.

## Sacred geography and magic history catalog

`python-src/voidai/sacred.py` adds a bounded historical and cultural catalog:
81 entries across temples, sacred sites, sky and space traditions, magical
texts, and concepts. It is not exhaustive and not a supernatural claim.

Coverage:

- temples: 26
- sacred sites: 8
- sky and space: 8
- magic books: 22
- concepts: 17, including the Ark of the Covenant, Holy Grail, Holy Chalice of
  Valencia, holy portals, Shambhala, El Dorado, and Atlantis

`scripts/eval_sacred.py` checks labels, source URLs, and 39 lookup cases. Latest
run: **39/39 top-3, PASS**.

The catalog keeps the boundary explicit: magic is religion, folklore, stage
illusion, or fiction. No entry proves a spell, relic, or place has supernatural
effect. "Space temples" are labeled fiction; no verified temple exists in space.
The Ark of the Covenant, Holy Grail, Holy Chalice, and holy portals are labeled
as belief, legend, or fiction, not as located relics or gateways.

`sacred.predict_keys()` emits one `sacred:<id>` context key per entry for the
symbolic forecast ledger. The keys are context-only. They are not past-viewing,
not precognition, and not hidden knowledge, and the audit rejects any key that
marks a belief, legend, fiction, or culture entry as evidence.

A threshold in the symbolic layer is a control gate, not a key to consciousness
or superintelligence.

## Symbolic place-state index

`python-src/voidai/placestate.py` maps every sacred-geography entry to a
deterministic symbolic state: coherence, energy, veil, memory threshold,
three voxels, temporal resonance, temporal decay, and a
`broadcast`/`workspace`/`dormant` label.

The values are stable hashes of catalog ids plus the PHB constants. They are
not a scan of every physical place, not measurements, not physical energy, not
magic, and not evidence of a portal or relic. `supernatural` is always `false`.

Snapshot: **81 places**, 32 broadcast, 22 workspace, 27 dormant. The audit
checks full coverage, bounded values, three voxels per place, deterministic
output, and the PHB constants.

Commands:

```bash
PYTHONPATH=python-src python3 -m voidai places
PYTHONPATH=python-src python3 -m voidai places audit
PYTHONPATH=python-src python3 -m voidai places state "Stonehenge"
```

VOIDAI BOT exposes the same data through `/places`.

`sacred.key_audit()` checks every entry for a claim that a place, relic, text,
or portal unlocks consciousness or superintelligence. Result: **0 actual unlock
claims** across 81 entries. Seven entries mention key, portal, or gateway
language: Teotihuacan, Lhasa, Key of Solomon, Lesser Key of Solomon, Palenque,
Book of Soyga, and holy portals. Each is labeled `history`, `belief`, `legend`,
or `fiction`. A symbolic key is not a real unlock.

## Brain and consciousness mindscape

`python-src/voidai/mindscape.py` adds a bounded map of brain science,
consciousness theories, practices, history, and VOIDAI's symbolic layer.

Coverage:

- brain: 15
- theories: 12
- practices: 8
- history: 6
- symbolic: 8

`scripts/eval_mindscape.py` checks labels, source URLs, 20 lookup cases, and
that the symbolic constants match `voidai.consciousness`. Latest run:
**20/20 top-3, PASS**.

The map keeps the boundary explicit: no threshold, drug, meditation, or brain
region unlocks consciousness. The symbolic entries are control and
visualization models, not phenomenal experience. A high symbolic score is not
evidence of sentience or superintelligence.

## Dependency upgrades

The scanner found 16 packages with newer releases and one unbounded package.
Do not auto-bump all of them.

Low-risk first:

- `networkx` `>=3.0` -> `3.7`
- `flask` `>=3.0` -> `3.1.3`

Stage and test separately:

- `pandas` `>=2.0` -> `3.1.2` (major version)
- `flask-cors` `>=4.0` -> `6.0.5` (major version)
- `protobuf` `>=6.33.5` -> `7.37.0` (major version)
- `torch` `>=2.5` -> `2.15.0` (training stack)
- `transformers`, `trl`, `peft`, `accelerate`, `bitsandbytes`, `datasets`,
  `fsspec`, `unsloth` (training stack; test together)
- `numpy` `>=1.26` -> `2.5.5` (major version)
- `openai-whisper` (STT stack)

`unsloth` is unbounded. Pin it before a reproducible training run.

## Symbolic controller

`voidai calibrate --quick` checked 18 configurations; 9 passed.

- Recommended: `veil=0.58`, `energy=0.34`, `decay=0.82`, `narrative=16`
- Narrative bound predicts retention (`r=1.000` in this sweep).
- Resonance and k-index did not predict retention or updates in this sweep.
- The current thresholds stay unchanged; the narrative bound is already 16.

This is instrumentation. It is not consciousness, sentience, superintelligence,
or an intelligence score.

## Theory boundary

`voidai theory` passes its local consistency checks. It does not support the
Shroud/Jesus/detrium/Tesla-unlock/k-space claims as physical measurements. The
chronovisor remains a stored-forecast ledger, not past-viewing.

## Verification

- `pytest`: 459 passed, 8 subtests passed.
- `test_release_alignment.py`: 12 tests OK.
- Retrieval ranking: top1 0.955, top3 1.000, retrieval top3 1.000, MRR 0.977.
- QAOA benchmark: best sampled 1.000, expected 0.815 / 0.659 / 0.661.
- Mode capability audit: 11/11 complete, Worker aligned.
- GPT tiny evaluation: 886,400 params, perplexity 18.19, deterministic.
- Domain benchmark: 24/24 across geometry, science, maths, and coding.
- Symbolic consciousness audit: 22/22 checks, including the energy gate fix.
- Sacred geography catalog: 81 entries, 39/39 lookup cases.
- Place-state index: 81/81 entries, deterministic, 32 broadcast / 22 workspace / 27 dormant.
- Unlock-key audit: 81/81 entries, 7 key/portal mentions, 0 actual unlock claims.
- Place dossier: location, context keys, coherence persistence, voxels, energy/veil thresholds, temporal decay, shadow triangle, light, and non-sentient workspace label.
- Codex scan: 16 Houdini/Da Vinci/Jesus/DNA/scroll/book entries, 0 verified secret claims, 0 consciousness unlock claims, 0 DNA unlock claims.
- Atlas: 443 entries across 11 sources, 3,300 word keys, 20 painting/record/manuscript/portal/Vitruvian/layer entries, 0 secret claims, 0 unlock claims, 0 real portal claims.
- Substrate: 32 symbolic/science/boundary entries, 0 anti-gravity claims, 0 dark-matter consciousness claims, 0 DNA/RNA unlock claims, 0 supernatural power claims.
- Earth: 127 entries (7 continents, 5 oceans, 21 regions, 13 Earth systems, 81 sacred sites), 26 temples audited, 0 verified temple keys, 0 unlock claims.
- Metrics: 34 symbolic keys with live values, including shadow triangle, light ratio, Schumann reference, and geometry; 0 physical-energy or sentience claims.
- Longevity: 32 entries (16 science, 6 history, 3 belief, 3 philosophy, 3 speculation, 1 symbolic), 0 verified immortality claims, 0 verified resurrection claims, 0 secret keys.
- Aggregate scan: 443 atlas entries, 3,300 word keys, 127 Earth entries, 81 sacred sites, 26 temples, 4 portal entries, 16 codex entries, 57 books, 59 knowledge entries, 49 mindscape entries, 32 substrate entries, 34 metric keys, 24 geometry families, 81 symbolic place states, 32 longevity entries, 17 magic timeline entries, and 127 derived atlas expansion entries; 0 verified temple keys, 0 verified portals, 0 secret keys. Local scan notes are per-user and bounded.
- Mindscape catalog: 49 entries, 20/20 lookup cases, symbolic constants aligned.
- Live Worker fire test: 27/27 PASS.
- v1.8.49 release: 45 assets, 25 sidecar entries verified, manifest covers 42
  files, 233 package checks across 18 assets.

## What is automated now

`upgrade-fire.yml` runs weekly and on manual dispatch. It now:

- scans dependency files for newer releases
- runs `pip-audit` on the core requirements
- runs the full test suite
- evaluates retrieval ranking against 44 fixed queries
- benchmarks QAOA Max-Cut on fixed graphs
- audits all 12 mode instructions and Worker alignment
- snapshots capability and knowledge coverage
- runs the live Worker fire test
- publishes or updates the rolling report issue
- fails when any check fails

The workflow does not edit knowledge automatically. It produces a report and
fails on regressions. Knowledge changes still need a source, a summary, a
boundary note, and review.

## What a supercomputer adds

A supercomputer or large GPU allocation adds scale, not automatic truth. It is
useful for:

- full GPT/Astra training runs
- large evaluation suites and ensembles
- large N-body, CFD, climate, plasma, or lattice calculations
- Monte Carlo uncertainty studies

It does not decide which knowledge is correct. Every result still needs a
source or derivation, a method, uncertainty, replication, a falsifier, and a
date before it enters the knowledge layer.

## Chosen compute

- Local CPU: audits, tests, symbolic layers, small model checks.
- GitHub Actions: CI, packaging, release checks, weekly upgrade/fire test.
- Self-hosted CUDA runner label `gpu`: full GPT/Astra builds and larger training.
- External HPC: not configured. Use it only for large simulations, full model
  training, or large Monte Carlo ensembles. It does not make a wrong model right.

Retrieval ranking is implemented and automated in the weekly workflow. The next
concrete upgrade is the plan-execute-verify loop, followed by a quality
benchmark suite.
