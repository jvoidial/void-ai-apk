# VOIDAI GPT / VOIDASI GPT

> **Production basis:** the full own-model path is a QLoRA fine-tune of an
> Apache-2.0 base such as `gpt-oss-20b` or Qwen3-8B, served with vLLM. Use
> `voidai own-model` and [`docs/OWN_MODEL.md`](../docs/OWN_MODEL.md). The
> from-scratch decoder in this directory is a CPU smoke test and research path,
> not the production model basis.

VOIDAI GPT, also written VOIDASI GPT, is a complete decoder-only GPT implementation and training pipeline.
It is not a wrapper around a hosted API and it is not a copy of GPT-6 Astra. It
is the full model code: tokenizer, data preparation, transformer, training,
evaluation, generation, and an OpenAI-compatible server.

The architecture uses RoPE, RMSNorm, SwiGLU, tied embeddings, and causal
self-attention. The same source scales from a CPU smoke test to a 1B-parameter
configuration.

## Readiness check

```bash
voidai gpt
voidai gpt --require-torch
```

## Quick start

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r voidai-gpt/requirements.txt

python3 voidai-gpt/prepare.py \
  --input voidai-gpt/data/sample.txt \
  --out-dir voidai-gpt/data/tiny

python3 voidai-gpt/train.py \
  --config voidai-gpt/configs/tiny.json \
  --data-dir voidai-gpt/data/tiny \
  --out-dir voidai-gpt/out/tiny \
  --max-steps 200 --batch-size 8 --eval-interval 50 --eval-iters 5

python3 voidai-gpt/generate.py \
  --ckpt voidai-gpt/out/tiny/ckpt.pt \
  --tokenizer voidai-gpt/data/tiny/tokenizer.json \
  --prompt "VOIDAI is"
```

This is a real training run, but the sample is tiny. It proves the pipeline, not
model quality. Use a GPU and a large licensed corpus for a useful model.

## Automated full build

The full from-scratch build is automated:

```bash
python3 scripts/voidai_gpt_build.py --mode base --data /data/licensed-corpus
```

The GitHub Actions workflow `.github/workflows/build-voidai-gpt.yml` runs the
same command on a self-hosted GPU runner and can upload the packaged model to
Hugging Face. See [docs/VOIDAI_GPT_BUILD.md](../docs/VOIDAI_GPT_BUILD.md) for
modes, data, artifacts, and the difference between this custom architecture and
the QLoRA production path. A standard Transformers export is available below;
vLLM/TGI support for the custom architecture depends on their loader version.

## Transformers-compatible export

The custom decoder now has a standard Transformers wrapper:
`voidai-gpt/transformers_model.py`. It exposes `VoidAIConfig` and
`VoidAIForCausalLM` with the same RoPE, RMSNorm, SwiGLU, tied embeddings, and
state-dict names as `model.py`.

```bash
pip install -r voidai-gpt/requirements.txt
pip install -r voidai-gpt/requirements-transformers.txt

python3 scripts/export_hf_model.py \
  --config voidai-gpt/configs/tiny.json \
  --out-dir dist/voidasi-transformers \
  --smoke-train-steps 50
```

The exporter writes a byte-level tokenizer, `model.safetensors`, `config.json`,
the custom model code, and `verification.json`. It reloads the saved model with
`AutoModelForCausalLM` and checks that the logits match the in-memory model.
`max_logit_diff` must be near zero.

Convert an existing `voidai-gpt` checkpoint:

```bash
python3 scripts/export_hf_model.py \
  --checkpoint dist/voidai-gpt-build/voidai-gpt-base/pytorch_model.pt \
  --out-dir dist/voidasi-transformers-base
```

The checkpoint's saved config is used when `--config` is omitted. Load the
result with:

```python
from transformers import AutoModelForCausalLM, AutoTokenizer

model = AutoModelForCausalLM.from_pretrained(
    "dist/voidasi-transformers", trust_remote_code=True
)
tokenizer = AutoTokenizer.from_pretrained("dist/voidasi-transformers")
```

A tiny smoke export is a real trained checkpoint, not a claim of quality. It
proves the architecture, tokenizer, save/load path, and generation path work.
Use a GPU and a reviewed corpus for a useful model.

## Hosted without a GPU

A Cloudflare-hosted OpenAI-compatible endpoint is live:

```text
https://voidai-gpt.jacoboliverrevellangel.workers.dev/v1/chat/completions
```

It serves OpenAI's open-weight `gpt-oss-20b` with the VOIDAI Astra prompt. It is
the hosted persona path, not this from-scratch checkpoint. See
[`../cloudflare-worker/VOIDAI_GPT_HOSTING.md`](../cloudflare-worker/VOIDAI_GPT_HOSTING.md).

## Tiny demo checkpoint

The v1.8.55 release includes `voidai-gpt-tiny-demo.pt` and
`voidai-gpt-tiny-demo-tokenizer.json`. It is a 0.9M-parameter model trained for
2,000 steps on the public repository docs. It is useful for testing the server,
not for production answers.

```bash
python3 voidai-gpt/serve.py \
  --ckpt voidai-gpt-tiny-demo.pt \
  --tokenizer voidai-gpt-tiny-demo-tokenizer.json \
  --host 127.0.0.1 --port 8000
```

```bash
curl -s http://127.0.0.1:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"What is VOIDAI?"}],"max_tokens":60}'
```

## Evaluation suite

`scripts/eval_gpt.py` evaluates a checkpoint without a hosted API:

```bash
python3 scripts/eval_gpt.py \
  --ckpt voidai-gpt/out/tiny/ckpt.pt \
  --tokenizer voidai-gpt/data/tiny/tokenizer.json \
  --data-dir voidai-gpt/data/tiny
