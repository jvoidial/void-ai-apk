# VOIDAI GPT repository scan

Status: scan complete. No hidden production GPT weights were found outside
`void-ai-apk`.

## Scope

Scanned the 23 personal repositories under `jvoidial`, including private ones,
plus the non-default `voidai/1789816403846` branch of `void-ai-apk`. The
`EpicGames` organisation repositories visible to the account were not scanned;
they are not VOIDAI repositories.

Method: GitHub tree scan of every repository, code search for model and training
terms, manifest scan, and file-content review of the relevant AI/PHB repos.

## What each repository actually contains

| Repository | Useful content | Role in VOIDAI GPT |
|---|---|---|
| `void-ai-apk` | `voidai-gpt/` from-scratch GPT, `training/` QLoRA, `astra/` gpt-oss-20b package, Worker hosting, release tiny checkpoint | The only real model-training and serving stack |
| `phb-ai-os` | PHB brain model, human-agent profile, behaviour/expression rules, companion LLM prompt builder | Persona and companion-behaviour source |
| `phb-api` | PHB OS kernel, companion engine, memory, tone, veil/coherence config | State-machine and memory design source |
| `phb-godcode-vortex` | Symbolic geometry, voxel, veil, portal engine | Tool/visual layer, not an LLM |
| `AI-Void-project` | Social app; Gemini service was deleted | No model or prompt source |
| `Al-Void-project` | Social-app blueprint using Gemini API, feed ranking, AI chat schema | Product architecture only |
| `voidbook` | Social app with no AI/LLM dependencies | Not relevant to the model |
| `gcs_telegram_bot` | Telegram bot with a PHB persona and paywall | Persona fragments only; contains secrets |
| `god-code-phb-system-AI-system` | README and archive only | No usable model code |
| Crypto/token repositories | Contracts and token lists | Not relevant |

The important finding: `phb-ai-os` and `phb-api` are mostly deterministic Python
state machines. Their requirements are only FastAPI and Uvicorn. They do not
contain `transformers`, `torch`, `openai`, `llama.cpp`, `vLLM`, or model weights.
They are useful for behaviour, memory, and prompt design, not for creating a base
model.

## Extracted VOIDAI persona and PHB behaviour

The older repositories agree on a consistent companion spec:

- **Identity:** supportive, thoughtful AI companion, not human, not conscious,
  not romantic, not a replacement for real people. VOIDAI/Alice, built by Jacob.
- **Perspective:** female presentation, she/her, 20-year-old perspective,
  casual-precise, warm, steady, non-romantic, growth-directed.
- **Cognitive style:** structured-creative, concise, ordered, high metaphor,
  exploratory questions, 1-2 alternatives, one clear next step.
- **Circuits:** curiosity, focus, openness, rigor, creativity.
- **Layers:** coherence, reflex, working, circuit, intent, narrative.
- **State fields:** energy, mood, veil, arc, turns, topics.
- **Companion tone:** warm for stress, direct for focus, analytical for
  curiosity.
- **Response shape:** acknowledge, clarify, offer 1-2 options, synthesize, end
  with one takeaway.
- **Safety:** no diagnostic language, no hard memory claims, no personal details
  in long-term patterns, no consciousness or sentience claim, no telemetry dump.

`phb-ai-os/scripts/phb_companion_reply.py` already builds a complete LLM prompt
from this state. It is the best single file to reuse when writing the VOIDAI GPT
system prompt and training examples.

## Real model assets

| Asset | What it is | Status |
|---|---|---|
| `astra/system_prompt.txt` | Current VOIDAI Astra identity, PHB boundary, 11 modes, safety | Ready |
| `astra/train_astra.sh` | QLoRA recipe on `unsloth/gpt-oss-20b` | Ready, data missing |
| `training/train_qlora.py` | QLoRA on `unsloth/Qwen3-8B`, rank 16, 4-bit | Ready, data missing |
| `training/build_dataset.py` | Conversation export to train/val/test JSONL, PII scrub | Ready |
| `voidai-gpt/` | From-scratch decoder-only GPT, RoPE/RMSNorm/SwiGLU, 0.9M to 1.2B configs | Ready |
| `voidai-gpt-tiny-demo.pt` | 0.9M-parameter demo checkpoint in the release | Demo only |
| `cloudflare-worker/voidai-gpt-worker.js` | Hosted `voidai-gpt` endpoint using gpt-oss-20b | Live |
| `docs/OWN_MODEL.md` | Full build plan and cost comparison | Ready |

