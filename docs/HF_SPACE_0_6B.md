# Serve VOIDASI GPT 0.6B from a free Hugging Face Space

This is the no-GPU cloud path for the model you already have.

The public `VOIDASI/voidasi-gpt-0.6b` repository is a complete preview bundle:
merged weights, adapter, tokenizer, model card, training report, and status.
`deploy/hf-space-0.6b/` serves it as an OpenAI-compatible Docker Space on CPU.

It is a 0.6B preview, not the full 8B production model. It is not sentient,
not AGI, and not a physical measurement.

## What the Space is

- Standard-library HTTP server, OpenAI-compatible `/v1/chat/completions`
- `GET /health`, `GET /v1/models`, `POST /api/generate`
- CPU only; no GPU, no paid Inference Endpoint
- Model loads on first use; `/health` reports `loaded: false` until finished
- `MAX_NEW_TOKENS` defaults to 64 to fit the Worker timeout
- Measured on this sandbox: about 3.4 tokens/s, 32 tokens in about 9 seconds

## Deploy

```bash
python scripts/deploy_hf_space.py --dry-run
HF_TOKEN=... python scripts/deploy_hf_space.py \
  --repo-id VOIDASI/voidasi-gpt-0.6b-space
```

The script creates a public Docker Space and uploads the four files. The model
itself stays in `VOIDASI/voidasi-gpt-0.6b`; the Space downloads it at startup.

## Wire the Worker

Set these on the existing Cloudflare Worker:

```text
OWN_MODEL_URL=https://YOUR-SPACE.hf.space
OWN_MODEL_NAME=voidasi-gpt-0.6b
OWN_MODEL_PRIMARY=0
```

`OWN_MODEL_PRIMARY=0` keeps Groq primary and uses the Space as a fallback. Set
it to `1` only if you want the slower 0.6B model first.

If `SPACE_TOKEN` is set on the Space, set the same value as `OWN_MODEL_KEY` on
the Worker. Never put a provider key, Worker gate key, or Supabase service token
in the Space.

## Client path

The APK and IPA already point at the Worker and Supabase. Installing the APK is
the client connection. The Space is a backend detail; it is not installed on
the phone.

The client adapter contract is in
[PHONE_CONNECT.md](PHONE_CONNECT.md#an-adapter-is-not-the-whole-production-stack).

## What this does not solve

- It does not train an 8B adapter.
- It does not make the 0.6B preview equal to the 8B production model.
- It does not remove the need for one GPU training run if you want 8B.
- Docker and Gradio Spaces on `cpu-basic` require a Hugging Face PRO subscription. Static Spaces are free. Do not describe the Docker Space as free-hosted unless the account has PRO or a self-hosted endpoint.
- A CPU Space sleeps when idle, so the first request after sleep is slow.

For 8B, train the adapter on a free Kaggle T4 with
[COMPUTE_NODE.md](COMPUTE_NODE.md), publish it with `scripts/hf_publish.py`, then
point the Worker at a serving endpoint for that model.
