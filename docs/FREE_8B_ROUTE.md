# Free route to the 8B Astra model

This page is the practical answer to "can I train the full 8B model for free?"

## First, the honest definition

The production path in this repository is a **QLoRA fine-tune of
`Qwen/Qwen3-8B`**, not an 8B from-scratch pretrain. That distinction matters:

| Run | Memory floor | Free-tier reality |
| --- | --- | --- |
| 8B QLoRA, 4-bit base, adapter only | 12-16 GB VRAM | Possible on a free T4 with short sequences and checkpointing |
| 8B full fine-tune | roughly 100+ GB VRAM | Not available on any general free tier |
| 8B from-scratch pretrain on 140B tokens | a multi-GPU cluster | Not a free-tier workload; grants or paid compute only |

A 16 GB T4 can hold the 4-bit base and a small adapter. It cannot hold a full
8B optimizer state, a long-sequence batch, and a 16-bit merge at the same time.
The free route therefore produces an **adapter**, not merged weights. Merge it
later on a 24 GB+ GPU or a CPU host with enough RAM.

## Why Hugging Face and GitHub alone cannot train it

Both services are part of the production pipeline, but neither includes free
8B training compute:

- **Hugging Face Hub** stores models and datasets. **Spaces ZeroGPU** is for
  short inference calls (free accounts get roughly 2-5 GPU minutes per day),
  not a multi-hour trainer. **Jobs** run on prepaid credits; a T4 is about
  $0.40/hour and an A100-80GB about $2.50/hour. A zero balance cannot start a
  training job.
- **GitHub Actions** standard runners are CPU-only. Free minutes on a public
  repository do not become a free A100. GPU-powered larger runners require a
  Team or Enterprise Cloud plan and are billed per minute. A self-hosted GPU
  runner needs a GPU host that you already have or rent.
- The useful GitHub/Hugging Face roles are exactly what this repository now
  uses them for: code and CI, checkpoint storage, adapter publication, Space
  deployment, and recovery after a notebook dies.

So the missing piece is not a configuration switch in GitHub or Hugging Face.
It is one GPU account or allocation. The repository is wired to use it the
moment it exists.

## What is actually free or credit-backed

Quotas change. Check the provider page before starting. These are the useful
paths as of December 2026.

