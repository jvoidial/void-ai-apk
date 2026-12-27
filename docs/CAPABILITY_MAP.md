# VOIDAI capability map

This is the plain-language map for the current system. It separates what the
runtime calculates, what the model does, and what the symbolic layers mean.

## One runtime, several surfaces

| Surface | Role | Deterministic path |
|---|---|---|
| Cloudflare Worker | Live chat, retrieval, weather, mode routing | Math checks, state reports, weather observations, safety gates |
| Python CLI (`voidai`, `voidai-bot`) | Local commands, SDK, sessions | Math, science, DNA, geometry, Markov, KPI, continuity, PHB |
| Desktop client | Tray UI over the same Python core | Same local commands and Worker chat |
| Android / iOS WebView | Shared mobile UI | Worker chat and local slash commands |
| Hugging Face model | Weights and model card | Statistical generation only; no calculators |

The model is not a database, calculator, or laboratory. The runtime provides
the deterministic tools. The model explains their output and handles language.

## Modes

All 13 modes share the same core reference rules:

`fast`, `deep`, `research`, `companion`, `ultra`, `coder`, `mini`, `github`,
`predict`, `protein`, `builder`, `geometric`, `mythic`.

Every mode can discuss maths, science, DNA, geometry, Schumann modes, KPI,
Markov chains, continuity, and the PHB persona. The mode changes emphasis and
length, not the truth boundary.

## Deterministic engines

| Area | Command or module | What it does |
|---|---|---|
| Maths | `voidai math`, `mathlab.py` | Safe AST arithmetic, algebra, matrices, calculus, statistics |
| Science | `voidai science`, `science.py` | Constants, units, pH, molar mass, astronomy, DNA sequence operations |
| DNA | `voidai science dna|transcribe|translate|gc|orf|revcomp|binary`, `science.py` | Sequence calculation, not clinical diagnosis |
| CRISPR | `voidai biomed`, `voidai papers crispr` | Mechanism and literature reference; no clinical or DIY protocol |
| Geometry | `voidai geometry`, `geometric.py` | 24-shape atlas and 10 symbolic families |
| Schumann | `voidai geometry schumann`, `voidai scan schumann` | Physical Earth-ionosphere reference modes |
| KPI | `voidai calibrate`, `scripts/calibrate_kpi.py` | Bounded calibration sweep over symbolic settings |
| Markov | `voidai markov`, `markov.py` | Stationary distribution, simulation, entropy rate |
| PHB / continuity | `voidai engine`, `voidai continuity` | Symbolic control state and local memory |
| Forecast | `voidai predict`, `voidai chronovisor` | Horizons, scenarios, indicators, falsifiers, confidence |

## Symbolic brainstem map

The map is a communication device, not a biological model.

| Runtime control | Symbolic analogue | Actual function |
|---|---|---|
| PHB reflex gate | brainstem | Deterministic routing and state gates |
| PHB coherence / veil | thalamic broadcast | Selects one bounded workspace item |
| Continuity, memory mesh | hippocampal recall | Recalls stored turns and summaries |
| PHB working / circuits | cortical workspace | Styles and budgets one reply |
| Clock and resonance | cerebellar timing | Advances ticks and reports phase |
| Alice / Nora layer | expressive output | Delivery, not feeling or sentience |

There is no hidden organ, no measured brainstem state, and no route to
superintelligence in this mapping.

## What "all answers" means here

The system can answer more benign questions because it has:

- a clear no-canned-refusal instruction,
- deterministic references for maths, science, DNA, geometry, Schumann, KPI,
  Markov, and continuity,
- bounded local catalogs rather than a single prompt,
- a complete-answer contract.

It does **not** have every answer. No finite model or index does. "Unlock all
answers to life" is omniscience, not a software feature. The honest claim is:
"more coverage, clearer labels, and a known boundary."

## Prediction and cures

- Prediction is a structured forecast with a horizon, scenarios, leading
  indicators, falsifiers, and confidence. It is not exact foresight.
- A cure is established by controlled experiments, clinical trials, regulatory
  review, and independent replication. A language model can summarize evidence
  and propose hypotheses. It cannot declare a cure.
- The biomedical catalog and `biomed.py` are reference material. They do not
  diagnose, prescribe, dose, or replace a clinician.

## Hugging Face publication

- `VOIDASI/voidasi-gpt-0.6b` is a trained CPU preview, not the full production
  model.
- `VOIDASI/voidasi-gpt` is a static Space that connects to a self-hosted
  OpenAI-compatible endpoint.
- The full production path is a reviewed QLoRA run on a CUDA host, followed by
  evaluation and the model card in `astra/MODEL_CARD.md`.
- The model card states the 13 modes, core rules, symbolic brainstem map, and
  out-of-scope limits.

## Verification

```bash
python3 -m unittest discover -s tests -v
PYTHONPATH=python-src python3 scripts/smoke_cli.py
PYTHONPATH=python-src python3 -m voidai audit
PYTHONPATH=python-src python3 -m voidai xref audit
python3 scripts/calibrate_kpi.py --quick
```

Passing these checks proves internal consistency, command coverage, and the
tested boundaries. It does not prove general intelligence, consciousness, or a
cure.
