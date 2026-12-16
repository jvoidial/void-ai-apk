# VOIDAI-owned model: investigation and build plan

Status: implementation available for the full model basis. The production path
is a QLoRA fine-tune of a permissively licensed base model served with vLLM, plus
an optional on-device LiteRT-LM or llama.cpp fallback. The from-scratch decoder in
`voidai-gpt/` is a CPU smoke test and research path, not the production basis.

Use `voidai own-model` to see what is present, build a reviewed dataset, print
or run the QLoRA recipe, serve the merged model with vLLM, evaluate it, and
verify an on-device model file. Full weights still require a CUDA host and a
reviewed dataset. The command does not download weights or claim quality from a
dry run.

For current GPU, cluster, hosted-API, and local-CLI options with prices and
commands, see [PRODUCTION_BUILD_PATHS.md](PRODUCTION_BUILD_PATHS.md).

```bash
voidai own-model status
voidai own-model dataset conversations.json --consent --attest-no-closed-model-outputs
voidai own-model train --base astra --run
voidai own-model serve --model-path training/out/voidai-own-model-merged --run
voidai own-model eval --base-url http://localhost:8000 --model voidai-own --run
voidai own-model ondevice --model gemma-4-e2b --file /path/to/gemma-4-e2b.litertlm --sha256 ...
voidai own-model manifest --out training/out/own-model-manifest.json
```

The shared WebView UI checks for `window.voidaiLocalModel` and uses it only when
the Worker is unreachable. The native runtime and model file are not bundled in
the APK or IPA. Without a native bridge the app keeps the deterministic offline
answers.

## Short answer

Do not train a GPT from scratch. A from-scratch model is the most expensive way to
get a worse model. "Our own GPT" should mean:

1. a **VOIDAI-owned fine-tune** of a permissively licensed open-weight model,
   served behind the existing Worker, plus
2. a **small on-device model** for offline fallback in VOIDAI and VOIDAI BOT.

That gives control over voice, PHB behaviour, and quota independence without
paying frontier-model training costs.

## Three realistic tracks

| Track | What it is | Quality | Cost | When to use |
|---|---|---|---|---|
| A. Hosted fine-tune | QLoRA on Qwen3-8B/14B or gpt-oss-20b, served with vLLM | Close to the base model, strongly VOIDAI-shaped | $3-$30 GPU time per run; $1.40-$5/hr to serve | Primary recommendation |
| B. Workers AI LoRA | Upload a LoRA adapter to Cloudflare Workers AI | Limited by the small supported bases (Llama 2 7B, Mistral 7B, Gemma 2B/7B) | Free during the open beta | Cheap experiment, not the main brain |
| C. On-device model | Gemma 4 E2B or Gemma 3 1B through LiteRT-LM / llama.cpp | Lower than 8B-20B, but private and offline | No per-token cost; +0.8-2.6 GB storage | Offline fallback and privacy mode |

Recommended order: **A, then C, then B only as a test.**

## Track A: VOIDAI-owned hosted model

### Base model

Prefer a permissive base:

- **DeepSeek-R1-0528-Qwen3-8B** — MIT; 8B dense; DeepSeek reasoning distillation;
  fits QLoRA on a 12-16 GB GPU. This is the default for the DeepSeek full build.
- **DeepSeek-R1-Distill-Qwen-32B** — MIT; 32B dense; higher quality; 24-48 GB.
- **Qwen3-8B** — Apache-2.0; strong general ability; fits QLoRA on 12-16 GB.
- **Qwen3-14B** — Apache-2.0; better quality; 16-24 GB QLoRA.
- **gpt-oss-20b** — Apache-2.0; MoE, so it is cheaper to serve than a dense 20B.
- Avoid Llama 4 for a no-conditions product: its community licence has a
  700M-MAU clause, an acceptable-use policy, and EU multimodal restrictions.
- Verify the exact model card before shipping. Licences change between releases.

### Data

The model learns voice and behaviour from examples, not from the system prompt.

1. Export conversations the user owns. Do not train on other users' data without
   explicit consent.
2. Strip emails, phone numbers, API keys, addresses, and any secret-shaped string.
3. Deduplicate and remove low-quality turns.
4. Add synthetic teacher examples for the 11 modes, PHB self-model answers,
   boundary statements, refusals, tool use, and short greetings.
5. Keep a held-out test set before training. Target 5k-20k high-quality examples
   for a first adapter; quality beats volume.
6. Use the same system prompt in training and inference, or the persona drifts.

A first dataset can be built from exported conversations with
`training/build_dataset.py`.

### Teacher data with weightless labels

An open-weight teacher can generate the synthetic examples without changing the
weightless layer. The teacher is called through an OpenAI-compatible endpoint;
the script never downloads its weights. Every accepted record carries:

