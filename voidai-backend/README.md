# VOIDAI Backend

Standard-library backend for the VOIDAI GOD-CODE engine. It runs on Termux,
Linux, macOS or a container; nothing is tied to a Termux path.

Includes:
- OpenAI/DeepSeek-compatible LLM calls
- GOD-CODE symbolic engine
- Per-user long-term memory
- Tool-calling support
- Rootless GCS integration

## Run

```
python3 voidai-backend/server.py
# or
voidai-backend/run_backend.sh
```

Endpoints: `GET /health`, `POST /chat`, `POST /api/chat`.

`GET /health` reports `model.configured` and `model.name` without returning the
key. A configured server answers `/chat` with the model reply instead of the
`model not configured` fallback.

## Model routes

Direct Hugging Face endpoint or another OpenAI-compatible host:

```bash
export VOIDAI_BASE_URL=https://YOUR-ENDPOINT.endpoints.huggingface.cloud/v1
export VOIDAI_API_KEY="$HF_TOKEN"
export VOIDAI_MODEL=voidai-astra
python3 voidai-backend/server.py
```

OpenRouter model id:

```bash
export OPENROUTER_API_KEY=...
export VOIDAI_MODEL=your-openrouter-model-id
python3 voidai-backend/server.py
```

OpenRouter only serves model ids in its catalog. It cannot call an arbitrary
Hugging Face repository or endpoint. For arbitrary VOIDASI weights, use the
direct endpoint route.

## Environment

| Variable | Purpose |
|---|---|
| `VOIDAI_API_KEY` | model key (falls back to `DEEPSEEK_API_KEY`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`) |
| `OPENROUTER_API_KEY` | OpenRouter key; set `VOIDAI_MODEL` to the exact OpenRouter model id |
| `DEEPSEEK_ENDPOINT` / `VOIDAI_BASE_URL` | API base or full chat completions URL; `/chat/completions` is appended when missing |
| `DEEPSEEK_MODEL` / `VOIDAI_MODEL` | model name |
| `OPENROUTER_REGION` | `global`, `eu`, or `us` (default `global`) |
| `OPENROUTER_ZDR` / `OPENROUTER_DATA_COLLECTION` | OpenRouter policy defaults (`on`, `deny`) |
| `VOIDAI_USER` | default user id |
| `VOIDAI_BACKEND_HOME` | data directory (memory, GCS defaults) |
| `VOIDAI_BACKEND_HOST` / `VOIDAI_BACKEND_PORT` | bind address (default `127.0.0.1:11435`) |
| `VOIDAI_BACKEND_TOKEN` | optional bearer token required by the server |

Each user gets their own memory file under `$VOIDAI_BACKEND_HOME/memory/`.
