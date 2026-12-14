# Cloud GPU and simulation

There are two different things:

- A **desktop or CPU CLI** can run the whole pipeline in tiny simulation mode.
  It proves the corpus, train, eval, package, and metadata steps work. It does
  not produce production weights.
- A **cloud GPU** can run the full GPT and Astra builds. The repository has a
  launcher for any CUDA host with SSH or a notebook terminal.

For the 0.1B-70B budget ladder, free tiers, grants, and open corpora, see
[COMPUTE_AND_CORPUS.md](COMPUTE_AND_CORPUS.md). For a bounded real corpus
sample and a data-to-eval CPU smoke run, use:

```bash
ROWS=200 STEPS=50 scripts/smoke_train_corpus.sh /tmp/voidai-corpus-smoke
```

## Simulation on CPU

```bash
python3 scripts/simulate_full_build.py --steps 5
```

This runs both pipelines with tiny configs and writes:

```text
dist/simulate/simulate-manifest.json
dist/simulate/gpt/
dist/simulate/astra/
```

Use `--gpt-data` and `--astra-data` to test the same reviewed-data paths the
full build uses:

```bash
python3 scripts/simulate_full_build.py \
  --steps 5 \
  --gpt-data /data/gpt-corpus \
  --astra-data /data/reviewed-conversations.jsonl
```

## Full build on a cloud GPU

Use a 24 GB GPU for Astra QLoRA on `gpt-oss-20b`. A 16 GB card can work with a
shorter sequence length, but 24 GB is the comfortable floor.

Providers that work with the same commands:

- RunPod GPU pods
- Lambda Cloud
- Vast.ai
- Google Colab or Kaggle notebooks with a GPU runtime
- Hugging Face Jobs or any rented CUDA VM

### 1. Get the code and dependencies

```bash
git clone https://github.com/jvoidial/void-ai-apk.git
cd void-ai-apk
python3 -m pip install -r training/requirements.txt
python3 -m pip install numpy huggingface_hub
```

### 2. Export secrets without putting them in shell history

```bash
read -rsp "HF token: " HF_TOKEN
echo
export HF_TOKEN
export GPT_HF_REPO=your-org/voidai-gpt-base
export ASTRA_HF_REPO=your-org/voidai-astra-20b
export GPT_DATA=/data/gpt-corpus
export ASTRA_DATA=/data/reviewed-conversations.jsonl
```

`HF_TOKEN` is a write credential. Keep it out of logs, notebooks, app bundles,
and public repositories. See [HUGGING_FACE.md](HUGGING_FACE.md) for the licence,
model-card, and regional-availability checklist.

### 3. Run both full builds

```bash
bash scripts/cloud_gpu_build.sh
```

The launcher checks `nvidia-smi`, installs dependencies, builds GPT, uploads it,
builds and merges Astra, uploads it, and writes `dist/cloud/release/CLOUD_BUILD.md`.

Set optional values before the command:

```bash
export GPT_MODE=base
export ASTRA_BASE=unsloth/gpt-oss-20b
export ASTRA_EPOCHS=1
export OUT_DIR=dist/cloud
```

### 4. Run only one model

```bash
# GPT only
python3 scripts/voidai_gpt_build.py \
  --mode base \
  --data /data/gpt-corpus \
  --out-dir dist/cloud/gpt
python3 scripts/hf_publish.py \
  --model-dir "$(cat dist/cloud/gpt/model-dir.txt)" \
  --repo-id your-org/voidai-gpt-base

# Astra only
python3 scripts/astra_full_build.py \
  --mode qlora \
  --skip-scan \
  --qlora-base unsloth/gpt-oss-20b \
  --qlora-epochs 1 \
  --data /data/reviewed-conversations.jsonl \
  --out-dir dist/cloud/astra
python3 scripts/hf_publish.py \
  --model-dir dist/cloud/astra/qlora/adapter-merged \
  --repo-id your-org/voidai-astra-20b
```

## GitHub Actions

The same full build is available through `release.yml`:

```bash
gh workflow run release.yml \
  -f tag=v1.8.55 \
  -f build_models=true \
  -f model_runner=gpu \
  -f gpt_mode=base \
  -f gpt_data=/data/gpt-corpus \
  -f astra_data=/data/reviewed-conversations.jsonl \
  -f gpt_hf_repo=your-org/voidai-gpt-base \
  -f astra_hf_repo=your-org/voidai-astra-20b
```

That path needs a self-hosted CUDA runner with the label `gpu` and a repository
secret named `HF_TOKEN`.

For a smaller automated capability and release-reliability gate that does not
upload weights, use `scripts/gpu_proof.py` or
[GPU_PROOF.md](GPU_PROOF.md). It builds and evaluates a checkpoint, runs the
BOT and release-alignment tests, and writes a SHA-256-covered proof report.

## What this environment can and cannot do

This workspace has a CPU only. It has no NVIDIA device, no cloud-provider
credentials, no `HF_TOKEN`, and no reviewed production dataset. It can run the
simulation and prepare the launcher, but it cannot start a paid GPU job or
upload weights on your behalf.