- the teacher model and licence,
- `closed_model_outputs: false` only after an explicit open-weight attestation,
- the weightless broadcast/focus/boundary label, and
- the non-sentience disclosure.

```bash
voidai own-model teacher prompts.jsonl \
  --base-url https://your-deepseek-host.example.com/v1 \
  --model deepseek-v4.1-flash-1214 \
  --api-key-env OPENAI_API_KEY \
  --out-dir training/data/teacher \
  --consent \
  --attest-open-weight-teacher \
  --attest-output-review
```

The input is JSONL with `text` or `messages`. The output is `train.jsonl`,
`val.jsonl`, `test.jsonl`, and `teacher-manifest.json`. Use the same system
prompt for training and inference. Review the teacher's model card and output
terms before training; open weights do not automatically settle output-use
questions.

The teacher improves the student's voice and coverage. It does not replace the
weightless replay set, and it is not a claim that the student inherited the
teacher's weights.

### Full VOIDASI model from a DeepSeek base

`scripts/build_voidasi_full.py` runs the complete teacher-to-student pipeline:

```text
owned prompts -> DeepSeek teacher data -> QLoRA student -> merged Transformers model
```

The default student is `deepseek-ai/DeepSeek-R1-0528-Qwen3-8B` (MIT). The default
teacher is DeepSeek V4.1 Flash. The script is a dry run unless `--run` is passed.

```bash
python3 scripts/build_voidasi_full.py --json

python3 scripts/build_voidasi_full.py \
  --teacher-base-url https://your-deepseek-host.example.com/v1 \
  --teacher-model deepseek-v4.1-flash-1214 \
  --teacher-api-key-env DEEPSEEK_API_KEY \
  --prompts training/eval_prompts.jsonl \
  --base deepseek-r1-qwen3-8b \
  --out-dir dist/voidasi-full \
  --consent --attest-open-weight-teacher --attest-output-review \
  --run
```

`--run` requires CUDA, the training extras, the teacher key, and all three
attestations. It writes the teacher splits, the QLoRA adapter, the merged model,
`README.md`, `SYSTEM_PROMPT.txt`, and `voidasi-full-manifest.json` with SHA-256
hashes. It does not publish the model. Use `scripts/hf_publish.py` after review.

This is a full 8B VOIDASI checkpoint, not a 763B full fine-tune. The 763B teacher
is remote only; full fine-tuning it is not a realistic single-host job.

### Training recipe

Starting point for Qwen3-8B:

- QLoRA 4-bit, rank 16-32, alpha 32, all linear layers.
- 1-3 epochs, learning rate 2e-4, max sequence 4096, bf16.
- Batch size 2 with gradient accumulation 4 on a 24 GB card.
- Train on assistant tokens only.
- Evaluate every checkpoint on the fixed test set, not only on training loss.

Published 2026 ranges:

- 7-8B QLoRA: about $3-$10 of GPU time on an A100, or a few dollars on an RTX
  4090/5090.
- 70B QLoRA: about $15-$30 on an H100.
- Full 70B fine-tune: roughly $380-$1,000+ in GPU time.
- A complete project with data work and evaluation is usually $5k-$15k if
  outsourced; doing the data work yourself is far cheaper.

### Serving

Serve the merged model with vLLM behind the Worker:

```bash
vllm serve /models/voidai-phb-8b \
  --served-model-name voidai-phb \
  --max-model-len 8192 \
  --gpu-memory-utilization 0.90
```

Then set Worker secrets:

```bash
npx wrangler secret put OWN_MODEL_URL   # https://your-host.example.com
npx wrangler secret put OWN_MODEL_KEY   # bearer token, if your host needs one
npx wrangler secret put OWN_MODEL_NAME  # voidai-phb
npx wrangler secret put OWN_MODEL_PRIMARY  # 1 to try the own model first
```

The Worker already calls an OpenAI-compatible `/v1/chat/completions` endpoint
when `OWN_MODEL_URL` is present. By default it runs after
Groq/OpenRouter/Gemini and before the last-resort providers. Set
`OWN_MODEL_PRIMARY=1` to try the own model first. The response header reports
`x-voidai-provider: voidai-own`.

Cost at load: a single H100 serving a 27B-class model has been measured around
$0.14 per million output tokens; an 8B model on a 24 GB card is in the same
order. Self-hosting usually wins only above roughly 50-100M tokens per month,
or when data residency and custom weights matter more than unit cost.

### Hugging Face hosting and OpenRouter

There are two different routes. Do not confuse them:

