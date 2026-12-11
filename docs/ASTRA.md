# VOIDAI Astra hosting and API

VOIDAI Astra is the VOIDAI/Alice persona on an open-weight base. It is not a
copy of any closed GPT model. The same profile now works in three places:

- the dedicated Cloudflare Worker (`voidai-gpt`)
- a Hugging Face Inference Endpoint or GPU vLLM server with custom full weights
- the local CLI, bot, SDK, and HTTP API

## Cloudflare limit

Cloudflare Workers AI does not accept arbitrary full checkpoints. It serves
selected base models and LoRA adapters. The `voidai-gpt` Worker is a routing and
prompt layer in front of Workers AI or the `void-ai-proxy` service binding; it
does not store a 20B checkpoint.

To host custom full weights, use Hugging Face or your own GPU host.

## Automated QLoRA build

The full-weight path is automated in `.github/workflows/build-astra.yml`. It
runs on a self-hosted CUDA runner, builds the reviewed dataset, trains a QLoRA
adapter, merges it into a 16-bit Transformers checkpoint, and can upload the
merged directory to Hugging Face.

```bash
gh workflow run build-astra.yml \
  -f runner=gpu \
  -f base=unsloth/gpt-oss-20b \
  -f data=/data/reviewed-conversations.jsonl \
  -f epochs=1 \
  -f upload_hf=true \
  -f hf_repo=your-org/voidai-astra-20b
```

The same run locally on a CUDA host:

```bash
python3 -m pip install -r training/requirements.txt
python3 scripts/astra_full_build.py \
  --mode qlora \
  --skip-scan \
  --qlora-base unsloth/gpt-oss-20b \
  --qlora-epochs 1 \
  --data /data/reviewed-conversations.jsonl \
  --out-dir dist/astra-build
```

The merged directory is `dist/astra-build/qlora/adapter-merged`. It contains a
standard `config.json`, tokenizer files, and `safetensors` weights, so a TGI or
vLLM Inference Endpoint can serve it. The from-scratch `voidai-gpt` model is a
different architecture; do not upload that checkpoint to TGI.

A reviewed dataset is still required for a useful model. The repository seed
data proves the pipeline; it is not a production training set.

## Hugging Face hosting (optional)

1. Merge the QLoRA adapter into a full model directory, then upload it to a
   private Hugging Face model repository.

```bash
huggingface-cli login
huggingface-cli upload YOUR_ORG/voidai-astra ./astra/out/voidai-astra-merged .
huggingface-cli upload YOUR_ORG/voidai-astra astra/MODEL_CARD.md README.md
```

2. Create a Hugging Face Inference Endpoint for that repository. Choose a GPU
   that fits the model, and use a TGI or vLLM container with an
   OpenAI-compatible `/v1/chat/completions` route.

### Hugging Face availability and compliance

Hugging Face is optional. The app has no country allowlist and the default
OpenRouter endpoint is global, but Hugging Face hosting is governed by
Hugging Face's [Terms of Service](https://huggingface.co/terms-of-service),
[Acceptable Use Policy](https://huggingface.co/acceptable-use-policy), and
applicable export law. Hugging Face may restrict access in some countries, and
Inference Endpoints currently run only in selected North America and Europe
regions. Do not claim that a Hugging Face-hosted model is available in every
country.

Keep the base Apache 2.0 licence and NOTICE files with the merged weights. Use
a private repository unless the data is cleared for public release. Never put
`HF_TOKEN` or conversation exports in the app, logs, or model repository. See
[HUGGING_FACE.md](HUGGING_FACE.md) for the full checklist and model-card
verifier.

3. Point VOIDAI at the endpoint.

```bash
export VOIDAI_ASTRA_URL="https://YOUR-ENDPOINT.endpoints.huggingface.cloud"
export VOIDAI_ASTRA_MODEL="voidai-astra"
export VOIDAI_ASTRA_KEY="$HF_TOKEN"
```

`VOIDAI_ASTRA_URL` may be the endpoint root or its `/v1` URL. The SDK appends
`/v1` when it is missing. `VOIDAI_ASTRA_KEY` falls back to `HF_TOKEN` for
Hugging Face hosts.

4. Verify.

```bash
voidai astra status
voidai astra doctor
voidai astra chat "Who are you?" --mode companion
```

The CLI automatically uses Worker protocol for `*.workers.dev` URLs and
OpenAI-compatible protocol for Hugging Face or vLLM URLs. No separate flag is
required.

## Route the Cloudflare Worker to custom weights

The existing Worker already supports an own-model endpoint:

```bash
cd cloudflare-worker
npx wrangler secret put OWN_MODEL_URL      # https://YOUR-ENDPOINT.endpoints.huggingface.cloud/v1
npx wrangler secret put OWN_MODEL_NAME     # voidai-astra
npx wrangler secret put OWN_MODEL_KEY      # HF token or your bearer key
npx wrangler secret put OWN_MODEL_PRIMARY  # 1 to try Astra first
npx wrangler deploy
```

Then the app keeps using the Worker URL. The Worker reports
`x-voidai-provider: voidai-own` when the custom model answers.

## CLI

```bash
voidai astra                         # status
voidai astra status --json
voidai astra capabilities
voidai astra models
voidai astra doctor
voidai astra chat "Summarize this" --mode deep
voidai astra chat                    # interactive Astra REPL
voidai astra serve --port 3000       # local API
voidai-bot --astra                   # bot over the Astra endpoint
voidai-bot --astra --mode companion "hello"
```

`voidai astra serve` starts the local HTTP API with:

- `GET /v1/models`
- `POST /v1/chat/completions`
- `GET /api/astra/status`
- `POST /api/astra/chat`

## SDK

```python
from voidai import VoidAIClient

client = VoidAIClient.from_astra()

print(client.astra.status())
print(client.astra.capabilities())
print(client.astra.models())

result = client.astra.chat("Explain the current mode.", mode="deep")
print(result.text, result.mode, result.model)
```

For a Hugging Face endpoint, `from_astra()` selects the OpenAI-compatible path
and injects the Astra system prompt plus the requested mode:

```python
client = VoidAIClient.from_astra(
    base_url="https://YOUR-ENDPOINT.endpoints.huggingface.cloud",
    model="voidai-astra",
)
```

## OpenAI-compatible API

```bash
curl -s http://127.0.0.1:3000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "voidai-astra",
    "mode": "companion",
    "messages": [{"role": "user", "content": "hello"}]
  }'
```

The response is standard `chat.completion` JSON with an extra `voidai` object
containing the persona, mode, and provider.

If `VOIDAI_SERVER_TOKEN` is set, send it as `Authorization: Bearer ...` or
`X-VOIDAI-TOKEN`.

## Safety and licensing

- Keep the base model licence and NOTICE files with the merged weights.
- Do not upload private conversation data to a public model repository.
- Do not train on other people's conversations or closed-model outputs whose
  terms forbid it.
- A Hugging Face GPU endpoint costs money while it is running. Stop it when it
  is not needed.
- Astra remains a functional continuity layer. It is not sentient and it is not
  GPT-6 Astra.
