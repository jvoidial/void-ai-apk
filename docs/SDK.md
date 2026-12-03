# VOIDAI SDK and CLI

The Python package is both the CLI and a small standard-library SDK. It supports
two protocols:

- **Worker**: `POST /` with `X-VOID-KEY`; optional Supabase bearer token for
  memory. This is the same path the Android and iOS apps use.
- **OpenAI-compatible**: `POST /chat/completions` with a bearer key. This works
  with OpenAI, Groq, OpenRouter, Ollama, LM Studio, and similar servers.

## Install

```sh
pip install -e .
voidai --version
```

## Worker example

```python
from voidai import VoidAIClient

client = VoidAIClient(
    base_url="https://void-ai-proxy.jacoboliverrevellangel.workers.dev",
    gate_key="...",
    api_key="...",  # optional Supabase access token for memory
)

result = client.chat("Explain the current mode.", mode="fast")
print(result.text)
print(result.mode, result.model, result.sources)
```

## OpenAI-compatible example

```python
from voidai import VoidAIClient

client = VoidAIClient(
    base_url="https://api.openai.com/v1",
    api_key="...",
    model="gpt-4o-mini",
)
print(client.chat("Hello").text)
```

## CLI

Local PHB mode is unchanged:

```sh
voidai "hello"
voidai --print-system
voidai --json "hello"
```

Worker mode:

```sh
export VOIDAI_WORKER_URL="https://void-ai-proxy.jacoboliverrevellangel.workers.dev"
export VOIDAI_WORKER_KEY="..."
export VOIDAI_SUPABASE_TOKEN="..."   # optional, for memory
voidai --health
voidai --mode research "Summarize this"
voidai --json "Hello"
voidai                                # Worker-backed REPL
```

Use `--no-memory` for the local CLI. The Worker decides memory from the
Supabase token, not from `--no-memory`.

## Security

- Keep `VOIDAI_WORKER_KEY` and Supabase tokens out of source control.
- The SDK redacts configured secrets from error text.
- `health()` is Worker-only; OpenAI-compatible servers have no standard health
  endpoint.
