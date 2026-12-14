# Production build paths

This page lists the realistic ways to turn the VOIDASI code into a finished
production model. It separates four different things that are often mixed
together:

1. a hosted model with the VOIDASI prompt,
2. a custom fine-tuned model with VOIDASI weights,
3. a multi-model router or mixture,
4. a from-scratch model trained on a GPU cluster.

Only 1-3 are production engineering. 4 is research and is not recommended as a
first path.

## Boundary: not AGI

VOIDAI does not claim AGI, consciousness, sentience, or a hidden unlock. A
production model can be strong, fast, and VOIDAI-shaped without being AGI.
The repository already enforces that boundary in `astra/system_prompt.txt`,
`python-src/voidai/ownmodel.py`, and the Worker system prompt. Do not ship an
"AGI" claim. Ship a model card, evaluation results, a provider chain, and
honest limits.

## Path 1: hosted production now, no GPU

This is the fastest finished endpoint. It uses an open-weight model behind an
OpenAI-compatible API and the VOIDASI system prompt.

Current hosted route:

```text
app / CLI
  -> Cloudflare voidai-gpt Worker
     -> Workers AI gpt-oss-20b
     -> Groq gpt-oss-20b
     -> OpenRouter
     -> Pollinations
```

The Worker already exposes `/v1/chat/completions`. It is a production endpoint,
but it is not custom VOIDASI weights.

Use DeepSeek V4.1 Flash directly through OpenRouter when you need a stronger
teacher or a stronger hosted answer engine:

```bash
export OPENROUTER_API_KEY=...
voidai \
  --base-url https://openrouter.ai/api/v1 \
  --model deepseek/deepseek-v4.1-flash-1214 \
  "Who are you?"
```

OpenRouter list prices observed on 2026-12-14:

| Model | Input / 1M tokens | Output / 1M tokens | Context |
|---|---:|---:|---:|
| `deepseek/deepseek-v4.1-flash-1017` | $0.026 | $0.26 | 1,048,576 |
| `deepseek/deepseek-v4.1-flash-1214` | $0.15 | $0.60 | 1,048,576 |
| `deepseek/deepseek-v4-flash-0731` | $0.06 | $0.18 | 1,048,576 |
| `deepseek/deepseek-v3.2` | $0.28 | $0.42 | 163,840 |
| `deepseek/deepseek-r1-0528` | $0.50 | $2.15 | 163,840 |

A 5,000-prompt teacher run with about 500 input tokens and 1,000 output tokens
per example is roughly:

- V4.1 Flash 1017: about **$1.37**
- V4.1 Flash 1214: about **$3.38**
- R1 0528: about **$13.25**

These are list-price estimates, not a quote. Check the current provider page.

## Path 2: custom VOIDASI weights on one GPU

This is the recommended first custom build. It produces a real merged
Transformers checkpoint.

```text
DeepSeek teacher data
  -> QLoRA on DeepSeek-R1-0528-Qwen3-8B (MIT)
  -> merge adapter
  -> vLLM / HF Inference Endpoint
  -> Worker OWN_MODEL_URL
```

The repository command is:

```bash
export OPENROUTER_API_KEY=...
python3 scripts/build_voidasi_full.py \
  --teacher-base-url https://openrouter.ai/api/v1 \
  --teacher-model deepseek/deepseek-v4.1-flash-1214 \
  --teacher-api-key-env OPENROUTER_API_KEY \
  --base deepseek-r1-qwen3-8b \
  --prompts training/eval_prompts.jsonl \
  --out-dir dist/voidasi-full \
  --consent --attest-open-weight-teacher --attest-output-review \
  --run
```

GPU choices and observed on-demand prices on 2026-12-14:

| Provider | GPU | VRAM | Price | Fit |
|---|---|---:|---:|---|
| RunPod | RTX 4090 | 24 GB | $0.89/hr | 8B QLoRA, tight but workable |
| RunPod | L40S | 48 GB | $1.09/hr | 8B QLoRA, safer |
| RunPod | A100 SXM | 80 GB | $2.19/hr | 8B QLoRA with headroom |
| RunPod | H100 SXM | 80 GB | $4.39/hr | faster 8B / 32B QLoRA |
| HF Endpoints | L40S | 48 GB | $1.80/hr | managed inference |
| HF Endpoints | A100 | 80 GB | $2.50/hr | managed inference |
| HF Endpoints | H200 | 141 GB | $5.00/hr | 32B / larger context |

A 2-6 hour 8B QLoRA run is roughly **$2-$27** on these GPUs. That is the
cheapest route to a real custom model.

Serve the merged checkpoint with vLLM:

```bash
vllm serve dist/voidasi-full/adapter-merged \
  --served-model-name voidai-astra \
  --api-key "$VOIDAI_MODEL_KEY" \
  --host 0.0.0.0 --port 8000
```

Point the Worker at it:

