# Ways to train or upload an 8B production model

The phone is a control surface: 0 local CPU and 0 local GPU. Every route below
runs elsewhere and publishes to Hugging Face. Pick the route by what you
already have, not by a configuration switch.

## Current assets

The VOIDASI organisation already has a cleared, owned corpus:

| Repository | What is in it |
|---|---|
| `VOIDASI/voidasi-production-curriculum` | 2,169 verified examples: 1,739 train, 214 validation, 216 test, with a manifest and SHA-256 |
| `VOIDASI/voidasi-production-prompts` | production prompt set and facets |
| `VOIDASI/voidasi-astra-seed` | reviewed Astra persona, mode, safety, and PHB calibration seed |

`VOIDASI/voidasi-gpt-0.6b` has real merged weights and an adapter.
`VOIDASI/voidasi-astra` is a card and status repository only; it has no 8B
weights yet. Do not change that status to production until the merged weights
and evaluation exist.

## Route comparison

| Route | What it produces | Compute | Best for |
|---|---|---|---|
| GitHub Actions + self-hosted CUDA runner | Merged QLoRA checkpoint | 24 GB GPU | Reproducible release builds |
| Kaggle or Colab free tier | Adapter, then merge later | Free T4, 12-hour sessions | First real 8B run at no compute cost |
| Rented GPU (RunPod, Lambda, Vast, Modal credits) | Merged checkpoint | 24-48 GB GPU | A known run time and a public endpoint |
| Upload an existing base plus GLP | Base weights plus a runtime vector | None for the base | Fastest behaviour change; no retraining |
| Grant allocation (UK/EU/US programmes) | Larger run | Applied GPU-hours | A funded multi-run production plan |

An 8B QLoRA adapter is a valid artifact. It is not an 8B pretrain and it is not
the base model's full weights. Do not label an adapter as a production merged
checkpoint until it is merged and evaluated.

## Route 1: GitHub Actions with a self-hosted GPU

The existing workflow is `build-astra.yml`. It runs QLoRA on a runner labelled
`gpu`, merges the adapter, writes a manifest, and can upload to Hugging Face.
The workflow checks out this repository only; stage the production curriculum
on the runner or extend the workflow before pointing `data` at it.

```sh
gh workflow run build-astra.yml \
  -f runner=gpu \
  -f base=Qwen/Qwen3-8B \
  -f data=training/data/train.jsonl \
  -f epochs=1 \
  -f upload_hf=true \
  -f hf_repo=VOIDASI/voidasi-astra-8b
```

Requirements:

- A self-hosted CUDA runner with the `gpu` label and at least 24 GB VRAM.
- `HF_TOKEN` with write access to `VOIDASI/voidasi-astra-8b`.
- Reviewed, provenance-labelled conversation data.
- A licence review for the base model.

Model-build dispatch is owner-gated: set `CLOUD_MODEL_BUILD=1`,
`CLOUD_MODEL_HF_REPO`, and the GitHub dispatch token only on an owner-controlled
Worker. The public gate must not be able to start an expensive training job.

## Route 2: Kaggle or Colab free adapter

```sh
git clone https://github.com/jvoidial/void-ai-apk.git
cd void-ai-apk
python3 -m pip install -r training/requirements.txt

git clone --depth 1 \
  https://huggingface.co/datasets/VOIDASI/voidasi-production-curriculum \
  /kaggle/working/corpus

HF_TOKEN=... HUB_MODEL_ID=VOIDASI/voidasi-astra-adapter \
TRAIN=/kaggle/working/corpus/train.jsonl \
VAL=/kaggle/working/corpus/val.jsonl \
STEPS=300 OUT=/kaggle/working/voidai-astra-free \
  bash scripts/free_8b_qlora.sh
```

The script selects a sequence length from visible VRAM and writes resumable
checkpoints. A free T4 usually cannot merge the final 16-bit model; merge on a
24 GB+ host or with a CPU merge that has enough RAM. See
[FREE_8B_ROUTE.md](FREE_8B_ROUTE.md) for the full session and resume commands.

## Route 3: Rented GPU

The same recipe runs on a rented 24-48 GB card. Keep the output on persistent
storage, then publish:

```sh
python3 scripts/hf_publish.py \
  --model-dir dist/voidasi-astra-8b \
  --repo-id VOIDASI/voidasi-astra-8b \
  --private
```

Use `--dry-run` first. The script refuses a directory without `config.json` or
`adapter_config.json`, skips `checkpoint-*`, and never prints the token. Make the
repository public only after the licence and evaluation review.

## Route 4: Upload a base and attach GLP

No training is required for this route. It changes behaviour at runtime:

```sh
voidai glp probe Qwen/Qwen3-8B
voidai glp derive --install \
  --model Qwen/Qwen3-8B \
  --harmful training/glp/pairs/refusal.json \
  --harmless training/glp/pairs/ordinary.json \
  --out vectors/voidasi-qwen3-8b.gguf
voidai glp publish vectors/voidasi-qwen3-8b.gguf \
  --repo VOIDASI/glp-voidasi-qwen3-8b \
  --base Qwen/Qwen3-8B
```

The base weights stay unchanged. GLP is runtime activation steering, not a
checkpoint, quantisation, distillation, or a smaller model. See
[GLP.md](GLP.md) and [PRODUCTION_8B.md](PRODUCTION_8B.md).

## Route 5: Grant or credit allocation

Apply for GPU-hours, not a free notebook tier. A realistic 8B QLoRA request is
50-150 A100/H100 GPU-hours for training, evaluation, and retries. A full 8B
pretrain is a different scale (roughly 10,000+ H100 GPU-hours) and should not be
described as a QLoRA run. See [GRANT_DRAFTS.md](GRANT_DRAFTS.md) and
[FREE_8B_ROUTE.md](FREE_8B_ROUTE.md).

## Before publishing

```sh
PYTHONPATH=python-src python3 -m voidai facets check astra/data/train.jsonl --strict
PYTHONPATH=python-src python3 -m voidai versions
python3 scripts/check_models.py --repo VOIDASI/voidasi-astra-8b
```

Do not train on closed-model outputs. Do not put `HF_TOKEN` in a notebook,
repository, app bundle, log, or release asset. Do not claim a model is
production-ready before the evaluation gates pass.

## Boundaries

- The 0.6B model is a CPU preview, not the 8B production model.
- Standard GitHub-hosted runners are CPU-only. A GPU runner is a separate host
  or a paid larger runner.
- Hugging Face stores artifacts and serves Spaces; it is not free 8B training.
- GLP changes refusal shape and style. It does not remove hard safety blocks for
  illegal instructions, weapons, CSAM, credential theft, diagnosis, or dosing.
