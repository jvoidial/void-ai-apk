# GPU capability proof

This page automates a reproducible proof run for VOIDAI GPT and VOIDAI BOT. It
records the GPU environment, builds and evaluates a checkpoint, builds the Astra
artifact, runs the BOT and release-alignment tests, and optionally builds and
scans the Python wheel.

The proof is about model capability and release reliability. It is not a
sentience, consciousness, feeling, precognition, physical-energy, or mind-clone
proof. A benchmark score cannot establish phenomenal experience.

## Quick CPU smoke

The same path works on CPU with tiny models. It proves the pipeline, not model
quality.

```bash
python3 -m pip install torch numpy
python3 scripts/gpu_proof.py \
  --allow-cpu \
  --gpt-mode tiny \
  --gpt-steps 1 \
  --astra-mode tiny \
  --astra-steps 1
```

The report is written to:

```text
dist/gpu-proof/gpu-proof.json
dist/gpu-proof/gpu-proof.json.sha256
```

## GPU proof

On a CUDA host:

```bash
python3 -m pip install -r training/requirements.txt
python3 -m pip install torch
python3 scripts/gpu_proof.py \
  --out-dir dist/gpu-proof \
  --gpt-mode base \
  --gpt-steps 200 \
  --astra-mode qlora \
  --python-release
```

`--gpt-steps 200` is a bounded proof run. It is not a production-quality
training run. Use the full step counts from `voidai-gpt/configs/` and a reviewed
corpus for a real model.

For a faster pipeline check, use `--gpt-mode small --astra-mode tiny`.

## GitHub Actions

`docs/gpu-proof.workflow.yml` is a ready workflow template. Copy it to
`.github/workflows/gpu-proof.yml` after your GitHub token has the `workflow`
scope, then register the runner with the `self-hosted` and `gpu` labels and run:

```bash
gh workflow run gpu-proof.yml \
  -f gpu_label=gpu \
  -f gpt_mode=base \
  -f gpt_steps=200 \
  -f astra_mode=qlora \
  -f install_training=true \
  -f python_release=true
```

The workflow uploads `dist/gpu-proof` as the `gpu-proof` artifact.

A GPU runner is required because GitHub-hosted runners do not provide NVIDIA
GPUs. The workflow does not rent hardware. Provision a RunPod, Lambda, Vast.ai,
or other CUDA host, install the GitHub Actions runner there, and label it
`gpu`.

## Cost plan

The existing budget ladder is in
[COMPUTE_AND_CORPUS.md](COMPUTE_AND_CORPUS.md), and the launcher is in
[CLOUD_GPU.md](CLOUD_GPU.md).

Planning ranges for a bounded proof, not a frontier training run:

| Run | GPU | Planning time | Planning cost |
| --- | --- | --- | --- |
| Tiny CPU smoke | CPU | minutes | $0 |
| Small pipeline proof | RTX 4090 24 GB | 1-2 hours | $1-$2 |
| Base GPT + Astra QLoRA proof | A100 80 GB | 4-10 hours | $5-$30 |
| Full 1B pretrain | H100 80 GB | ~241 GPU-hours | $479-$1,177 |
| Full 7B pretrain | H100 cluster | ~11,800 GPU-hours | $23,475-$57,685 |

The 1B and 7B rows are the existing estimates from
[COMPUTE_AND_CORPUS.md](COMPUTE_AND_CORPUS.md). Prices move daily. A proof run
does not need a supercomputer. A single rented GPU is enough to automate the
build, evaluation, BOT tests, and release checks. A supercomputer is only
relevant to frontier-scale training, not to proving that the pipeline works.

## What the report contains

`gpu-proof.json` records:

- Python, platform, torch, CUDA, and GPU details.
- GPT mode, steps, duration, checkpoint SHA-256, and evaluation JSON.
- Astra mode, duration, artifact metadata, and manifest path.
- BOT test names and CLI version.
- Python wheel name and SHA-256 when `--python-release` is set.
- A fixed boundary list that says what the proof does not claim.

The report is deterministic except for timestamps, durations, and model
artifacts. The SHA-256 sidecar covers the report itself.

## What still needs the full release workflow

`release.yml` builds the APK, IPA, desktop, Python, source, demo, and signed
manifest assets. `gpu-proof.yml` is a separate capability and reliability gate;
it does not replace the release matrix.

See [CLOUD_GPU.md](CLOUD_GPU.md) for the full model build and
[FULL_RELEASE.md](FULL_RELEASE.md) for the release workflow.
