# VOIDAI Astra

VOIDAI Astra is a custom VOIDAI model package built on **Qwen3-8B**, an
Apache-2.0 open-weight model from the Qwen project. It is not an OpenAI model
and it is not a copy of GPT-6 Astra. GPT-6 Astra is closed-weight, has no
downloadable weights, and cannot be cloned from the API.

The package gives you two paths:

1. **Instant local model** — an Ollama Modelfile that turns `qwen3:8b` into
   `voidai-astra` with the VOIDAI/Alice persona. No training required.
2. **Fine-tuned model** — a QLoRA recipe on `Qwen3-8B` using VOIDAI-owned
   conversations, then served with vLLM and wired into the Worker.

## Why Qwen3-8B

- It is an Apache-2.0 open-weight model from the Qwen project, not OpenAI.
- It is an 8B dense model, so it fits a 12-16 GB QLoRA run.
- The same family includes 0.6B, 1.7B, 4B, 8B, 14B, and larger models, so a
  small CPU preview and a larger GPU production model can share one prompt and
  one dataset.
- It is independent of OpenAI weights, terms, and API output.

Do not scrape GPT-6 Astra outputs to train this model. The result would not be
Astra and would not be a licensed training source.

## Quick start: local model without training

Install Ollama 0.11.5 or newer, then:

```bash
ollama pull qwen3:8b
ollama create voidai-astra -f astra/Modelfile
ollama run voidai-astra
```

The Modelfile carries the VOIDAI Astra system prompt: PHB boundary, Alice voice,
the 13 modes, safety rules, core reference rules, and the identity line.

Ollama exposes an OpenAI-compatible endpoint at:

```text
http://localhost:11434/v1
```

The Worker cannot reach your localhost. Use a tunnel or host it on a public
machine before setting `OWN_MODEL_URL`.

## Build the fine-tune dataset

Export conversations you own as JSON or JSONL, then:

```bash
./astra/build_astra_data.sh conversations.json
```

This writes `astra/data/train.jsonl`, `val.jsonl`, and `test.jsonl` with the
Astra system prompt. The builder strips common PII and secret shapes and removes
duplicates. Review the data before training.

## Train the adapter

On a CUDA machine with the training requirements installed:

```bash
pip install -r training/requirements.txt
./astra/train_astra.sh
```

The recipe is QLoRA on `Qwen/Qwen3-8B`: rank 32, alpha 64, learning rate
1e-4, one epoch, batch 1 with gradient accumulation 16, max sequence 2048, then
merge to 16-bit.

If you have less VRAM, lower `--max-seq-length` to 1024 and keep rank 16.

## Serve the model

```bash
./astra/serve_astra.sh
```

Or with Docker:

```bash
docker compose -f astra/docker-compose.yml up
```

The served model name is `voidai-astra` on port 8000.

## Host full weights on Hugging Face

Cloudflare Workers AI cannot host an arbitrary full checkpoint. Upload the
merged model to a private Hugging Face repository, create an Inference Endpoint
with TGI or vLLM, then point VOIDAI at it:

```bash
export VOIDAI_ASTRA_URL="https://YOUR-ENDPOINT.endpoints.huggingface.cloud"
export VOIDAI_ASTRA_MODEL="voidai-astra"
export VOIDAI_ASTRA_KEY="$HF_TOKEN"
voidai astra doctor
```

Upload `MODEL_CARD.md` as the repository `README.md` so Hugging Face reads the
licence and base-model metadata. Hugging Face hosting is optional and subject
to its terms and regional availability; the app itself has no country
allowlist. See `docs/HUGGING_FACE.md`.

The SDK detects Hugging Face and vLLM URLs and uses their OpenAI-compatible
`/v1/chat/completions` route. See `docs/ASTRA.md` for the full path, CLI, SDK,
and API examples.

## Wire it into VOIDAI

Set these Worker secrets:

```bash
npx wrangler secret put OWN_MODEL_URL      # https://your-host.example.com
npx wrangler secret put OWN_MODEL_NAME     # voidai-astra
npx wrangler secret put OWN_MODEL_KEY      # bearer token, if your host needs one
npx wrangler secret put OWN_MODEL_PRIMARY  # 1 to try Astra first
```

The Worker calls an OpenAI-compatible `/v1/chat/completions` endpoint and reports
`x-voidai-provider: voidai-own` in the response.

## Evaluate

```bash
BASE_URL=http://localhost:8000 ./astra/eval_astra.sh
```

The current suite has 15 smoke tests. Expand it to 200-300 prompts before
trusting the model in production.

## China/Japan source scan

Run the compliance-first source scanner:

```bash
python3 scripts/astra_source_scan.py --limit-per-org 10
```

It reads official Hugging Face model metadata only, writes
`astra/sources/latest.json`, and renders `docs/ASTRA_SOURCE_SCAN.md`. It does
not download weights, scrape closed-model outputs, or bypass access controls.
Use the report to shortlist permissively licensed Qwen, DeepSeek, GLM, LLM-jp,
Rakuten, Sakana, and other China/Japan bases before fine-tuning.

## Full build

Run the complete local pipeline:

```bash
python3 scripts/astra_full_build.py --mode auto
```

`auto` uses QLoRA when CUDA and the training extras are present; otherwise it
runs the tiny CPU build as an end-to-end smoke test. Outputs go to
`dist/astra-build/` with `manifest.json`, `BUILD.md`, the dataset, corpus, and
either a tiny checkpoint or a QLoRA adapter. The tiny build proves the pipeline,
not production quality. A real Astra adapter needs a CUDA host and a reviewed
5k-20k example dataset.

## Files

- `system_prompt.txt` — the VOIDAI Astra persona and boundary prompt.
- `Modelfile` — Ollama model definition.
- `ollama_create.sh` — pull the base and create `voidai-astra`.
- `build_astra_data.sh` — build the fine-tune dataset.
- `train_astra.sh` — QLoRA training recipe.
- `serve_astra.sh` — vLLM serving command.
- `eval_astra.sh` — behaviour evaluation.
- `docker-compose.yml` — GPU vLLM service.
- `astra.env.example` — Worker secret names and example values.

## Licensing

- Base weights: `Qwen/Qwen3-8B`, Apache 2.0.
- Fine-tuned weights: keep the Apache 2.0 licence and NOTICE files.
- The VOIDAI app remains GPL-2.0-or-later.
- Do not use OpenAI API outputs to train the model.
- Keep the existing VoidZero attribution and GPL notices.
