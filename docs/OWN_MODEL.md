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

```bash
voidai own-model status
voidai own-model doctor          # same checks; exits 1 when training is not ready
voidai own-model dataset conversations.json --consent --attest-no-closed-model-outputs
voidai own-model train --base astra --run
voidai own-model serve --model-path training/out/voidai-own-model-merged --run
voidai own-model eval --base-url http://localhost:8000 --model voidai-own --run
voidai own-model ondevice --model gemma-4-e2b --file /path/to/gemma-4-e2b.litertlm --sha256 ...
voidai own-model manifest --out training/out/own-model-manifest.json
voidai own-model hardware
voidai own-model fit --vram 16
```

## Artifacts

`status` looks for the adapter and the merged model **for the base you asked
about**. The 0.6B preview lives under `dist/voidasi-gpt-0.6b*` (the newest run
wins) and every other base under `training/out/`. A preview run is never
reported as the 8B adapter: each artifact is opened, its declared base is read
from `training_report.json`, `adapter_config.json`, or `config.json`, and a
mismatch is listed under "missing" instead of being counted as ready.

`VOIDAI_OWN_MODEL_DIR` and `VOIDAI_DATASET_DIR` override both lookups, which is
how an off-repo run on a GPU host is reported. `voidai own-model train` takes
its train and val splits from the same per-base directory, and warns when a
split is absent.

`voidai own-model ondevice --file` verifies the SHA-256 when you pass
`--sha256`, and always reports the file's name and size against the registry
entry, warning when the file is not the declared model.

## Accelerators

`voidai own-model hardware` reports the accelerators this machine can actually
reach, lists research backends with their citations, and states which backend
each workload would use. `voidai own-model fit --vram N` answers the other
question: which registered bases fit a card of N GB at 4-bit, largest first.
Registered bases include the MIT-licensed DeepSeek R1 distills (1.5B to 32B)
alongside the Qwen3 family.

Training is CPU or CUDA only. Analog optical accelerators such as Microsoft's
AOC are a research path: the Nature paper demonstrates inference and
combinatorial optimization on a prototype, and no SDK, hosted endpoint, or
purchasable unit exists. See [docs/ANALOG_OPTICAL.md](ANALOG_OPTICAL.md) for the
citation, what the paper claims, and what would have to change before training
could target it. Building from a phone or a free GPU tier is covered in
[docs/PRODUCTION_GPU.md](PRODUCTION_GPU.md).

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
| A. Hosted fine-tune | QLoRA on Qwen3-8B/14B, served with vLLM | Close to the base model, strongly VOIDAI-shaped | $3-$30 GPU time per run; $1.40-$5/hr to serve | Primary recommendation |
| B. Workers AI LoRA | Upload a LoRA adapter to Cloudflare Workers AI | Limited by the small supported bases (Llama 2 7B, Mistral 7B, Gemma 2B/7B) | Free during the open beta | Cheap experiment, not the main brain |
| C. On-device model | Gemma 4 E2B or Gemma 3 1B through LiteRT-LM / llama.cpp | Lower than 8B-20B, but private and offline | No per-token cost; +0.8-2.6 GB storage | Offline fallback and privacy mode |

Recommended order: **A, then C, then B only as a test.**

## Track A: VOIDAI-owned hosted model

### Base model

Prefer an Apache-2.0 base:

- **Qwen3-8B** — fits QLoRA on a 12-16 GB GPU; strong general ability; Apache 2.0.
- **Qwen3-14B** — better quality; 16-24 GB QLoRA; Apache 2.0.
- **Qwen3-0.6B** — CPU preview and on-device-class base; Apache 2.0. This is the
  base for the public VOIDASI GPT 0.6B preview, not the full production model.
- Avoid Llama 4 for a no-conditions product: its community licence has a
  700M-MAU clause, an acceptable-use policy, and EU multimodal restrictions.
- Verify the exact model card before shipping. Licences change between releases.

### Data

The model learns voice and behaviour from examples, not from the system prompt.

1. Export conversations the user owns. Do not train on other users' data without
   explicit consent.
2. Strip emails, phone numbers, API keys, addresses, and any secret-shaped string.
3. Deduplicate and remove low-quality turns.
4. Add synthetic teacher examples for the 13 modes, PHB self-model answers,
   boundary statements, refusals, tool use, and short greetings.
5. Keep a held-out test set before training. Target 5k-20k high-quality examples
   for a first adapter; quality beats volume.
6. Use the same system prompt in training and inference, or the persona drifts.

A first dataset can be built from exported conversations with
`training/build_dataset.py`. The teacher-generation step is separate because it
needs a model and a review pass.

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

