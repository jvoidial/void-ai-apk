---
title: VOIDASI GPT 0.6B
emoji: 🌀
colorFrom: indigo
colorTo: purple
sdk: docker
app_port: 7860
pinned: false
license: apache-2.0
---

# VOIDASI GPT 0.6B Space

This Space serves the public `VOIDASI/voidasi-gpt-0.6b` merged checkpoint as an
OpenAI-compatible CPU endpoint. It is the production serving path for the 0.6B
preview: the phone app, desktop client, terminal, and SDK connect to the
Cloudflare Worker, and the Worker can call this Space through `OWN_MODEL_URL`.

It is a 0.6B CPU preview, not the full 8B production model. It is not sentient,
not AGI, and not a physical measurement.

## Endpoints

- `GET /health`
- `GET /v1/models`
- `POST /v1/chat/completions`
- `POST /api/generate`

```bash
curl https://YOUR-SPACE.hf.space/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "voidasi-gpt-0.6b",
    "messages": [{"role": "user", "content": "Who are you?"}],
    "max_tokens": 128,
    "temperature": 0.6
  }'
```

The first request is slow because it loads about 1.1 GB of weights. `/health`
returns `loaded: false` until the background load finishes.

## Wire it into the Worker

Set these Worker variables or secrets:

```text
OWN_MODEL_URL=https://YOUR-SPACE.hf.space
OWN_MODEL_NAME=voidasi-gpt-0.6b
OWN_MODEL_PRIMARY=0
```

`OWN_MODEL_PRIMARY=1` tries the 0.6B model first. Leave it `0` to keep Groq as
the primary provider and use the Space as a fallback; CPU generation is slower
than the hosted providers.

If you set `SPACE_TOKEN` on the Space, set the same value as `OWN_MODEL_KEY` in
the Worker. The Worker sends both `Authorization: Bearer` and `X-VOID-KEY`.

## Limits

- CPU only; no GPU and no paid Inference Endpoint.
- `MAX_NEW_TOKENS` defaults to 64 and is capped at 2048. The measured CPU rate
  is about 3.4 tokens/s, so 64 tokens stays close to the Worker 20-second
  provider timeout.
- `MAX_INPUT_TOKENS` defaults to 4096.
- The Space has no persistent memory. Supabase and the Worker own memory.
- Do not put a Worker gate key, provider key, or Supabase service token in this
  Space or its README.

## Deploy

From the repository:

```bash
python scripts/deploy_hf_space.py --dry-run
python scripts/deploy_hf_space.py --repo-id VOIDASI/voidasi-gpt-0.6b-space
```

`HF_TOKEN` must have write access to the `VOIDASI` organisation. The script
creates a public Docker Space and uploads the four files in this directory.
