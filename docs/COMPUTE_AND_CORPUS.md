# Compute and corpus: what is actually available

This page turns the "we need a corpus and compute" problem into a budget and a
first run. Prices and quotas are snapshots from late 2026. They change. Check
the provider page before you spend.

## What this machine can do

The current workspace has 4 vCPUs, 16 GB RAM, 25 GB disk, and no NVIDIA GPU.
That is enough for:

- the full Python test suite
- tokenizer work on small samples
- the 0.1B-parameter smoke model
- corpus sampling and validation
- packaging and release checks

It is not enough for a 1B-parameter pretrain. That needs a rented or granted
GPU.

## The honest budget ladder

| Tier | Params | Tokens | GPU-hours (planning) | Cost range | What it proves |
| --- | --- | --- | --- | --- | --- |
| Smoke | 0.1B | 2B | ~2 | $5-$12 | tokenizer, data loader, training loop, eval |
| First owned | 1B | 20B | ~241 | $479-$1,177 | a credible from-scratch VOIDASI model |
| Serious | 7B | 140B | ~11,800 | $23,475-$57,685 | a useful general model, not frontier |
| Frontier | 70B | 1.4T | ~1.18M | $2.35M-$5.77M | grants or investors only |

Assumptions: 6ND FLOPs, 35% MFU, 2.5x real-world overhead, H100 SXM at
$1.99-$4.89/GPU-hour. MoE models should use active parameters. These are
planning ranges, not quotes.

The 1B tier is the first one worth doing. It proves the corpus, tokenizer,
training loop, evaluation, and serving path without a year of budget.

For product quality now, QLoRA on an open-weight 8B-20B base is still cheaper
and better than a 1B from-scratch model. Use the 1B run to learn the pipeline,
not to beat the base model.

## GPU price snapshot

| GPU | VRAM | Low | High | Best use |
| --- | --- | --- | --- | --- |
| T4 | 16 GB | free on Kaggle | ~$0.40/hr | 8B adapter-only QLoRA at seq 768 |
| RTX 4090 | 24 GB | $0.34/hr | $0.74/hr | 7B-8B QLoRA, short context |
| L40S | 48 GB | $0.69/hr | $1.15/hr | 7B-8B QLoRA and inference |
| A100 80GB | 80 GB | $0.81/hr | $3.19/hr | 1B-8B workhorse |
| H100 80GB SXM | 80 GB | $1.99/hr | $4.89/hr | 1B-7B pretraining |
| H200 141GB | 141 GB | $3.59/hr | $5.29/hr | 13B-70B fine-tunes |

Sources: RunPod, Lambda, Vast.ai, and CoreWeave public pricing pages as
summarized by AltStreet and Klymentiev in November 2026. Marketplace prices
move daily. Spot instances can be reclaimed.

## Free and grant compute

### Free notebooks

| Program | Allowance | Limit |
| --- | --- | --- |
| Kaggle Notebooks | ~30 GPU hours/week, 2x T4 | 12-hour session; not for serving |
| Google Colab | Free T4, unpublished hours | Availability-limited |
| Lightning AI | Free-plan credits; 1 free Studio | 4-hour restarts; T4 sessions limited |
| Modal | $30/month free; academic grants up to $10k | Serverless burst jobs; application for the larger grant |

### Startup credit programs

| Program | Credits | Main condition |
| --- | --- | --- |
| NVIDIA Inception | No fixed cash; partner credits | Incorporated AI startup under 10 years |
| Nebius AI Lift | $5K-$150K + $10K inference | Inception member |
| AWS Activate | $1K-$5K self-funded; up to $200K portfolio | Portfolio needs an Org ID |
| Google for Startups | Up to $350K AI-first | VC-funded, up to Series A |
| Microsoft for Startups | Up to $150K Azure; $1K-$5K entry | Referral for the top tier |
| CoreWeave Accelerator | Custom credits | AI/ML startup review |
| RunPod Startup | Up to $1K | Startup under $1M raised |
| Vast.ai Startup | Up to $2.5K | AI workload migration |
| Groq for Startups | $10K inference | Selection or VC referral |

### Research allocations

| Program | What it gives | Who can apply |
| --- | --- | --- |
| TPU Research Cloud | Free Cloud TPU cluster | Researchers anywhere; public sharing required |
| NAIRR Pilot | In-kind GPU and cloud allocations | US academic, nonprofit, federal, or startup with a federal grant |
| EuroHPC AI Factories | Free GPU hours; Playground to 50K+ Fast Lane | EU SMEs and startups for innovation |

Hugging Face Hub and GitHub Actions are storage, deployment, and CI. Neither
includes free GPU training: HF Jobs are prepaid and GitHub GPU runners require a
paid Team or Enterprise plan. See
[FREE_8B_ROUTE.md](FREE_8B_ROUTE.md).

