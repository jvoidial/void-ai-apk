# Remote models

VOIDAI keeps two separate layers:

- **Weightless symbolic calibration** in `python-src/voidai/weightless.py`:
  bounded thresholds, replay, memory state, and a non-sentience disclosure.
  It has no neural weights and no gradient updates.
- **Answer engines**: the Worker providers, a VOIDAI-owned fine-tune, or an
  optional remote OpenAI-compatible model.

A remote model can improve answer quality without changing the weightless
layer. It is an answer engine, not a replacement for calibration, memory, PHB,
or the safety boundary.

## DeepSeek V4.1 Flash 1214

Source: [deepseek-ai/DeepSeek-V4.1-Flash-1214](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214)

| Field | Value |
|---|---|
| Parameters | 763,205,315,794 total (about 763B), FP8/I8 MoE |
| Context | 1,048,576 tokens |
| Licence | MIT |
| Pipeline | image-text-to-text |
| Library | Transformers, custom `deepseek_v41` architecture |
| Reference serving | DeepSeek inference code with 8-way model parallel |
| App/Worker weights | Not bundled and not supported |

The model card reports strong coding-agent and terminal benchmarks, a 1M-token
context, and a reference implementation that expects multi-GPU model parallel.
At about 763 GB before serving overhead, it does not fit a Mac, a Windows
desktop, Termux, Android, iOS, a normal Cloudflare Worker, or a single consumer
GPU.

At the time of this scan the Hugging Face API listed no hosted inference
provider for this repository. A deployment needs your own GPU host or a
provider that exposes an OpenAI-compatible endpoint and supports the
`deepseek_v41` architecture. Verify the provider before relying on it.

## Use it from the CLI or BOT

Point the existing OpenAI-compatible client at the host. The weightless layer
stays local and unchanged.

```bash
export OPENAI_BASE_URL="https://your-deepseek-host.example.com/v1"
export OPENAI_API_KEY="your-endpoint-key"
export VOIDAI_MODEL="deepseek-v4.1-flash-1214"

voidai "Review this design"
voidai-bot --model deepseek-v4.1-flash-1214
```

The same connection can be passed explicitly:

```bash
voidai --base-url https://your-deepseek-host.example.com/v1 \
  --model deepseek-v4.1-flash-1214 "hello"
```

`voidai models` lists the entry as remote-only. It does not change the default
route.

## Use it behind the Worker

The Worker already supports an OpenAI-compatible own-model endpoint:

```bash
cd cloudflare-worker
npx wrangler secret put OWN_MODEL_URL   # https://your-deepseek-host.example.com/v1
npx wrangler secret put OWN_MODEL_NAME  # deepseek-v4.1-flash-1214
npx wrangler secret put OWN_MODEL_KEY   # endpoint bearer key
npx wrangler secret put OWN_MODEL_PRIMARY  # 1 to try it first
npx wrangler deploy
```

Keep the key in Worker secrets. Do not put it in the app, a release asset, or a
public model repository.

## Teacher data for your own model

DeepSeek V4.1 Flash can act as a teacher for a smaller VOIDASI model. The
student learns the voice and coverage; the weightless layer still supplies the
boundary and replay labels.

```bash
voidai own-model teacher prompts.jsonl \
  --base-url https://your-deepseek-host.example.com/v1 \
  --model deepseek-v4.1-flash-1214 \
  --api-key-env OPENAI_API_KEY \
  --out-dir training/data/teacher \
  --consent \
  --attest-open-weight-teacher \
  --attest-output-review
```

The output includes `train.jsonl`, `val.jsonl`, `test.jsonl`, and
`teacher-manifest.json`. Each record records the teacher model, licence,
open-weight attestation, weightless label, and non-sentience disclosure. The
script requires all three attestations and never downloads teacher weights.
Review the model card and output terms before training.

For the full teacher-to-student build, use:

```bash
python3 scripts/build_voidasi_full.py \
  --teacher-base-url https://your-deepseek-host.example.com/v1 \
  --teacher-model deepseek-v4.1-flash-1214 \
  --teacher-api-key-env DEEPSEEK_API_KEY \
  --base deepseek-r1-qwen3-8b \
  --out-dir dist/voidasi-full \
  --consent --attest-open-weight-teacher --attest-output-review \
  --run
```

It trains a QLoRA student on `deepseek-ai/DeepSeek-R1-0528-Qwen3-8B` (MIT),
merges the adapter, and writes a model card plus a hashed manifest. It requires
CUDA and the training extras and does not publish automatically.

## What stays unchanged

- `python-src/voidai/weightless.py` remains dependency-free and contains no
  `torch`, `transformers`, `tensorflow`, or `jax` import.
- `training/weightless/` replay sets and calibration reports are unchanged.
- The PHB boundary, non-sentience disclosure, and mode contract are unchanged.
- The default Worker route is unchanged unless you set `OWN_MODEL_PRIMARY=1`.

## Smaller options for local or low-cost use

If the goal is an immediate local benefit, use a smaller base instead of a 763B
remote model:

- Qwen3-8B or Qwen3-14B for a QLoRA fine-tune on a 12-24 GB GPU.
- gpt-oss-20b for the existing hosted Astra path.
- Gemma 4 E2B or Gemma 3 1B for on-device fallback.

See [OWN_MODEL.md](OWN_MODEL.md) for the QLoRA and vLLM path.
