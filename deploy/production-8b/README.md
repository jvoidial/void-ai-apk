# Production 8B lane

This directory serves a VOIDASI 8B checkpoint with vLLM and an optional GLP
runtime steering vector. The model weights are the base checkpoint. The GLP
file is a few hundred kilobytes of per-layer directions; it does not replace or
shrink the weights.

## Host

- QLoRA training: one 24 GB GPU for 8B.
- Serving: one 24 GB GPU at 8k context, or more for concurrency.
- 14B: 32-48 GB training, 48 GB serving.
- 27B/70B/422B: multi-GPU or multi-node; see `docs/PRODUCTION_8B.md`.

## Install

```sh
deploy/production-8b/setup.sh
```

The setup script pins `msuiche/weightless` by commit and installs its vLLM
plugin. It does not download model weights or a steering vector.

## Serve

```sh
export MODEL=VOIDASI/voidasi-astra-8b
export WEIGHTLESS_STEER_PATH=/srv/vectors/voidasi-8b.gguf
export WEIGHTLESS_STEER_ALPHA=1.0   # optional; the file's alpha_default otherwise
deploy/production-8b/serve.sh
```

The script validates the vector with `voidai glp validate` before loading the
model. A vector with the wrong mode, hook point, layer ids, rank, or width fails
closed.

## Smoke

```sh
curl -s http://127.0.0.1:8000/v1/models
curl -s http://127.0.0.1:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"VOIDASI/voidasi-astra-8b","messages":[{"role":"user","content":"Say hello in one sentence."}]}'
```

A/B the vector with `WEIGHTLESS_STEER_ALPHA=0` for the stock arm. Check the
vLLM log for the `weightless GLP steering active` line; no line means stock
serving.

## Boundary

GLP is runtime activation steering. It is not a checkpoint, quantization,
distillation, or training. Keep the base model licence and the vector provenance
with the deployment. Do not describe a few-hundred-KB vector as a smaller model.
