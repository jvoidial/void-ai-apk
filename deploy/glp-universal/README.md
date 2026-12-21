# Universal GLP kit

This directory makes a GLP vector usable with **any Hugging Face causal
language model**, not only the architectures that have a vLLM adapter.

## Three lanes

| Lane | Engine | Use |
|---|---|---|
| Fast | vLLM + `weightless-steer` | 8B/14B/27B/70B production |
| Universal | `transformers` + residual hooks | any decoder, slower |
| Interop | rank-1 LoRA bake | stacks that only load PEFT adapters |

## Probe any model

```sh
voidai glp probe Qwen/Qwen3-8B
voidai glp probe mistralai/Mistral-7B-Instruct-v0.3 --revision main
```

The probe reads only `config.json`. It reports hidden size, decoder depth,
architecture, and whether the vLLM plugin has an adapter. No weights download.

## Derive a vector

Use paired, form-matched prompts. The pinned producer runs the held-out null
gate, so a direction that is only fitted noise is dropped instead of shipped.

```sh
voidai glp derive \
  --install \
  --model Qwen/Qwen3-8B \
  --harmful pairs/target.json \
  --harmless pairs/ordinary.json \
  --out vectors/voidasi-qwen3-8b.gguf \
  --alpha 1.0
```

`--harmful` is the target class (the behaviour you want to reduce), not a
license to remove every refusal. Keep hard blocks for illegal instructions,
weapons, CSAM, credential theft, diagnosis, and dosing.

## Serve a vector

Fast path for a supported architecture:

```sh
MODEL=VOIDASI/voidasi-astra-8b \
WEIGHTLESS_STEER_PATH=vectors/voidasi-qwen3-8b.gguf \
deploy/production-8b/serve.sh
```

Universal path for any decoder:

```sh
deploy/glp-universal/setup.sh
MODEL=some-org/some-decoder \
WEIGHTLESS_STEER_PATH=vectors/some.gguf \
deploy/glp-universal/serve.sh
```

Or:

```sh
voidai glp serve vectors/some.gguf --model some-org/some-decoder
```

`serve.py` validates the vector, resolves the decoder layer list, installs
forward hooks on the listed layers, and applies:

```text
h <- h - alpha * sum_j (h . d_j) d_j
```

It exposes `GET /health`, `GET /v1/models`, and `POST /v1/chat/completions`.
It binds to loopback by default. Put an authenticated proxy in front of it
before exposing it.

## Publish to Hugging Face

```sh
voidai glp publish vectors/voidasi-qwen3-8b.gguf \
  --repo VOIDASI/glp-voidasi-astra-8b \
  --base Qwen/Qwen3-8B \
  --revision <base-sha>
```

The publisher creates the model repository, writes a provenance card and
`glp-manifest.json`, uploads the vector, then re-downloads it and checks the
SHA-256. It never uploads prompts, datasets, model weights, or credentials.

## Check compatibility

```sh
voidai glp match vectors/voidasi-qwen3-8b.gguf --model Qwen/Qwen3-8B
```

A width or depth mismatch fails. The universal server refuses a vector layer
past the decoder depth. The vLLM plugin performs the same checks at boot.

## Boundary

GLP is runtime activation steering. It is not a checkpoint, quantization,
distillation, training, or a smaller model. The base weights stay on the
serving host; the vector changes behaviour only while it is loaded.