The 8B QLoRA recipe, VRAM limits, resume commands, and the honest difference
between an adapter and a from-scratch pretrain are in
[FREE_8B_ROUTE.md](FREE_8B_ROUTE.md).

The practical order for a bootstrapped team is:

1. Kaggle and Colab for the smoke tier.
2. NVIDIA Inception.
3. Modal or RunPod for the first paid run.
4. Nebius or a hyperscaler credit program for the 1B-7B tier.
5. EuroHPC or NAIRR only if you meet the eligibility rules.

Do not apply to a program you cannot use lawfully. Do not claim a grant you have
not been awarded.

## Corpus options

| Corpus | Approx tokens | Licence | Use |
| --- | --- | --- | --- |
| FineWeb | 15T | ODC-By 1.0 | English web baseline |
| FineWeb-Edu | 1.3T | ODC-By 1.0 | education-filtered web; 10BT sample is practical |
| Dolma 3 | 5.9T | ODC-By 1.0, check subsets | web, science PDFs, code, reference |
| RedPajama-Data-v2 | 20T dedup | Apache 2.0 tooling; per-source terms | custom filtering experiments |
| SlimPajama | 627B | Apache 2.0 | 1B-3B runs |
| The Stack v2 | code | per-document licence and opt-outs | code, only after licence filtering |
| Wikipedia | ~4B | CC BY-SA 4.0 | reference text; attribution and share-alike |
| TinyStories | ~0.5B | CDLA-Sharing-1.0 | 10M-100M smoke model |

For a 1B model at 20 tokens per parameter, you need about 20B tokens. FineWeb-Edu
or a filtered SlimPajama slice covers that. Do not download 15T tokens before
the tokenizer and data loader are measured.

## Use the new tools

Estimate a run:

```bash
voidai compute estimate --params-b 1 --tokens-b 20 --mode pretrain --gpu h100
voidai compute estimate --params-b 8 --tokens-b 0.01 --mode qlora --gpu rtx4090
```

See the ladder:

```bash
voidai compute plan
voidai compute corpora
voidai compute grants
```

Fetch a bounded, provenance-tagged sample:

```bash
python3 scripts/fetch_corpus_sample.py \
  --dataset HuggingFaceFW/fineweb-edu \
  --config sample-10BT \
  --rows 1000 \
  --out training/corpus/fineweb-edu-1k.jsonl
```

It writes `fineweb-edu-1k.jsonl` and a sidecar manifest with the dataset,
licence, attribution, row count, byte count, and SHA-256. The sample is for a
smoke test. For a full run, stream the dataset with `datasets` or download
Parquet shards directly.

Run the whole smoke path in one command:

```bash
python3 -m pip install numpy torch --index-url https://download.pytorch.org/whl/cpu
ROWS=200 STEPS=50 scripts/smoke_train_corpus.sh /tmp/voidai-corpus-smoke
```

It fetches the sample, tokenizes it, trains the 0.9M-parameter tiny model, and
runs the evaluator. The output is mostly noise. That is expected. It proves the
data, tokenizer, training loop, checkpoint, and eval path before you rent a GPU.

## Grant application checklist

Prepare these before applying:

- Incorporated entity and website
- One-paragraph product description
- Model card or model plan
- Data provenance and licence list
- Compute request in GPU-hours, not "as much as possible"
- Training plan with model size, tokens, sequence length, and batch size
- Evaluation plan with facet-level gates
- Timeline and expected outputs
- Public-sharing commitment where the program requires it
- Budget for storage, egress, and serving

For a 1B run, ask for 300-500 H100 hours. That covers the estimate plus retries
and evaluation. For a 7B run, ask for 15,000-25,000 H100 hours.

Draft text for NVIDIA Inception, Modal, Nebius, EuroHPC, NAIRR, TRC, and the
hyperscaler programs is in [GRANT_DRAFTS.md](GRANT_DRAFTS.md). Review it before
submitting. Do not claim an award that has not been issued.

For the no-weight symbolic track, see [WEIGHTLESS.md](WEIGHTLESS.md). It covers
veil and energy calibration, memory-state replay, and the toy statevector
control trace. It is not sentience, brain measurement, or quantum cognition.

For the end-to-end model and bot plan, see [BUILD_PATH.md](BUILD_PATH.md). For
the bounded symbolic archetype catalog, including `jesus-christ-0.1`, see
[ARCHETYPES.md](ARCHETYPES.md). The 0.1 value is a symbolic index, not a
physical energy or a measurement.

## What not to do

- Do not train on OpenAI API outputs.
- Do not download a corpus without checking its licence and subset terms.
- Do not commit multi-terabyte data to the repository.
- Do not claim a model is "GPT-6.3 Astra" because it uses the same prompt.
- Do not buy a GPU before the free tier has actually blocked the work.
- Do not skip the 0.1B smoke run. Most failures are data, tokenizer, and eval
  failures, not model-size failures.
