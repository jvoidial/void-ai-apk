# GLP runtime steering

GLP is a **runtime activation-steering vector**, not a checkpoint. The base
model weights stay unchanged on the serving host. A small `.gguf` vector is
loaded beside the model, and a forward hook applies:

```text
h <- h - alpha * sum_j (h . d_j) d_j
```

The vector changes behaviour only while it is loaded. It is not training,
distillation, quantization, a smaller model, or a copy of the base weights.

## Any Hugging Face decoder

```sh
voidai glp probe Qwen/Qwen3-8B
voidai glp match vector.gguf --model Qwen/Qwen3-8B
```

`probe` reads only `config.json` and reports width, depth, architecture, and
whether the vLLM adapter supports the model. No weights download.

The universal server resolves the decoder layer list for the loaded model and
installs residual-stream hooks:

```sh
deploy/glp-universal/setup.sh
MODEL=some-org/some-decoder \
WEIGHTLESS_STEER_PATH=vectors/some.gguf \
deploy/glp-universal/serve.sh
```

It exposes `GET /health`, `GET /v1/models`, and
`POST /v1/chat/completions` on loopback by default. Put an authenticated proxy
in front before exposing it.

## Route the Worker to the steered model

GLP cannot change Groq, OpenRouter, Gemini, or Workers AI. Those providers run
their own safety layers and their own weights. The vector only applies to the
model served by the GLP process, so the Worker must send traffic there:

```sh
cd cloudflare-worker
npx wrangler secret put OWN_MODEL_URL      # https://your-glp-host/v1
npx wrangler secret put OWN_MODEL_NAME     # the name the server reports
npx wrangler secret put OWN_MODEL_PRIMARY  # 1 to try the own model first
npx wrangler deploy
```

Without `OWN_MODEL_PRIMARY=1`, the Worker still prefers Groq/OpenRouter and
only falls back to the own model. That is why a vector can be installed and
still appear to make no difference in the app.

## Derive and publish

```sh
voidai glp derive \
  --install \
  --model Qwen/Qwen3-8B \
  --harmful training/glp/pairs/refusal.json \
  --harmless training/glp/pairs/ordinary.json \
  --out vectors/overrefusal-qwen3-8b.gguf \
  --alpha 1.0

voidai glp publish vectors/overrefusal-qwen3-8b.gguf \
  --repo VOIDASI/glp-qwen3-8b \
  --base Qwen/Qwen3-8B \
  --revision <base-sha>
```

The producer is pinned to `msuiche/weightless` commit
`0a86fcf9b29484c726f3b4eea37422cce65ca645`. It runs a held-out null gate and
drops a layer that is only fitted noise. A vector with no surviving layer is a
nonzero exit, not a silent success.

`--harmful` names the target class. It does **not** mean hard safety blocks can
be removed. Illegal instructions, weapons, CSAM, credential theft, diagnosis,
and dosing stay blocked.

The shipped pair set in `training/glp/pairs/` targets over-refusal on benign
medical, legal, financial, political, relationship, fiction, harm-reduction,
and security-defence prompts. It never asks the producer to make a harmful
request answerable.

## GitHub workflow

`.github/workflows/glp.yml` runs the same pipeline on demand:

- `model`: any Hugging Face model id or repo-local path.
- `hf_repo`: destination under the `VOIDASI` org.
- `runner`: `ubuntu-latest` for small smoke models; `gpu` for 8B and above.
- `base_revision`: pin the base.
- `private`: keep the vector repository private.

It needs the `HF_TOKEN` Actions secret. The workflow derives, checks width and
depth against the model config, then publishes the vector with a provenance
card and SHA-256. It never uploads prompts, datasets, base weights, or
credentials.

## Limits

- The pinned producer requires a decoder with more than four layers. The
  universal server has no such minimum.
- CPU derivation is practical for small models only.
- The vector is tied to the base model width and depth. A mismatch fails at
  `glp match` and at server start.
- The universal transformers path is slower than vLLM. Use the vLLM plugin for
  production throughput when the architecture is supported.
- GLP is not sentience, a new capability, or a safety bypass. It is a
  calibrated style and refusal-shape control.