1. **Direct Hugging Face endpoint.** Deploy the merged weights to a Hugging
   Face Inference Endpoint, a GPU Space, or another HTTPS OpenAI-compatible
   server. Point the Worker at it:
   ```bash
   npx wrangler secret put OWN_MODEL_URL   # https://YOUR-ENDPOINT.endpoints.huggingface.cloud/v1
   npx wrangler secret put OWN_MODEL_NAME  # voidai-astra
   npx wrangler secret put OWN_MODEL_KEY   # HF token or endpoint bearer key
   npx wrangler secret put OWN_MODEL_PRIMARY # 1 to try it first
   ```
   This is the path that works for arbitrary VOIDASI weights. The model stays
   under the VOIDASI Hugging Face namespace.

2. **OpenRouter.** OpenRouter is a router, not a model host. It only serves
   model ids in its own catalog; it cannot call an arbitrary Hugging Face
   repository or private endpoint. If OpenRouter accepts the model, route the
   Worker through its OpenAI-compatible API:
   ```bash
   npx wrangler secret put OWN_MODEL_URL   # https://openrouter.ai/api
   npx wrangler secret put OWN_MODEL_NAME  # the exact OpenRouter model id
   npx wrangler secret put OWN_MODEL_KEY   # OPENROUTER_API_KEY
   npx wrangler secret put OWN_MODEL_PRIMARY # 1 to try it first
   npx wrangler secret put OWN_MODEL_REFERER # optional: https://your-site.example
   npx wrangler secret put OWN_MODEL_TITLE   # optional: VOIDASI
   ```
   `OWN_MODEL_URL` must be the API root (`https://openrouter.ai/api`), not the
   full `/v1/chat/completions` path, because the Worker appends the path. If the
   model is not listed on OpenRouter, use route 1 instead. Do not claim that
   OpenRouter hosts or serves arbitrary VOIDASI weights.

The public system Space at
<https://huggingface.co/spaces/VOIDASI/voidasi-system> shows the current
`own_model` state and the build path. It does not call either route.

## Track C: fully local on-device mode

This is the only path that works with no network and no provider quota.

### Android

Use **LiteRT-LM**, Google's current on-device runtime. MediaPipe LLM Inference is
maintenance-only for Android/iOS.

- Model: Gemma 4 E2B (`.litertlm`, about 2.58 GB; text-only quantized footprint
  can be around 0.8 GB).
- Runtime: `com.google.ai.edge.litert:litert-lm-android`.
- Measured on a Galaxy S26 Ultra: about 52 decode tokens/s on GPU, 0.3 s to
  first token.
- Practical floor: 4 GB RAM; flagship or upper-mid-range device for a good
  experience.
- Download the model on first run into app-private storage. Do not bundle 2.6 GB
  in the APK. Verify a SHA-256 before loading.

### iOS

- LiteRT-LM has a C++ API; the Swift wrapper is less mature.
- Alternative: llama.cpp with a GGUF build, or MLX on Apple Silicon.
- Keep the same model contract as Android so the WebView code does not branch.

### WebView bridge contract

The shared `index.html` should call one bridge, for example:

```js
window.voidaiLocalModel.generate({
  messages: [{ role: 'user', content: 'hi' }],
  maxTokens: 256,
  onToken: function (token) { /* append to the assistant bubble */ }
});
```

It returns a promise with `{ text, model, provider: 'on-device' }`. The app uses
it only when:

1. the user selects Offline, or
2. the Worker request fails with a network error, or
3. every upstream provider is exhausted.

The on-device answer must carry the same PHB boundary: symbolic state, not
sentience; no medical claims.

### App-size and performance trade-offs

| Model | Storage | Decode on flagship | Quality |
|---|---|---|---|
| Gemma 3 1B | ~0.55-1.8 GB | 20-30 tok/s | Good for short answers |
| Gemma 4 E2B | ~2.58 GB (0.8 GB text-only quantized) | ~52 tok/s GPU | Best local quality |
| Gemma 4 E4B | ~3.65 GB | ~22 tok/s GPU | Better, flagship-only |
| Qwen3-0.6B/1.7B | under 1 GB | fast | Weakest; useful for classification |

Start with Gemma 4 E2B on Android. Add iOS after the Android bridge is stable.

## Track B: Cloudflare Workers AI LoRA

Useful for a cheap persona experiment, not for the main model.

- Upload `adapter_model.safetensors` and `adapter_config.json`.
- Adapter must be under 300 MB, rank up to 32, and the base model must not be
  quantized.
- Supported families are Llama, Mistral, and Gemma; the documented LoRA bases
  are older and smaller than the current 8B-20B options.
- The free 10k-neuron/day allocation is shared across the account. VOIDAI
  already exhausted it in normal use.

## Licensing and GPL

- The app stays GPL-2.0-or-later. Model weights are separate works with their
  own licences.