```

It reports parameter counts, perplexity, deterministic generation, tokens per
second, and a small Monte Carlo sweep over seeds and temperatures. The same
harness accepts a 1B checkpoint on a GPU host.

Tiny CPU smoke run from the repository sample:

- 886,400 parameters
- 120 training steps
- validation perplexity 18.19
- deterministic generation: yes
- 16 new tokens in about 0.03 s on CPU

The tiny model output is mostly noise. That is expected. The run proves the
pipeline and the evaluation harness, not model quality.

## Configs

| Config | Layers | Width | Heads | Block | Approx params | Hardware |
|---|---:|---:|---:|---:|---:|---|
| `tiny.json` | 4 | 128 | 4 | 128 | 0.9M | CPU |
| `small.json` | 6 | 384 | 6 | 256 | 10.7M | CPU / small GPU |
| `base.json` | 12 | 768 | 12 | 512 | 85M | 1 GPU |
| `medium.json` | 24 | 1024 | 16 | 512 | 304M | 1-4 GPUs |
| `1b.json` | 24 | 2048 | 16 | 1024 | 1.2B | 8+ GPUs or long rented run |

Chinchilla-style guidance: about 20 tokens per parameter. An 85M model wants
roughly 1.7B tokens. A 1.2B model wants roughly 24B tokens. Training a 1B model on
a laptop is not realistic; the code is ready for a GPU host.

## Data

`prepare.py` accepts `.txt`, `.json`, or `.jsonl`. For conversations it reads
`messages` arrays and writes role markers such as `<|user|>` and
`<|assistant|>`. It writes:

- `train.bin` and `val.bin` token shards
- `tokenizer.json`
- `meta.json`

The default tokenizer is a dependency-free byte tokenizer with vocabulary 260.
For GPT-2 BPE:

```bash
pip install transformers
python3 voidai-gpt/prepare.py --input data.jsonl --out-dir data/gpt2 --tokenizer gpt2
```

Use only text you have the right to train on. Do not train on other people's
private conversations or on closed-model outputs that their terms forbid.

## Train

```bash
python3 voidai-gpt/train.py \
  --config voidai-gpt/configs/base.json \
  --data-dir voidai-gpt/data/corpus \
  --out-dir voidai-gpt/out/base \
  --max-steps 20000 \
  --batch-size 16 \
  --grad-accum 4 \
  --dtype bfloat16 \
  --eval-interval 500 \
  --save-interval 1000
```

Resume:

```bash
python3 voidai-gpt/train.py ... --resume voidai-gpt/out/base/ckpt.pt
```

The checkpoint contains the model, optimizer, config, and step. `--compile`
uses `torch.compile` when available.

## Generate and evaluate

```bash
python3 voidai-gpt/generate.py --ckpt out/base/ckpt.pt --prompt "Explain VOIDAI modes" --max-new-tokens 120
python3 voidai-gpt/eval.py --ckpt out/base/ckpt.pt --data-dir data/corpus --prompts prompts.jsonl
```

`eval.py` reports validation perplexity and saves prompt responses as JSON.

## Serve to the Cloudflare Worker

`serve.py` is a stdlib-only OpenAI-compatible server:

```bash
python3 voidai-gpt/serve.py \
  --ckpt voidai-gpt/out/base/ckpt.pt \
  --tokenizer voidai-gpt/data/corpus/tokenizer.json \
  --host 0.0.0.0 --port 8000 \
  --model-name voidai-gpt \
  --api-key "$VOIDAI_MODEL_KEY"
```

It exposes:

- `GET /health`
- `GET /v1/models`
- `POST /v1/chat/completions`

Then set the Worker secrets:

```bash
cd cloudflare-worker
npx wrangler secret put OWN_MODEL_URL       # https://your-host.example.com
npx wrangler secret put OWN_MODEL_NAME      # voidai-gpt
npx wrangler secret put OWN_MODEL_KEY       # same value as --api-key
npx wrangler secret put OWN_MODEL_PRIMARY   # 1 to try VOIDAI GPT first
npx wrangler deploy
```

The Worker already supports `OWN_MODEL_URL`, `OWN_MODEL_NAME`,
`OWN_MODEL_KEY`, and `OWN_MODEL_PRIMARY`. It also reads a public endpoint from
the Supabase `voidai_models` registry.

## Symbolic protocol

The GPT and BOT share `voidai.symbolic`, a bounded command surface over the
existing vortex, geometry, boundary, and vocabulary modules. Ritual names map
to deterministic software actions; they do not claim physical, medical, magical,
or supernatural effects.

```bash
voidai symbolic describe
voidai symbolic vortex --seed phone
voidai symbolic classify "quantum healing"
```

```text
/symbolic vortex
/symbolic classify astrology
```

See [docs/SYMBOLIC_PROTOCOL.md](../docs/SYMBOLIC_PROTOCOL.md).

## Relationship to Astra

- `astra/` fine-tunes OpenAI's open-weight `gpt-oss-20b` into the VOIDAI Astra
  assistant. Best quality per GPU hour.
- `voidai-gpt/` is the full from-scratch model and training stack. Best for
  ownership, inspection, and small on-device models.

Both can be served behind the same Worker. Use Astra for quality and VOIDAI GPT
for a fully owned small model.

## Licensing and honesty

The code in this directory is part of VOIDAI and follows the repository license.
Open-weight bases keep their own licenses. See `MODEL_SOURCES.md`.

A model trained on the included sample is not a production assistant. It will
produce weak text. The deliverable here is the complete, runnable pipeline, not
a claim that a 0.8M-parameter checkpoint is GPT-6.
