# Automated VOIDAI GPT build

`scripts/voidai_gpt_build.py` builds the from-scratch `voidai-gpt` model. It is
separate from the Astra QLoRA path: this pipeline trains the custom PyTorch GPT
architecture in `voidai-gpt/`, then packages a runnable model directory.

## Modes

| Mode | Config | Approx params | Hardware |
|---|---|---:|---|
| `tiny` | `tiny.json` | 0.9M | CPU smoke test |
| `small` | `small.json` | 10.7M | CPU or small GPU |
| `base` | `base.json` | 85M | one GPU |
| `medium` | `medium.json` | 304M | one to four GPUs |
| `1b` | `1b.json` | 1.2B | eight or more GPUs, or a long rented run |

`--mode auto` selects `tiny` when CUDA is unavailable and `base` when CUDA is
available.

## Local build

```bash
python3 -m pip install -r voidai-gpt/requirements.txt

python3 scripts/voidai_gpt_build.py \
  --mode base \
  --data /data/licensed-corpus \
  --out-dir dist/voidai-gpt-build
```

CPU smoke test:

```bash
python3 scripts/voidai_gpt_build.py \
  --mode tiny \
  --steps 50 \
  --out-dir dist/voidai-gpt-build
```

Useful flags:

```text
--steps N          override the mode default
--batch-size N     per-device batch size
--grad-accum N     gradient accumulation
--dtype auto|float32|bfloat16|float16
--tokenizer byte|gpt2
--data PATH        repeatable licensed file or directory
--resume PATH      resume from a checkpoint
--compile          enable torch.compile on supported hosts
--skip-seed        reuse astra/data/seed_conversations.jsonl
```

The repository docs are only a smoke corpus. A useful model needs a large,
reviewed corpus. Pass it with `--data`; do not train on private conversations or
on closed-model outputs whose terms forbid it.

## Evaluation suite

`scripts/eval_gpt.py` loads any checkpoint from this pipeline and reports:

- parameter and non-embedding parameter counts
- validation perplexity when `--data-dir` is supplied
- deterministic generation for a fixed seed
- tokens per second
- a Monte Carlo sweep over seeds and temperatures

```bash
python3 scripts/eval_gpt.py \
  --ckpt dist/voidai-gpt-build/voidai-gpt-base/pytorch_model.pt \
  --tokenizer dist/voidai-gpt-build/voidai-gpt-base/tokenizer.json \
  --data-dir dist/voidai-gpt-build/data
```

The harness is CPU/GPU agnostic. Use it on the `tiny` smoke model before a full
run, then repeat it on the full checkpoint. A 120-step tiny run reaches
validation perplexity 18.19 and deterministic generation, but its text is not
useful. Treat perplexity and task prompts as separate signals; neither one
proves general intelligence.

## GitHub Actions

The workflow is `.github/workflows/build-voidai-gpt.yml`. It is manual
(`workflow_dispatch`) because a real full build needs a GPU runner and a large
corpus.

1. Register a self-hosted runner with the label `gpu`, or use a larger hosted
   runner label your account provides.
2. Open **Actions → Build VOIDAI GPT → Run workflow**.
3. Choose:
   - `mode`: `base`, `medium`, or `1b` for a full run
   - `runner`: `gpu` or the label of the GPU runner
   - `steps`: empty for the mode default, or a shorter smoke run
   - `data`: a path already available on the runner, or leave empty for the
     repository smoke corpus
   - `upload_hf`: true to upload the packaged model directory
   - `hf_repo`: `your-org/voidai-gpt-base`
4. Download the `voidai-gpt-build` artifact, or let the workflow publish it.

The workflow uses `ubuntu-latest` plus CPU PyTorch for `tiny` smoke builds. For
`base`, `medium`, and `1b`, use a CUDA runner with enough VRAM and disk. A 1B
checkpoint plus optimizer state can be tens of gigabytes.

## Output

The build writes:

```text
dist/voidai-gpt-build/
  BUILD.md
  manifest.json
  model-dir.txt
  voidai-gpt-<mode>/
    README.md
    config.json
    model.py
    pytorch_model.pt
    pytorch_model.pt.sha256
    serve.py
    tokenizer.json
    tokenizer.py
```

`model-dir.txt` is the directory to publish. The model directory includes the
server code, so it can be served directly:

```bash
cd dist/voidai-gpt-build/voidai-gpt-base
python3 serve.py --ckpt pytorch_model.pt --tokenizer tokenizer.json \
  --host 0.0.0.0 --port 8000 --model-name voidai-gpt \
  --api-key "$VOIDAI_MODEL_KEY"
```

Then point the Cloudflare Worker at it:

```bash
cd cloudflare-worker
npx wrangler secret put OWN_MODEL_URL       # https://your-host.example.com
npx wrangler secret put OWN_MODEL_NAME      # voidai-gpt
npx wrangler secret put OWN_MODEL_KEY       # same value as --api-key
npx wrangler secret put OWN_MODEL_PRIMARY   # 1
npx wrangler deploy
```

## Hugging Face

`scripts/hf_publish.py` uploads a model directory:

```bash
export HF_TOKEN=...
python3 scripts/hf_publish.py \
  --model-dir dist/voidai-gpt-build/voidai-gpt-base \
  --repo-id your-org/voidai-gpt-base
```

Dry run first:

```bash
python3 scripts/hf_publish.py \
  --model-dir dist/voidai-gpt-build/voidai-gpt-base \
  --repo-id your-org/voidai-gpt-base \
  --dry-run
```

Keep the base licence and NOTICE files with the upload, and use the Astra model
card when you publish a merged checkpoint. Hugging Face hosting follows its
terms and regional availability; see [HUGGING_FACE.md](HUGGING_FACE.md).

## Transformers-compatible export

The from-scratch GPT is a custom PyTorch architecture. `voidai-gpt/transformers_model.py`
wraps the same architecture as `VoidAIConfig` and `VoidAIForCausalLM`, so the
weights can be saved and loaded through Transformers:

```bash
pip install -r voidai-gpt/requirements-transformers.txt
python3 scripts/export_hf_model.py \
  --config voidai-gpt/configs/tiny.json \
  --out-dir dist/voidasi-transformers \
  --smoke-train-steps 50
```

The export writes `model.safetensors`, `config.json`, a byte-level tokenizer,
the custom model code, and `verification.json`. Verification reloads the model
with `AutoModelForCausalLM(..., trust_remote_code=True)` and compares logits
against the in-memory model.

To convert an existing checkpoint:

```bash
python3 scripts/export_hf_model.py \
  --checkpoint dist/voidai-gpt-build/voidai-gpt-base/pytorch_model.pt \
  --out-dir dist/voidasi-transformers-base
```

The saved checkpoint config is used when `--config` is omitted. The result
loads through standard Transformers with `trust_remote_code=True`. vLLM and TGI
support for custom architectures varies by version, so verify their
`trust_remote_code` path before serving. The QLoRA path remains the recommended
production route for a larger model:

```bash
python3 scripts/astra_full_build.py --mode qlora --qlora-base unsloth/gpt-oss-20b
```

That produces a merged Transformers checkpoint, which `scripts/hf_publish.py`
can upload and a Hugging Face Inference Endpoint can serve.

## Release attachment

After downloading the artifact:

```bash
TAG=v1.8.55
gh release upload "$TAG" dist/voidai-gpt-build/voidai-gpt-base/pytorch_model.pt \
  dist/voidai-gpt-build/voidai-gpt-base/tokenizer.json \
  dist/voidai-gpt-build/manifest.json --clobber
```

Do not attach multi-gigabyte checkpoints to a normal GitHub release unless the
release asset limit and your bandwidth budget allow it. Prefer Hugging Face or
object storage for large weights.