- Qwen3 and gpt-oss are Apache 2.0; include the licence and NOTICE files.
- Gemma has its own terms. Verify the exact Gemma 4 model card before shipping.
- Llama 4 is not OSI-open and adds attribution and MAU conditions.
- Do not train on data the user does not own or have consent to use.
- Keep the existing VoidZero attribution and GPL notices.

## Safety and evaluation

Every candidate model must pass:

- PHB boundary: no claim of consciousness, sentience, physical energy, quantum
  brain, or medical advice.
- Identity: VOIDAI/Alice, built by Jacob, no false provider claims.
- 11 modes: the requested mode changes the answer shape.
- Self-model: formulas and live values only when asked; no telemetry dumping.
- Refusal: benign religion/metaphysics allowed; pathogen/toxin/weapon requests
  refused.
- Secret handling: never echo keys, tokens, or private memory.
- Regression: a fixed 200-300 prompt suite, scored automatically and reviewed by
  a human.

## LookAtMyQuant / Qwen4-35B-A3B

The LookAtMyQuant (LAMQ) Qwen4-35B-A3B release is real, but the headline needs
the right units:

- The 3.5 GB tier is **3.5 GB peak RAM plus 10.6 GB cold flash** and about
  18.6 GB total on disk. It is not a 3.5 GB total model.
- The same tier reports 85.17% on a 263-item reasoning suite in stock mode and
  74.90% in fast mode. The BF16 reference is 87.07%.
- The 14.7 GB tier reports 88.59%, slightly above the BF16 reference on that
  one suite. That is a small evaluation difference, not a general guarantee
  that compression always improves a model.
- "Zero retraining" applies to the 14.7 GB tier. The 3.5 GB tier is built from
  distilled 2-bit weights, so it is not training-free end to end.
- It needs MLX on Apple Silicon or CUDA on NVIDIA. The cold-expert and lookup
  tables stream from storage; prompts stay local when it runs locally.

### Can VOIDAI use it?

Yes for a desktop or self-hosted path, with limits:

- Run a LAMQ-compatible OpenAI server locally, then point the CLI at it:
  `voidai --base-url http://127.0.0.1:8000/v1 --model <served-name> "prompt"`.
  Loopback HTTP is allowed for local model servers.
- For the Worker, set `OWN_MODEL_URL` only to an HTTPS endpoint the Worker can
  reach. A `127.0.0.1` URL on the Worker would point at Cloudflare, not the
  user's laptop. Use a tunnel or a self-hosted HTTPS host.
- Do not bundle the model in the Android or iOS app. The current mobile clients
  are WebViews; an 18.6 GB checkpoint plus a native MLX/CUDA runtime is outside
  the APK/IPA model. A native inference bridge and download manager would be a
  separate project.
- Keep the separate VOIDAI and VOIDAI BOT packages. LAMQ is an optional model
  runtime, not a replacement for the Worker, Supabase memory, or the PHB
  control layer.
- Do not claim "3.5 GB total", "zero retraining for every tier", or
  "compression always beats the original". Report peak RAM, cold storage, and
  the exact evaluation suite.

## 90-day plan

| Weeks | Work | Exit criterion |
|---|---|---|
| 1-2 | Export and clean data; build eval suite | 5k+ clean examples and 200+ eval prompts |
| 3-4 | QLoRA Qwen3-8B; three runs | Adapter beats base on the eval suite |
| 5-6 | vLLM deploy; set `OWN_MODEL_URL`; route traffic | `x-voidai-provider: voidai-own` in production |
| 7-8 | Android LiteRT-LM prototype; model download + bridge | Airplane-mode chat works on one device |
| 9-10 | iOS bridge; quantization and memory tuning | Airplane-mode chat works on one iPhone |
| 11-12 | Distill 8B into 2B if quality holds; release | On-device fallback ships in both apps |

## Decision

Build Track A first. It is the shortest path to a VOIDAI-shaped model that removes
the Groq/OpenRouter quota dependency. Build Track C in parallel only for offline
mode. Skip from-scratch pretraining unless the goal changes to research, because
the data, compute, and evaluation cost is orders of magnitude higher for a worse
result.

## References

- Cloudflare Workers AI LoRA limits: https://developers.cloudflare.com/workers-ai/features/fine-tunes/loras/
- Cloudflare Workers AI model catalogue: https://developers.cloudflare.com/workers-ai/models/
- Unsloth Qwen3 fine-tuning: https://unsloth.ai/docs/models/tutorials/qwen3-how-to-run-and-fine-tune
- LiteRT-LM overview and benchmarks: https://developers.google.com/edge/litert-lm/overview
- LiteRT-LM Android/iOS migration: https://developers.google.com/edge/litert-lm
- vLLM: https://docs.vllm.ai/