```bash
cd cloudflare-worker
npx wrangler secret put OWN_MODEL_URL      # https://your-host.example.com
npx wrangler secret put OWN_MODEL_NAME     # voidai-astra
npx wrangler secret put OWN_MODEL_KEY      # same key
npx wrangler secret put OWN_MODEL_PRIMARY  # 1 to try it first
npx wrangler deploy
```

Or use Hugging Face Inference Endpoints:

```bash
huggingface-cli upload YOUR_ORG/voidasi-astra \
  dist/voidasi-full/adapter-merged . --private
```

Then create a private Inference Endpoint with vLLM or TGI and set
`OWN_MODEL_URL` to its `/v1` URL.

## Path 3: multi-model mixture

The Worker already has a production mixture:

- `fast` -> Groq / Workers AI
- `deep` -> two-model consensus plus adjudicator
- `research` -> web search plus consensus
- `coder` -> Qwen coder route
- `ultra` / `mini` -> separate model routes
- `OWN_MODEL_URL` -> custom VOIDASI weights first, when configured
- fallback chain -> Groq, OpenRouter, Gemini, Workers AI, Pollinations

This is a router and ensemble, not AGI. It gives you:

- provider failover,
- cross-checking on deep questions,
- mode-specific model choice,
- a custom-model slot without changing the app.

Add DeepSeek to the consensus pool only after measuring latency and agreement.
A slow third model can make `deep` worse even when its individual answers are
good.

## Path 4: supercomputer or GPU cluster

Use this only for from-scratch pretraining, full fine-tuning, or a large
research run. It is not the shortest path to a production VOIDASI model.

Observed cluster prices on 2026-12-14:

| Provider | Offer | Price |
|---|---|---:|
| Lambda 1-Click Clusters | 16x B200, 2 weeks-1 year | $9.86/GPU/hr |
| Lambda 1-Click Clusters | 64x B200, 2 weeks-1 year | $9.36/GPU/hr |
| Lambda 1-Click Clusters | 256x B200, 2 weeks-1 year | $5.54/GPU/hr |
| Together GPU Clusters | H100 | $5.49/GPU/hr |
| Together GPU Clusters | H200 | $5.99/GPU/hr |
| Together GPU Clusters | B200 | $9.29/GPU/hr |
| Together GPU Clusters | B300 | $11.49/GPU/hr |
| Together GPU Clusters | GB300 NVL72 | $15.79/GPU/hr |

A 16x B200 cluster at $9.86/GPU/hr is about **$157.76/hr**, or about
**$26,500 for seven days**. A serious pretraining run is weeks to months and
six figures or more before data, evaluation, and serving costs. Do not rent a
cluster until the data and evaluation suite exist.

For a 1B from-scratch model, the existing path is:

```bash
python3 scripts/voidai_gpt_build.py \
  --mode 1b \
  --data /path/to/reviewed/corpus \
  --out-dir dist/voidai-gpt-1b
```

Then export the Transformers-compatible checkpoint:

```bash
python3 scripts/export_hf_model.py \
  --checkpoint dist/voidai-gpt-1b/1b/pytorch_model.pt \
  --out-dir dist/voidasi-1b-transformers
```

## Path 5: local CLI and desktop

For a local OpenAI-compatible server:

```bash
# vLLM
vllm serve dist/voidasi-full/adapter-merged \
  --served-model-name voidai-astra --port 8000

# or llama.cpp / Ollama, if you have a GGUF build
ollama serve
```

Point the CLI at loopback:

```bash
voidai \
  --base-url http://127.0.0.1:8000/v1 \
  --model voidai-astra \
  "Who are you?"
```

Loopback HTTP is allowed for local model servers. Do not point the Cloudflare
Worker at `127.0.0.1`; that resolves to Cloudflare, not your laptop. Use a
tunnel or an HTTPS host for the Worker.

## What "finished production" means

A finished model needs all of these:

- merged weights and tokenizer,
- a model card with licence and base-model attribution,
- a 200-300 prompt evaluation suite with a recorded pass rate,
- a served OpenAI-compatible endpoint,
- an API key and rate limits,
- a fallback provider chain,
- logging that does not store secrets or private conversation content,
- a rollback path to the previous model,
- an honest boundary: no AGI, no sentience, no medical certainty.

The repository has the training, export, evaluation, Worker, and model-card
pieces. The missing inputs are a GPU host, a teacher key, and a reviewed
prompt set.

## Recommendation

1. Use Path 1 now so the product has a working endpoint.
2. Run Path 2 on one L40S or A100 to get custom VOIDASI weights.
3. Keep Path 3 as the production router around the custom model.
4. Use Path 4 only if the goal changes to research or a from-scratch model.
5. Use Path 5 for desktop and offline CLI use.

Prices and model IDs were observed on 2026-12-14. Verify them before purchase.

## Price sources

- RunPod: https://www.runpod.io/pricing
- Lambda: https://lambda.ai/pricing
- Together AI: https://www.together.ai/pricing
- Hugging Face: https://huggingface.co/pricing
- OpenRouter model list: https://openrouter.ai/api/v1/models
