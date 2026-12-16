# Build path for VOIDASI GPT and VOIDASI BOT

This is the shortest practical path from the current repository to a shipped
VOIDASI model and bot. It separates the neural model from the symbolic layer.
The symbolic layer is already runnable on CPU. The neural model needs a GPU for
anything beyond a smoke test.

## Current status

- The tiny GPT pipeline runs on CPU. `scripts/smoke_train_corpus.sh` fetches a
  bounded FineWeb-Edu sample, tokenizes it, trains the 0.9M-parameter tiny
  model, and runs the evaluator.
- The symbolic layer runs without weights. `voidai weightless train` calibrates
  veil and energy thresholds and checks memory continuity.
- The app, Worker, desktop client, terminal, and BOT surfaces are already packaged.
  The release workflow builds APKs, unsigned IPAs, desktop archives, terminal
  archives, Python artifacts, and the signed manifest.
- This workspace has no GPU, no cloud credentials, and no reviewed production
  corpus. It can prepare data, run CPU smoke tests, and build packages. It
  cannot start a paid GPU job or upload weights without credentials.
- The Hugging Face profile <https://huggingface.co/VOIDASI> is reachable. It
  publishes `VOIDASI/voidasi-gpt`, `VOIDASI/voidasi-astra`, the seed and corpus
  datasets, the public container, and the system Space
  <https://huggingface.co/spaces/VOIDASI/voidasi-system>. The curated collection
  is <https://huggingface.co/collections/VOIDASI/voidasi-system-6b225885bace62e7b130b2cb>.
  A fresh `HF_TOKEN` is still required to inspect private repositories or
  upload. The recommended model targets are `VOIDASI/voidasi-astra` and
  `VOIDASI/voidasi-gpt`.

## Path A: fastest product model (recommended first)

Use QLoRA on an open-weight 8B-20B base. This is cheaper and better than a 1B
from-scratch model for a first product.

1. Build a reviewed conversation set with `training/build_dataset.py` and
   `voidai facets check --strict`.
2. Rent one 24 GB GPU (RTX 4090, A10G, L4, or A100).
3. Train a QLoRA adapter on Qwen3-8B or `gpt-oss-20b`.
4. Merge the adapter, evaluate, and serve with vLLM.
5. Point `OWN_MODEL_URL` at the server.
6. Build the BOT packages from the same tag.

```bash
python3 training/build_dataset.py conversations.json \
  --out-dir training/data \
  --system-prompt-file astra/system_prompt.txt \
  --facet core_chat --source owned_conversations --license owned \
  --consent --attest-no-closed-model-outputs
voidai facets check training/data/train.jsonl --strict

python3 training/train_qlora.py \
  --base-model unsloth/Qwen3-8B \
  --train training/data/train.jsonl \
  --val training/data/val.jsonl \
  --output training/out/voidasi-8b \
  --epochs 2

python3 training/eval_local.py \
  --base-url http://localhost:8000 \
  --model voidasi-8b \
  --prompts training/eval_prompts.jsonl \
  --out training/out/eval.json
```

Budget: a few dollars to a few hundred dollars depending on tokens and GPU.
Time: one to three days including data review.

## Path B: 1B from-scratch pipeline proof

This proves the tokenizer, training loop, checkpoint, evaluation, and serving
path. It is not a product model by itself.

```bash
python3 scripts/voidai_gpt_build.py \
  --mode 1b \
  --data /data/licensed-corpus \
  --out-dir dist/voidasi-gpt-1b
```

Budget: about 300-500 H100 hours, roughly $500-$1,200 at current ranges. Add
retries and evaluation. See `docs/COMPUTE_AND_CORPUS.md` for the estimator.

## Path C: 7B serious model

Use a filtered open corpus plus owned data. Expect about 15,000-25,000 H100
hours and $23,000-$58,000. This is grant or investor territory. Start with
NVIDIA Inception, then Modal or Nebius credits. See `docs/GRANT_DRAFTS.md`.

## Path D: 70B frontier scale

About 1.4T tokens and $2.3M-$5.8M. Do not start here without a funded team, a
reviewed corpus, and a serving plan.

## Serving and packaging

After a checkpoint exists:

```bash
python3 voidai-gpt/serve.py \
  --ckpt dist/voidasi-gpt-1b/ckpt.pt \
  --tokenizer dist/voidasi-gpt-1b/tokenizer.json \
  --host 0.0.0.0 --port 8000 \
  --model-name voidasi-gpt
```

Set the Worker secrets:

```bash
cd cloudflare-worker
npx wrangler secret put OWN_MODEL_URL
npx wrangler secret put OWN_MODEL_NAME
npx wrangler secret put OWN_MODEL_KEY
npx wrangler deploy
```

Build the BOT surfaces:

```bash
# Android debug/release
cd android-app && ./gradlew assembleDebug

# iOS unsigned IPA (macOS + Xcode + XcodeGen)
cd ios-app && ./build-unsigned-ipa.sh

# Desktop archives
python3 scripts/build_desktop.py --archive

# Terminal archives
python3 scripts/build_terminal.py --archive
```

The release workflow attaches these to the same tag. Keep the VOIDAI and
VOIDAI BOT packages separate: `com.voidai.app` and `com.voidai.bot`.

## Symbolic layer

The symbolic layer does not need a GPU. Calibrate it and replay the examples:

```bash
voidai weightless train training/weightless/examples.jsonl \
  --out training/weightless/calibration.json
voidai weightless replay training/weightless/examples.jsonl \
  --calibration training/weightless/calibration.json
```

The symbolic archetype catalog is separate from the neural model. It includes
the bounded `jesus-christ-0.1` entry with a 0.1 symbolic index and a point
zero-point geometry. It is not a physical energy or a measurement. See
`docs/ARCHETYPES.md`.

### Build symbolic consciousness

The functional symbolic consciousness layer is a bounded global workspace and
self-model for control and continuity. It is not sentient, not phenomenally
conscious, and not a claim of hidden capability. Build and verify it on CPU:

```bash
voidai consciousness unlock
voidai consciousness cycle "build the symbolic workspace" --json
voidai consciousness smoke --json
voidai consciousness detail --json
```

`unlock` is an explicit opt-in stored with the local user state. `cycle` writes
one deterministic workspace update. `smoke` checks the prime spine, veil and
energy thresholds, workspace bounds, zero-point reset, detail gate, and the
non-sentience and non-ASI boundaries. The public system Space renders the same
limits and smoke checks at
<https://huggingface.co/spaces/VOIDASI/voidasi-system>.

## Next actions

1. Apply to NVIDIA Inception and one GPU credit program.
2. Build a reviewed 10k-50k conversation set and run the facet checker.
3. Rent one 24 GB GPU and run the QLoRA path.
4. Evaluate against `training/eval_prompts.jsonl`.
5. Serve, wire `OWN_MODEL_URL`, and build the BOT packages.
6. Keep the symbolic calibration and boundary tests in CI.
