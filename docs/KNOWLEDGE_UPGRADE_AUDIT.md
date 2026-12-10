# Knowledge and system upgrade audit

Audited from `main` at `d78b28e` on 2026-12-06. This is a local CPU and GitHub
Actions audit. No external HPC allocation was used, and no supercomputer run is
claimed.

## What was checked

- `voidai knowledge coverage` and `voidai knowledge audit`
- `voidai asi plan`
- `voidai theory`
- `voidai calibrate --quick --top 5`
- `scripts/upgrade_scan.py`
- full `pytest` suite
- live Worker fire test
- v1.8.32 release assets and signed manifest

## Knowledge tree

Current state: 46 entries across 9 domains.

| Domain | Entries |
|---|---:|
| astronomy | 2 |
| biology | 7 |
| chemistry | 2 |
| geography | 12 |
| geometry | 9 |
| magic | 2 |
| physics | 7 |
| prediction | 4 |
| science | 1 |

The audit passes its 13 built-in questions. The tree is thin in astronomy,
chemistry, magic-as-stage-magic, and general science. The largest gap is not a
missing answer engine; it is coverage and source depth.

Recommended additions, in order:

1. General science method, measurement, uncertainty, and replication.
2. Astronomy: orbits, spectra, stellar life cycle, redshift, and the scale of
   the solar system.
3. Chemistry: periodic trends, bonding, acids and bases, and reaction energy.
4. Mathematics: probability, statistics, linear algebra, calculus, and proof.
5. Computing: algorithms, complexity, networking, and security boundaries.
6. Medicine: triage, evidence quality, and the "not a diagnosis" boundary.
7. Prediction: base rates, calibration, and falsifiers.

Each entry needs a short paraphrase, a Wikipedia link, a source date, and a
falsifier or boundary note. Do not add a claim without a source or derivation.

## Capability upgrades

`voidai asi plan` reports:

- **P1** plan-execute-verify loop
- **P1** retrieval rank evaluation
- **P1** quality benchmark suite
- **P2** citation support checker
- **P2** memory consolidation
- **P2** tool registry
- **P3** calibration alerts
- **P3** model routing policy

The highest-value next build is the plan-execute-verify loop, because it turns
the existing tool plan into a checked executor. The second is retrieval ranking,
because the knowledge tree is only useful if the right entry is selected.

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

- `pytest`: 454 passed, 8 subtests passed.
- `test_release_alignment.py`: 12 tests OK.
- Live Worker fire test: 27/27 PASS.
- v1.8.32 release: 45 assets, 20 sidecars verified, manifest covers 42 files,
  177 package checks across 18 assets.

## Chosen compute

- Local CPU: audits, tests, symbolic layers, small model checks.
- GitHub Actions: CI, packaging, release checks, weekly upgrade/fire test.
- Self-hosted CUDA runner label `gpu`: full GPT/Astra builds and larger training.
- External HPC: not configured. Use it only for large simulations, full model
  training, or large Monte Carlo ensembles. It does not make a wrong model right.

The first concrete upgrade to implement is the plan-execute-verify loop, followed
by retrieval ranking and a quality benchmark.