### Production corpus from public data

`scripts/build_production_corpus.py` assembles a provenance-tracked chat corpus
from public, licensed datasets: GSM8K (MIT), MBPP (CC-BY-4.0), SQuAD
(CC-BY-SA-4.0), MMLU (MIT), and ARC-Challenge (CC-BY-SA-4.0), plus the local
preview rows. It decontaminates validation and test splits and writes a manifest
with per-source counts, licences, and SHA-256 digests.

```bash
/workspace/venv/bin/python scripts/build_production_corpus.py   --out training/data/v2 --base-label Qwen3-8B
```

The published private mirror is `VOIDASI/voidai-production-corpus`. It is not
human-reviewed conversation data, and the manifest says so. The combined corpus
inherits CC-BY-SA-4.0 from the share-alike sources.

### HF Jobs paid lane

Hugging Face Jobs can run the 8B build when the account has pre-paid credit.
The token needs `job.write` and `repo.write`; the job mounts the private corpus
and publishes the adapter and merged model.

```bash
export HF_TOKEN=...
export CONFIRM=yes
FLAVOR=l40sx1 MAX_STEPS=1000 scripts/hf_jobs_build.sh
```

An L40S plan over 5,687 train rows at 2 epochs and 2,048 tokens is about
3.6 GPU-hours. At the published L40S rate that is roughly $6.50, before storage
or egress. The script refuses to run without `CONFIRM=yes`.

A `402 Payment Required` from `POST /api/jobs/me` means the account has no
pre-paid Jobs balance. Adding credit is an operator action; the code path is
ready and does not need a change.

### Free Kaggle lane

`notebooks/voidasi-8b-qlora-kaggle.ipynb` is a ready notebook for a free T4.
It clones the repository, installs the training stack, downloads
`VOIDASI/voidai-production-corpus`, runs an adapter-only 8B QLoRA, and publishes
the adapter. A T4 cannot merge 8B weights; use a 24 GB or 48 GB card for the
merge. Read `HF_TOKEN` from Kaggle Secrets, never from a cell.

### Readiness gate

Run the whole-system audit before a build or a release:

```bash
PYTHONPATH=python-src python3 -m voidai readiness
PYTHONPATH=python-src python3 -m voidai readiness --json
PYTHONPATH=python-src python3 -m voidai readiness --tests
```

It aggregates the version, cross-reference, and coherence audits with the
source surfaces, canonical identity text, preview artifacts, reviewed training
rows, and 8B artifacts. It reports `production model: NOT READY` until the
reviewed dataset reaches 5,000 rows and `dist/voidasi-gpt-8b` holds a merged
checkpoint. That is a gate, not a failure of the wiring checks.

### CPU preview: Qwen3-0.6B

A CPU-only preview is available so the own-model path can be trained and served
without a CUDA host. It is a real LoRA fine-tune, not a mock, but it is not the
full 8B production model.

```bash
python3 scripts/train_cpu_lora.py \
  --base-model Qwen/Qwen3-0.6B \
  --train astra/data/train.jsonl \
  --val astra/data/val.jsonl \
  --output dist/voidasi-gpt-0.6b \
  --max-steps 400 --max-seq-length 384

python3 scripts/serve_hf_model.py \
  --model dist/voidasi-gpt-0.6b/merged \
  --host 127.0.0.1 --port 8080
```

Publish the complete repository (merged weights, adapter, card, training
report) with one command. It refuses host-path leaks before upload:

```bash
export HF_TOKEN=...   # token with write access to the VOIDASI account
python3 scripts/publish_own_model.py \
  --model-dir dist/voidasi-gpt-0.6b \
  --repo-id VOIDASI/voidasi-gpt-0.6b --public
```

The public preview is `VOIDASI/voidasi-gpt-0.6b` on Hugging Face. Point
`OWN_MODEL_URL` at the local server to test routing. The GitHub release also
attaches the merged weights, adapter, model card, training report, and license
with SHA-256 sidecars. The 0.6B model is suitable for identity, mode, boundary,
and short-answer checks; use Qwen3-8B/14B for production quality. It is not an
ASI, a superintelligence, or a sentient system.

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

### Quantized GGUF artifacts

`scripts/export_gguf.py` converts a merged checkpoint to GGUF, quantizes it, and
benchmarks it on the machine that will serve it. The 0.6B preview at Q4_K_M is a
373 MiB file that ran 292 tok/s prompt and 59 tok/s generation on four CPU
threads with no GPU. Measured sizes, the serving command, and an honest account
of which hardware tricks transfer are in [GGUF_LANE.md](GGUF_LANE.md).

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
- 13 modes: the requested mode changes the answer shape.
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
