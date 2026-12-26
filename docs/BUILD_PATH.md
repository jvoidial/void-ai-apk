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

## Parity target

VOIDASI GPT is not DeepSeek-class today and the repository should not claim it
is. The 0.6B preview validates the dataset, QLoRA loop, merge, serve, and
evaluation path. It is too small and the reviewed set is too narrow to match a
frontier assistant.

Use three honest tiers:

| Tier | Base | Data | What it can realistically do |
| --- | --- | --- | --- |
| Preview | Qwen3-0.6B | 50-500 examples | persona, mode routing, pipeline proof |
| Product | Qwen3-8B / 14B | 5k-50k reviewed examples | strong chat, coding, research, tool use |
| Research | 32B+ or MoE | 500k+ examples plus preference tuning | closer reasoning, still not frontier parity |

DeepSeek-V3 is a 671B-parameter MoE with about 37B active parameters, trained
on trillions of tokens. Matching that needs a frontier training budget, a large
reviewed corpus, and a head-to-head evaluation. A single 24 GB GPU and a small
conversation set cannot close that gap.

The practical next target is the product tier: Qwen3-8B QLoRA on a reviewed set,
then DPO/GRPO on preference pairs, then live mode and refusal evals. Report the
result as "VOIDASI 8B", not as DeepSeek parity.

## Path A: fastest product model (recommended first)

Use QLoRA on an open-weight 8B-20B base. This is cheaper and better than a 1B
from-scratch model for a first product.

1. Build a reviewed conversation set with `training/build_dataset.py` and
   `voidai facets check --strict`.
2. Rent one 24 GB GPU (RTX 4090, A10G, L4, or A100).
3. Train a QLoRA adapter on Qwen3-8B or `Qwen3-8B`.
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

## Next actions

1. Apply to NVIDIA Inception and one GPU credit program.
2. Build a reviewed 10k-50k conversation set and run the facet checker.
3. Rent one 24 GB GPU and run the QLoRA path.
4. Evaluate against `training/eval_prompts.jsonl`.
5. Serve, wire `OWN_MODEL_URL`, and build the BOT packages.
6. Keep the symbolic calibration and boundary tests in CI.
