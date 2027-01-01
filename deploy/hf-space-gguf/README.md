---
title: VOIDASI GGUF
emoji: 🌫️
colorFrom: indigo
colorTo: purple
sdk: docker
app_port: 7860
pinned: false
license: apache-2.0
---

# VOIDASI GPT 0.6B, running on CPU

This Space serves the real VOIDASI fine-tune, `VOIDASI/voidasi-gpt-0.6b`, from
the quantized GGUF file `VOIDASI/voidasi-gpt-0.6b-gguf`. llama.cpp does the
inference on the Space's CPU. There is no provider, no API key and no GPU in the
path.

- Chat page at `/`.
- `GET /health` reports whether the weights are loaded.
- `GET /v1/models` and `POST /v1/chat/completions` speak the OpenAI schema, so
  the Cloudflare Worker can use this Space as `OWN_MODEL_URL`.

## Numbers

Q4_K_M, 373 MiB, measured on 4 vCPU with llama.cpp `b1-4ce0974`: 292 tok/s
prompt, 59 tok/s generation. A free Space has fewer cores, so expect roughly
10-40 tok/s. The Space sleeps when idle; the first request after a sleep pays
the container start.

## What it is not

- Not the 8B production model. This is the 0.6B preview.
- Not a frontier model. Answers are short and sometimes wrong.
- Not sentient. VOIDASI's consciousness layer is symbolic.

## Environment

| Variable | Default | Purpose |
| --- | --- | --- |
| `GGUF_REPO` | `VOIDASI/voidasi-gpt-0.6b-gguf` | weights repository |
| `GGUF_FILE` | `voidasi-gpt-0.6b-Q4_K_M.gguf` | quant to load |
| `N_CTX` | `2048` | context window |
| `N_THREADS` | `2` | CPU threads |
| `MAX_NEW_TOKENS` | `160` | reply cap |
| `TEMPERATURE` | `0.6` | sampling temperature |
| `SYSTEM_PROMPT` | VOIDASI identity | system message |

Deploy with:

    python3 scripts/deploy_hf_space.py --dry-run --space-dir deploy/hf-space-gguf \
        --repo-id VOIDASI/voidasi-gguf
    HF_TOKEN=... python3 scripts/deploy_hf_space.py --space-dir deploy/hf-space-gguf \
        --repo-id VOIDASI/voidasi-gguf

Docker and Gradio Spaces need a Hugging Face PRO subscription on free
`cpu-basic` hardware. Static Spaces stay free, which is why the three live
VOIDASI Spaces are static. Without PRO, run the same bundle anywhere Docker
runs:

    docker build -t voidasi-gguf deploy/hf-space-gguf
    docker run -p 7860:7860 voidasi-gguf
