# VOIDAI SDK and CLI

The Python package is both the CLI and a small standard-library SDK. It supports
two protocols:

- **Worker**: `POST /` with `X-VOID-KEY`; optional Supabase bearer token for
  memory. This is the same path the Android and iOS apps use.
- **OpenAI-compatible**: `POST /chat/completions` with a bearer key. This works
  with OpenAI, Groq, OpenRouter, Ollama, LM Studio, and similar servers.
  Worker-only `mode` and `user_id` fields are omitted on this path.

The SDK uses resource namespaces similar to modern deployment SDKs. The
transport is shared; `chat`, `astra`, `worker`, `conversations`, `protein`,
`images`, and `vision` are thin resources over it.

## Install

```sh
pip install -e .
voidai --version
```

## Worker example

```python
from voidai import VoidAIClient

client = VoidAIClient.from_config()

result = client.chat("Explain the current mode.", mode="fast")
print(result.text)
print(result.mode, result.model, result.sources)
```

`from_config()` reads environment variables first, then
`~/.config/voidai/config.json`. Use `voidai auth login` to create that file.
Without a Worker URL it uses the OpenAI-compatible path, sending
`OPENAI_API_KEY` (or `VOIDAI_GPT_KEY`, `VOIDAI_API_KEY`, or
`OPENROUTER_API_KEY`) to `OPENAI_BASE_URL`. Worker mode uses
`VOIDAI_SUPABASE_TOKEN` for the optional Supabase bearer token instead.
Pass `protocol="openai"` to ignore a saved Worker configuration.

When the base URL is an OpenRouter host, the SDK adds
`provider: {data_collection: "deny", zdr: true}` to each request. Set
`OPENROUTER_REGION=eu` (or `us`) to use the regional endpoint, and review
[docs/OPENROUTER.md](OPENROUTER.md) before relaxing the data policy.

Explicit construction works too:

```python
client = VoidAIClient(
    base_url="https://void-ai-proxy.jacoboliverrevellangel.workers.dev",
    gate_key="...",
    api_key="...",  # optional Supabase access token
)
```

## Bot session

```python
from voidai import VoidAIClient, VoidBot

bot = VoidBot(VoidAIClient.from_config(), mode="research", max_turns=8)
reply = bot.ask("What changed in AI this week?")
print(reply.text)
print(reply.sources)
bot.reset()
```

`VoidBot` is the shared session behind `voidai bot` and the desktop `VOIDAI BOT`
toggle. It keeps a bounded history and uses the Worker's `research` mode by
default. The Worker owns the system prompt; the bot does not inject a second
one.

## Resources

```python
client.chat("hello")                 # callable shorthand
client.chat.create("hello", mode="deep")

client.astra.status()
client.astra.capabilities()
client.astra.models()
client.astra.chat("hello", mode="companion")

client.worker.health()
client.worker.capabilities()
client.worker.diagnose()
client.worker.source()

client.conversations.list()
client.conversations.save({"id": "c1", "title": "Example"})
client.conversations.save_all([{"id": "c1", "title": "Example"}])
client.conversations.delete("c1")

client.protein.status()
client.protein.fold("ACDEFGH")
client.protein.design("benign target")
client.protein.design_llm("benign target")

image = client.images.generate("a quiet orbital station")
image.data          # bytes
image.content_type  # image/jpeg

client.vision.analyze("data:image/png;base64,...", prompt="Describe this image")
```

Call any Worker path with the same auth:

```python
client.request("/capabilities")
client.request("/conversations/list", method="POST", payload={})
```

Empty `204` and `205` responses return `{}` instead of raising a JSON
decode error. Supabase/PostgREST writes commonly use those status codes.

Chat requests are bounded before they leave the client. `voidai.llm.fit_messages()`
caps each message at 60k characters and the whole conversation at 180k
characters, keeps the system prompt and newest turn, and clips one oversized
turn from the middle. Empty chat responses are retried once and then raised
with the real HTTP status in the error.

## Astra example

```python
from voidai import VoidAIClient

# Cloudflare Worker: https://...workers.dev
worker = VoidAIClient.from_astra()
print(worker.astra.status())

# Hugging Face Inference Endpoint or vLLM: custom full weights
hosted = VoidAIClient.from_astra(
    base_url="https://YOUR-ENDPOINT.endpoints.huggingface.cloud",
    model="voidai-astra",
)
print(hosted.astra.chat("Who are you?", mode="companion").text)
```

`from_astra()` uses Worker protocol for `*.workers.dev` and OpenAI-compatible
protocol for Hugging Face or vLLM. On the OpenAI path it injects the Astra
system prompt and the selected mode. See [ASTRA.md](ASTRA.md).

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

Reasoning models (`o1`, `o3`, `o4`, and `gpt-5` families) automatically use
`max_completion_tokens` and omit `temperature`, which some OpenAI reasoning
endpoints reject. Replies are normalized from a string, a content-part list, a
legacy `choices[0].text` field, or a Responses-style `output_text` field.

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

The grouped commands are documented in [CLI.md](CLI.md):

```sh
voidai auth login --worker-url ... --gate-key ...
voidai doctor --online
voidai capabilities
voidai conversations list
voidai deploy worker --dry-run
```

Use `--no-memory` for the local CLI. The Worker decides memory from the
Supabase token, not from `--no-memory`.

## Local quantum and PQC modules

```python
from voidai import quantum, phb_mind, pqc

print(quantum.bell().run(shots=1024)["counts"])
print(quantum.bb84(bits=128, eavesdropper=True)["status"])
print(quantum.maxcut([(0, 1), (1, 2), (2, 3), (3, 0)])["best_cut"])

phb_mind.observe("verify the design with a test", "alice")
print(phb_mind.command("sync", "alice"))

if pqc.status()["available"]:
    keys = pqc.generate_keypair("/secure/keys")
    print(keys["public_key"])
```

`quantum` and `phb_mind` are standard-library only. `pqc` imports
`cryptography` lazily and is installed with `voidai[pqc]`. The modules do not
call the Worker or Supabase. See [QUANTUM.md](QUANTUM.md) and [PQC.md](PQC.md).

## Security

- Keep `VOIDAI_WORKER_KEY` and Supabase tokens out of source control.
- The SDK redacts configured secrets from error text.
- `health()` is Worker-only; OpenAI-compatible servers have no standard health
  endpoint.
- The CLI config file is written with mode `0600`.


## PHB brain and Vortex

The Worker exposes the live PHB state and the symbolic Vortex packet:

```python
brain = client.worker.brain()
print(brain["resonance"]["signal"])
print(brain["layers"])

vortex = client.worker.vortex(seed="smoke-phb", steps=24, attempts=4)
print(vortex["vortex"]["portal"])
```

These are symbolic control and visualization states. They are not sentience,
physical energy, quantum states, or medical measurements.