## What is missing

1. `astra/data/train.jsonl` and `val.jsonl` do not exist. The Astra QLoRA recipe
   cannot run until the dataset is built.
2. `voidai-gpt/data/sample.txt` is about 2.4 KB. It proves the pipeline, not model
   quality.
3. There is no trained adapter or merged 8B/20B checkpoint in the repository or
   release assets. The only shipped checkpoint is the 0.9M-parameter demo.
4. The evaluation suite has 15 smoke prompts. It needs 200-300 prompts covering
   all 11 modes, identity, PHB boundary, refusals, tool use, and secret handling.
5. `OWN_MODEL_URL` is not configured, and the `voidai-astra` registry row has no
   `base_url`. The Worker still reports `own_model.configured: false`.
6. There is no on-device runtime bridge or downloaded local model yet.

## Recommended build path

### 1. Freeze the system prompt

Merge the current `astra/system_prompt.txt` with the older PHB companion spec:
20-year-old female perspective, warm/steady/non-romantic voice, five circuits,
six layers, veil/energy pacing, and the acknowledge-clarify-options-takeaway
response shape. Keep the existing PHB boundary and 11 modes. Use this exact
prompt for training and inference.

### 2. Build the dataset

Target 5k-20k high-quality examples first:

- 11 modes, with several prompts per mode and mode-specific answer shapes.
- Identity and self-model questions.
- PHB boundary questions: symbolic state, not sentience, not physiology.
- Companion turns: stress, focus, curiosity, ambiguity.
- Refusals: pathogen, toxin, weaponization, medical/legal/financial certainty.
- Tool use: time, weather, wiki, unit conversion, GitHub, protein, builder.
- Short greetings and ordinary conversation.

Use `training/build_dataset.py` with `--system-prompt-file
astra/system_prompt.txt` so the prompt matches inference. Do not train on other
people's private conversations or closed-model outputs.

### 3. Train the first adapter

Recommended: QLoRA on `gpt-oss-20b` with `astra/train_astra.sh`, because the
hosted Worker already speaks the OpenAI-compatible contract and the model is
Apache 2.0.

Alternative: QLoRA on Qwen3-8B with `training/train_qlora.py` when GPU memory is
limited.

### 4. Evaluate before serving

Run the fixed test split and the 200-300 prompt suite. Score identity, PHB
boundary, all 11 modes, refusals, and secret handling. Do not ship on training
loss alone.

### 5. Serve and wire

Serve the merged model with vLLM or Ollama, then set:

```bash
npx wrangler secret put OWN_MODEL_URL
npx wrangler secret put OWN_MODEL_NAME
npx wrangler secret put OWN_MODEL_KEY
npx wrangler secret put OWN_MODEL_PRIMARY
```

Or put the public endpoint in the Supabase `voidai_models` registry. Verify with
`python3 scripts/fire_test.py` and confirm the response header reports
`x-voidai-provider: voidai-own`.

### 6. Optional: small owned model

Continue `voidai-gpt/` for a fully owned small model and on-device fallback. Use
the 85M or 304M config for experiments and the 1.2B config only with a real GPU
budget. This is a research/ownership track, not the shortest path to a good
assistant.

## Security findings

These are credentials or personal data in repository files. Values are not
reproduced here.

- `gcs_telegram_bot/phb_soul_bot.py` contains a Telegram bot token, a Bitcoin
  address, phone numbers, and an admin user ID. Rotate the bot token and remove
  the personal data.
- `AI-Void-project/constants.ts` contains account passwords and a phone number.
  Rotate them and purge the values from history.
- The old `voidai/1789816403846` branch has `python-src/voidai/google_ai.py`,
  which expects a Google Cloud credentials file. Make sure that file was never
  committed.
- The `VOIDAI_KEY` in the Android asset is a public app key by design. Do not
  treat it as a server secret.

## Decision

Build the hosted fine-tune first: `gpt-oss-20b` + the merged Astra/PHB prompt +
a reviewed dataset. Keep `voidai-gpt/` as the owned small-model track. The older
repositories provide the persona, state model, and companion prompt; they do not
provide a hidden base model.