| Source | What you get | Main limit | Use for 8B |
| --- | --- | --- | --- |
| [Kaggle Notebooks](https://www.kaggle.com/docs/notebooks) | Roughly 30 GPU hours/week, 2x T4 16 GB | 12-hour session, no persistent service | Best free route: 4-bit QLoRA, checkpoint every 25 steps, resume |
| [Google Colab](https://research.google.com/colaboratory/faq.html) | Free T4, hours vary | Availability and session limits | Same recipe, less predictable |
| [Lightning AI](https://lightning.ai/pricing) | Free Studio plus monthly credits; T4/L4 sessions | 4-hour restarts on the free tier | Short runs and resume tests |
| [Modal](https://modal.com/pricing) | $30/month free compute | Pay-as-you-go above it | About 10-25 GPU-hours depending on GPU; [academic grants up to $10k](https://modal.com/academics) |
| [TPU Research Cloud](https://sites.research.google/trc/about/) | Free Cloud TPU cluster | Application, public research output, storage billed separately | Large experiments after porting the trainer to PyTorch/XLA or JAX |
| [UK AI Research Resource](https://www.gov.uk/government/publications/ai-research-resource) | Isambard-AI, Dawn, Zenith capacity | UK organisation application; allocation, not instant | Larger QLoRA or evaluation runs if approved |
| [EuroHPC AI Factories](https://eurohpc-ju.europa.eu/) | GPU hours for EU innovation projects | EU eligibility and application | Larger run if eligible; check the current call page |
| [NSF ACCESS](https://access-ci.org/) / [NAIRR](https://nairrpilot.org/) | US research allocations | US academic/nonprofit/federal eligibility | Not a UK route; do not apply if not eligible |
| [NVIDIA Inception](https://www.nvidia.com/en-us/startups/) | Partner credits and startup support | Company review | Gateway to Nebius/CoreWeave and cloud credits |
| AWS Activate, Google for Startups, Microsoft for Startups | $1K-$5K entry credits, larger tiers by referral | Entity and program review | Storage, serving, and a short A100 run |

Hugging Face ZeroGPU is free, but it is designed for short Spaces inference
calls, not multi-hour training. Hugging Face Jobs is paid on-demand hardware.
Do not treat either as a free 8B trainer.

## The free 8B QLoRA recipe

The repository now includes `scripts/free_8b_qlora.sh`. It selects a sequence
length from the visible VRAM, saves resumable checkpoints, and resumes the
newest checkpoint automatically.

### 1. Prepare a reviewed dataset

The seed set is for a smoke test, not production. A useful adapter needs
roughly 5,000-20,000 reviewed conversations with a consistent system prompt,
facet labels, and provenance.

```bash
python3 scripts/astra_seed_data.py --out astra/data/seed_conversations.jsonl
python3 training/build_dataset.py \
  astra/data/seed_conversations.jsonl \
  --system-prompt-file astra/system_prompt.txt \
  --out-dir astra/data
```

Validate the result before training:

```bash
PYTHONPATH=python-src python3 -m voidai facets check astra/data/train.jsonl --strict
```

### 2. Run on Kaggle or Colab

The maintained Colab lane, with the runtime check, the corpus check and a held-out
check built in:
[notebooks/VOIDASI-8B-COLAB-FREE.ipynb](https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-8B-COLAB-FREE.ipynb)

No GPU at all? [notebooks/VOIDASI-CPU-PRODUCTION.ipynb](https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-CPU-PRODUCTION.ipynb)
serves the quantized models on CPU, measures real throughput, and records the
numbers in `docs/CPU_BENCHMARK.json`. On four threads a 0.6B answers at 45.8 t/s
and an 8B at 6.4 t/s, and speculative decoding made it slower, not faster.

[notebooks/VOIDASI-COLAB-QLORA.ipynb](https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-COLAB-QLORA.ipynb)
detects the runtime and picks a lane: 4-bit QLoRA on `Qwen/Qwen3-8B` when a T4 is
attached, LoRA on `Qwen/Qwen3-0.6B` when it is not. Both lanes audit the corpus,
train, write a report, upload the adapter to `VOIDASI/voidasi-gpt-8b-adapter`, and
open a `train/colab-*` branch with the report.

Set `TECHNIQUE` in cell 1 to pick the adapter method: `qlora` is plain 4-bit
LoRA, `dora` adds a weight-decomposition magnitude vector, and `rslora`
rescales alpha by the square root of the rank. Packing is always on for the GPU
lane, because the corpus median answer is 151 characters and packing short
examples into full sequences is where most of the speedup comes from. Both
techniques are skipped with a warning on an Unsloth build that predates them.

Step 9 calls `scripts/build_production_model.py`, which merges the adapter into
its base and can export a GGUF. It refuses to start when the host cannot hold
the merge, and it refuses to merge an adapter into a base the adapter was not
trained on, because that produces a model that loads and does not work. Check
the plan without loading any weights:

    python3 scripts/build_production_model.py --base-model Qwen/Qwen3-8B \
        --adapter dist/adapter --out dist/merged --gguf dist/gguf --dry-run

The same recipe by hand:


```bash
git clone https://github.com/jvoidial/void-ai-apk.git
cd void-ai-apk
python3 -m pip install -r training/requirements.txt

# A short first run. Remove STEPS to use the epoch count.
# Set HUB_MODEL_ID to upload each checkpoint to a private HF repo.
HF_TOKEN=... HUB_MODEL_ID=VOIDASI/voidasi-astra-adapter \
STEPS=300 OUT=/kaggle/working/voidai-astra-free \
  bash scripts/free_8b_qlora.sh
```

On a 16 GB card the script uses sequence length 768. On 24 GB it uses 1536,
and on 40 GB+ it uses 2048 or 4096. Override with `SEQ=1024` if the card has
more headroom.

Planning time on one T4, with effective batch size 16:

- 5,000 examples, one epoch: about 310 optimizer steps, roughly 1-3 hours.
- 20,000 examples, one epoch: about 1,250 optimizer steps, roughly 6-12 hours.

That fits inside Kaggle's weekly allowance across sessions. If the card runs
out of memory, lower `SEQ` to 512 or `RANK` to 16 before reducing the dataset.

### 3. Resume after the session ends

Kaggle and Colab terminate sessions. Keep `OUT` on persistent storage and run:

```bash
SYNC_FROM_HUB=1 RESUME=auto \
HUB_MODEL_ID=VOIDASI/voidasi-astra-adapter \
OUT=/kaggle/working/voidai-astra-free \
  bash scripts/free_8b_qlora.sh
```

`SYNC_FROM_HUB=1` restores the newest `checkpoint-*` directories from the
private Hugging Face repository before training resumes. This is the recovery
path when the notebook's local disk is wiped.

The trainer saves `checkpoint-*` directories every `SAVE_STEPS` steps and keeps
the newest two by default. With `HUB_MODEL_ID` set, the checkpoint strategy also
uploads each saved adapter to the private Hugging Face repository, so a dead
notebook does not lose the run.

### 4. Evaluate before publishing

```bash
python3 scripts/serve_hf_model.py \
  --model Qwen/Qwen3-8B \
  --adapter /kaggle/working/voidai-astra-free \
  --port 8080
python3 training/eval_local.py \
  --base-url http://localhost:8080/v1 \
  --model voidai-astra-adapter \
  --out /kaggle/working/eval.json
```

### 5. Publish the adapter first

An adapter is a valid artifact. Publish it to a private Hugging Face model
repository together with the base-model id, training report, evaluation JSON,
and licence. Do not label it `production` until the evaluation gates pass.
`hf_publish.py` skips `checkpoint-*` and `.cache` by default, so the final
adapter repository does not contain the training scratch space.

```bash
python3 scripts/hf_publish.py \
  --model-dir /kaggle/working/voidai-astra-free \
  --repo-id VOIDASI/voidasi-astra-adapter \
  --private
```

### 6. Merge on a larger host

Set `MERGE=1` only on 24 GB+ VRAM, or run a CPU merge with enough RAM. A 16 GB
T4 will usually fail during a 16-bit merge even though training succeeded.

```bash
MERGE=1 OUT=/kaggle/working/voidai-astra-free \
  bash scripts/free_8b_qlora.sh
```

## Applying for a larger free allocation

Use the same project summary in `docs/GRANT_DRAFTS.md`, but ask for the right
thing:

- **8B QLoRA:** 50-150 A100/H100 GPU-hours is a realistic request for a
  5k-20k example run, evaluation, and retries. A single A100 40 GB or L40S 48 GB
  is enough for a comfortable run.
- **8B full pretrain:** 10,000+ H100 GPU-hours. Do not ask a free notebook tier
  for this, and do not describe a QLoRA adapter as a pretrained 8B model.

Applications need a legal entity, website, data-provenance list, compute request
in GPU-hours, evaluation plan, timeline, and public-sharing commitment where the
program requires it. Do not claim an award before it is issued.

## What not to do

- Do not run a free notebook as a permanent API server.
- Do not put `HF_TOKEN`, a Worker key, or a provider key in a notebook or repo.
- Do not train on OpenAI API outputs.
- Do not publish an adapter as a full model or claim it has the base model's
  weights.
- Do not merge on a 16 GB card and assume an out-of-memory failure means the
  training failed. The adapter is already saved.
