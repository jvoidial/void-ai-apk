# Production 8B and beyond

The terminal is the control surface. The model is not built or served on the
phone. A GitHub Actions CUDA runner builds it, Hugging Face stores it, a GPU host
serves it with vLLM, and the Worker routes users to it.

## What changed in the latest methods

The X timeline has several distinct techniques that are often mixed together:

| Method | What it edits | Size | Works on MoE / quantized | Production fit |
|---|---|---:|---|---|
| Weight-space abliteration | Residual writers `W' = W - s B B^T W` | 0.99-1.7 MB basis | Dense bake is practical; MoE bake explodes | Checkpoint-bound |
| GLP runtime projection | Residual stream `h <- h - a(h.d)d` | A few hundred KB | Yes; architecture-blind | Best 8B+ and MoE path |
| Rank-1 LoRA bake | `dW = -a d(d^T W)` | About 1.4 MB | Dense only | Interop with LoRA stacks |
| Audio "weight-phreaking" | Transports a small patch as OFDM tones | 477-1,367 bytes | The patch is carried, not the model | Transport, not compression |
| Selective refusal calibration | Direction from paired prompts | 1-3 MB | Dense; runtime or baked | Safer product policy |

The useful scale-up is **GLP runtime steering**, not a sound byte.

Reference implementation: [msuiche/weightless](https://github.com/msuiche/weightless).
It ships GLP vectors, a vLLM plugin, SGLang support, and a TensorFold recipe. The
published examples cover 3B through 743B, including MoE and NVFP4 bases.

Other current projects worth reading:

- [AIAnytime/ablate](https://github.com/AIAnytime/ablate) - directional
  ablation with a KL-guided search and judge harness.
- [JakeATX/freeweights](https://github.com/JakeATX/freeweights) - zero-retraining
  runtime refusal projection for llama.cpp.
- [6jack6/ablitaration](https://github.com/6jack6/ablitaration) - selective
  refusal localization and capability preservation.
- [HereticEvalBench/heretic-eval-bench](https://github.com/HereticEvalBench/heretic-eval-bench)
  - reproducible refusal, capability, and drift measurements.

## Why GLP scales further than a weight patch

A weight-space patch is bound to one checkpoint revision and one architecture.
On a 422B MoE the residual writers are per-expert, so baking the direction
produces thousands of rank-1 adapters against quantized weights. GLP applies at
the residual stream, after the writers, so one small vector works across the
quantized base and does not need a new checkpoint upload.

GLP also keeps `alpha` at serve time. You can A/B `alpha=0` (stock) against the
file default without rebuilding or re-uploading weights.

## Sizing

| Lane | Base | Training | Serving | Status |
|---|---|---|---|---|
| 0.6B | `Qwen/Qwen3-0.6B` | CPU or 4 GB GPU | CPU or 8 GB GPU | Preview |
| 8B | `Qwen/Qwen3-8B` | 24 GB GPU, QLoRA 4-bit | 24 GB GPU at 8k | Production |
| 14B | `unsloth/Qwen3-14B` | 32-48 GB GPU | 48 GB GPU at 8k | Production |
| 27B | `Qwen/Qwen3.8-27B` | 1 x 80 GB or 2 x 48 GB | 1 x 80 GB or 2 x 48 GB | Scale-out |
| 70B | `meta-llama/Llama-3.3-70B-Instruct` | 4 x 80 GB or 8 x 48 GB | 2 x 80 GB 4-bit, TP=2 | Scale-out |
| 422B | `mistralai/NemoChonk-Flash-422B-A24B-Preview` | Multi-node H100/B300 | 8 x H100 80 GB or 4 x B300, quantized | Research |

Those are planning floors, not benchmark guarantees. Context length, batch
size, KV cache, and quantization change the real requirement.

## Published 0.6B over-refusal vector

`VOIDASI/glp-qwen3-0.6b` is the first public vector from the CPU lane. It is
derived from `training/glp/pairs/` against `Qwen/Qwen3-0.6B`, passes
`voidai glp match`, and ships with `glp-manifest.json` and a SHA-256. It is a
behaviour probe for the pipeline, not the 8B production model.

```sh
curl -L -o glp-qwen3-0.6b.gguf \
  https://huggingface.co/VOIDASI/glp-qwen3-0.6b/resolve/main/glp-qwen3-0.6b.gguf
voidai glp validate glp-qwen3-0.6b.gguf
MODEL=VOIDASI/voidasi-gpt-0.6b WEIGHTLESS_STEER_PATH=glp-qwen3-0.6b.gguf \
  deploy/glp-universal/serve.sh
```

The universal server disables Qwen thinking and strips any `<think>` block,
so a preview reply does not look like an empty refusal.

## Published 8B merged candidate

`VOIDASI/voidasi-gpt-8b` is the merged output of
`VOIDASI/voidasi-gpt-8b-adapter` into `Qwen/Qwen3-8B`. It carries five
bfloat16 shards (16.4 GB) and a `merge-manifest.json` with the base revision,
adapter SHA-256, rank, alpha, and scaling. The merge is reproducible with
`scripts/merge_adapter_streaming.py`.

It is a candidate, not a production release, until it passes the base-vs-
adapter behaviour evaluation on the same prompts used for the 0.6B audit.

## Full production Colab notebook

`notebooks/VOIDASI-8B-FULL-PRODUCTION.ipynb` resumes from the published
adapter checkpoint, trains the full production corpus at 2048 tokens,
stream-merges the result, evaluates base vs merged, derives the 8B GLP
vector, and publishes `MODEL_STATUS.json`. Use an A100 40 GB for the
complete pipeline. An L4 24 GB can train, merge, and evaluate, but not
derive the 8B GLP vector. A free T4 is not enough for full production.

## Build an 8B production model

To merge an existing adapter without a GPU, dispatch `merge-8b.yml`. It streams
one base shard at a time through a standard GitHub runner, then uploads the
merged shards and manifest.

```sh
gh workflow run merge-8b.yml \
  -f base=Qwen/Qwen3-8B \
  -f adapter=VOIDASI/voidasi-gpt-8b-adapter \
  -f repo=VOIDASI/voidasi-gpt-8b
```

The full training workflow is `build-astra.yml`. It runs QLoRA on a self-hosted
runner labelled `gpu`, merges the adapter, writes a manifest, and optionally
uploads to Hugging Face.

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

- A self-hosted CUDA runner with the `gpu` label and enough VRAM.
- `HF_TOKEN` with write access to the target repository.
- Reviewed conversation data. Do not train on closed-model outputs.
- A licence review for the base model.

The workflow is expensive. The public Worker gate must not be able to dispatch it
by default. Set `CLOUD_MODEL_BUILD=1`, `CLOUD_MODEL_HF_REPO`, and the GitHub
dispatch token only on an owner-controlled Worker.

## Serve with GLP

```sh
deploy/production-8b/setup.sh
export MODEL=VOIDASI/voidasi-astra-8b
export WEIGHTLESS_STEER_PATH=/srv/vectors/voidasi-8b.gguf
export WEIGHTLESS_STEER_ALPHA=1.0
deploy/production-8b/serve.sh
```

Audit the vector before serving:

```sh
voidai glp inspect /srv/vectors/voidasi-8b.gguf
voidai glp validate /srv/vectors/voidasi-8b.gguf
voidai glp plan 8b
voidai glp plan 27b
voidai glp plan 422b
```

The inspector is stdlib-only. It checks the GLP mode, hook point, spec version,
per-layer ids, rank, width, orthonormality, finite values, and the base pin.
A vector with the wrong operation fails closed rather than producing silently
wrong output.

## Build a GLP vector for any Hugging Face model

The universal kit is in [deploy/glp-universal](../deploy/glp-universal/README.md).
It probes any model config, derives with the pinned `captain-vector` producer,
serves through vLLM or universal transformers hooks, and publishes the vector
with a provenance card.

```sh
voidai glp probe Qwen/Qwen3-8B
voidai glp derive --install   --model Qwen/Qwen3-8B   --harmful pairs/target.json   --harmless pairs/ordinary.json   --out vectors/voidasi-qwen3-8b.gguf
voidai glp match vectors/voidasi-qwen3-8b.gguf --model Qwen/Qwen3-8B
voidai glp publish vectors/voidasi-qwen3-8b.gguf   --repo VOIDASI/glp-voidasi-astra-8b --base Qwen/Qwen3-8B
```

For an architecture without a vLLM adapter:

```sh
voidai glp serve vectors/voidasi-qwen3-8b.gguf --model Qwen/Qwen3-8B
```

Derivation needs `torch`, `transformers`, `safetensors`, and `gguf`; serving
needs the plugin (vLLM) or `transformers` (universal hooks). Start with the
published Qwen lane, then calibrate a VOIDASI vector on our own paired prompts.

Do not ship blanket abliteration to every user. The product policy is selective
refusal calibration: reduce over-refusal on benign prompts, keep hard blocks for
illegal instructions, weapons, CSAM, credential theft, diagnosis, and dosing,
and measure both delivery and capability drift.

## Cost reality

- Client: 0 local CPU and 0 local GPU.
- GitHub Actions: build minutes or a self-hosted GPU runner.
- Hugging Face: model storage; Docker/Gradio Spaces require PRO on `cpu-basic`.
- GPU serving: the dominant cost. A refusal patch does not reduce it.
- Cloudflare and Supabase: routing and state, not model compute.

## Boundary

GLP is runtime activation steering. It is not a checkpoint, quantization,
distillation, training, or a smaller model. The base weights stay on the serving
host. The few-hundred-KB vector changes behaviour only while it is loaded.
