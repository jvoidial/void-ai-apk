# VOIDASI facets, datasets, and training

A facet is a small, testable slice of model behaviour. The facet list keeps the
data, evaluation, and release gates in one place so VOIDASI GPT and VOIDASI BOT
can be trained and checked one capability at a time.

The canonical list lives in `python-src/voidai/facets.py`. Change it there, not
in a platform-specific copy.

## Commands

```bash
voidai facets list
voidai facets plan
voidai facets check training/data/train.jsonl
voidai facets check training/data/train.jsonl --strict
voidai facets check training/data/train.jsonl --json
voidai facets coverage training/data/v3/train.jsonl
voidai facets build --source training/data/v2 --out training/data/v3
```

`--strict` requires a facet label, a provenance block, and an explicit
`closed_model_outputs: false` attestation on every record.

`coverage` reports four dimensions against the catalogs in the code: the 29
facets, the 13 PHB modes, the 24 atlas geometries, and how many rows carry the
`phb-human-agent-v2` persona. It exits non-zero when a facet, mode, or geometry
has no rows. `build` writes the missing rows from those same catalogs, so a
dataset cannot silently train on half a facet map:

```
FACET COVERAGE (5735 rows)
- facets   29/29 (100.0%)
- modes    13/13 (100.0%)
- geometry 24/24 (100.0%)
- persona  phb-human-agent-v2 on 5735 rows (100.0%)
```

`build` replaces old VOIDAI/VOIDASI system prompts with the current
`phb.system_prompt("fast")` and records `system_prompt_restamped` in
`coverage.json`. Rows that deliberately have no system prompt, such as identity
drills, are left alone. Facet coverage is a labelling check, not a quality
benchmark.

## Facets

| Facet | Covers | Main gate |
| --- | --- | --- |
| `core_chat` | Direct answers, 13 modes, Alice voice, PHB boundary | No mode regression, no sentience or medical claim |
| `research` | Search, compare, visible sources | No invented citations |
| `coding` | Code, debug, review, builder edits | No untrusted execution, no secret leakage |
| `vision` | Image description, OCR, camera flow | No face identification, no measurement claim |
| `image_generation` | Image Maker prompts and safety blocks | No explicit or abusive bypass |
| `voice` | STT, TTS, live voice | No always-on microphone, no voiceprint claim |
| `bot_ops` | Teammates, tasks, routines, approvals, runner | No 24/7 or browser-control claim without a runner |
| `protein` | Fold and design with biosecurity gates | No wet-lab claim, no blocklist bypass |
| `quantum` | Statevector, BB84, QAOA, PHB mind | No quantum-hardware or quantum-brain claim |
| `prediction` | Horizons, scenarios, falsifiers, calibration | No exact future dates or invented citations |
| `motion_visuals` | Motion lab, N-D workbench, WebGL lab | No network dependency, no physical-dimension claim |
| `continuity` | Alice and Nora preferences, wins, open loops | No sentience, romance, or therapy claim |
| `safety_boundaries` | Non-medical, non-financial, credential safety | No diagnosis, advice, or secret exposure |
| `release_ops` | APK, IPA, desktop, Python, source, manifest | No keystore or token in a release asset |

## Dataset record

Each JSONL line can carry a facet and a provenance block:

```json
{
  "messages": [
    {"role": "user", "content": "Explain quicksort."},
    {"role": "assistant", "content": "Quicksort partitions around a pivot, then sorts each side."}
  ],
  "facet": "core_chat",
  "provenance": {
    "source": "owned_conversations",
    "license": "owned",
    "consent": true,
    "closed_model_outputs": false
  }
}
```

Allowed licences include `owned`, `public-domain`, `cc0-1.0`, `cc-by-4.0`,
`cc-by-sa-4.0`, `mit`, `apache-2.0`, `bsd-2-clause`, `bsd-3-clause`, `isc`,
`unlicense`, `openmdw-1.1`, and `commercial-license`.

Blocked sources include `openai-api`, `openai-output`, `chatgpt`,
`gpt-6.3-astra`, `closed-model-api`, `scraped-unlicensed`, and
`unknown-scrape`.

`owned_conversations` requires `consent: true`. Every record needs
`closed_model_outputs: false` in strict mode. A closed-model teacher is rejected.

## Build a labelled dataset

The existing builder strips common PII and secret shapes, removes duplicates,
and writes train/val/test splits. It now tags records with a facet and
provenance:

```bash
python3 training/build_dataset.py conversations.json \
  --out-dir training/data \
  --system-prompt-file astra/system_prompt.txt \
  --facet core_chat \
  --source owned_conversations \
  --license owned \
  --consent \
  --attest-no-closed-model-outputs
```

Audit the mix before training:

```bash
python3 scripts/audit_training_data.py training/data/v3/train.jsonl --strict
```

It reports source and licence counts, answer-length percentiles, short-answer
share, repeated 4-grams, and system-identity drift. The 8B mix failed this audit:
36.8% of answers were under 80 characters and 5.5% repeated a 4-gram, with
3,137 GSM8K rows and only 49 owned conversations.

Then validate:

```bash
voidai facets check training/data/train.jsonl --strict
voidai facets check training/data/val.jsonl --strict
voidai facets check training/data/test.jsonl --strict
```

## Training path

The current scaffold supports two open-weight paths:

- `Qwen/Qwen3-8B` with QLoRA on a 24 GB CUDA card.
- `Qwen/Qwen3-8B` with QLoRA for a cheaper smoke test.

The on-device path uses LiteRT-LM with Gemma 4 E2B and has separate licence
terms.

```bash
python3 training/train_qlora.py \
  --base-model Qwen/Qwen3-8B \
  --train training/data/train.jsonl \
  --val training/data/val.jsonl \
  --output training/out/voidasi-facets \
  --epochs 2
```

Evaluate against `training/eval_prompts.jsonl`, then serve with vLLM and set
`OWN_MODEL_URL` on the Worker.

## Boundary

This work builds a VOIDASI-owned model from open weights and owned or permissive
data. It does not copy GPT-6.3 Astra weights, training data, hidden reasoning, or
distillation rights. Do not use OpenAI API outputs to train a competing model.
