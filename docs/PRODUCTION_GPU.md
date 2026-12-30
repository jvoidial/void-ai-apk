# Production builds from a phone

How to build real VOIDASI weights when the device in your hand is an OPPO Reno
13 Pro and the model needs a GPU.

## The one thing to internalise

A phone cannot train a production model. The Reno 13 Pro has a Dimensity 8350,
about 12 GB of shared RAM, no CUDA, and thermal limits measured in minutes. A
0.6B LoRA preview that takes an hour on a 4-core cloud CPU takes days on a phone
and will thermal-throttle long before it finishes.

What the phone *is* good at: driving a GPU somewhere else from the browser, and
running the finished model for inference through the app or the CLI. Treat the
phone as the client, never as the trainer.

The terminal is real, but it cannot turn a Dimensity 8350 into a T4. A terminal
command that prints "training" on the phone is either running a tiny CPU job or
sending a job to another machine. The honest phone production loop is:

```bash
# phone terminal: plan and dispatch
voidai build plan --base astra --gpu t4 --seq 768 --no-merge \
  --max-steps 300 --hub-model-id VOIDASI/voidasi-astra-adapter --out plan.json
voidai build dispatch --plan plan.json --endpoint https://GPU-NODE
```

The plan's `hub_model_id` uploads checkpoints. Publish the final adapter on the
node, or pull it from the Hub and publish from the phone. The GPU node can be
Kaggle, Colab, a rented card, or a desktop. The phone does
the planning, review, dispatch, and publication; the GPU does the matrix math.

## Pick a target by card size

Ask the pipeline instead of guessing:

```bash
voidai own-model fit --vram 16
voidai own-model fit --vram 24 --json
```

`fit` lists the registered bases that fit at 4-bit, largest first, with licence
and memory range. On a machine with a GPU it reads the card directly.

| Card | Recommended | Also fits |
| --- | --- | --- |
| none (CPU only) | `deepseek-r1-1.5b` or `qwen3-0.6b` preview | — |
| 8 GB (T4 small slice, 3060) | `deepseek-r1-7b` | 1.5B, 0.6B |
| 16 GB (T4, P100, 4060 Ti) | `deepseek-r1-14b` or `astra` (Qwen3-8B) | 7B and below |
| 24 GB (3090, 4090, A10G) | `deepseek-r1-32b` | 14B, 8B and below |
| 40 GB+ (A100) | `deepseek-r1-32b` at longer context | everything |

`astra` is the production default (Qwen3-8B, Apache-2.0). The `deepseek-r1-*`
entries are the MIT-licensed R1 distills on Qwen2.5 and are the closest thing to
"a DeepSeek model I can actually own".

## Where to get the GPU

| Option | Card | Cost | Good for |
| --- | --- | --- | --- |
| Kaggle notebooks | T4 x2 or P100 16 GB | free, ~30 h/week | 7B and 14B QLoRA; best free option |
| Colab free | T4 16 GB | free, short sessions | 7B QLoRA, smoke tests |
| Colab Pro | T4 / L4 / A100 | subscription | longer runs, fewer disconnects |
| RunPod, Vast.ai, Lambda | 4090, A10G, A100 | roughly $0.3-2 per hour | 32B, repeatable production runs |
| GitHub Actions | CPU only on free runners | free minutes | dataset build, dry runs, publish, release |
| Your phone (Termux) | none | free | 0.6B/1.5B smoke test only |

Prices move; check the provider before you launch. A 7B QLoRA run over a few
thousand examples is a couple of GPU-hours, so the free tiers cover it.

### GitHub Actions, honestly

Free GitHub-hosted runners have **no GPU**. Workflows in this repository build
datasets, render model cards, run dry-runs, and publish releases. They do not
train weights. To have GitHub "build production models" you need one of:

1. a **self-hosted runner** on a GPU box (register it, label it `gpu`, and the
   workflow picks it up), or
2. a workflow step that calls a GPU provider's API (RunPod, Vast, Modal, HF Jobs)
   and downloads the artifact afterwards.

Both are supported by the existing scripts; neither is free compute.

### Trigger a GitHub build from the phone

Two workflows already do the work, and both accept a `runner` label, so the
phone browser is enough to start a build:

| Workflow | Inputs | What it builds |
| --- | --- | --- |
| `Build VOIDAI Astra` | `base`, `epochs`, `data`, `upload_hf`, `hf_repo` | QLoRA fine-tune, merged 16-bit, optional Hub upload |
| `Build VOIDAI GPT` | `mode` (`tiny`…`1b`), `steps`, `data`, `upload_hf`, `hf_repo` | from-scratch research decoder |

`base` is free text, so the DeepSeek path needs no code change:

```
base: deepseek-ai/DeepSeek-R1-Distill-Qwen-14B
epochs: 2
upload_hf: true
hf_repo: yourname/voidasi-r1-14b
```

Register the GPU box once, then dispatch from the Actions tab:

```bash
mkdir actions-runner && cd actions-runner
curl -O -L https://github.com/actions/runner/releases/latest/download/actions-runner-linux-x64.tar.gz
tar xzf actions-runner-linux-x64.tar.gz
./config.sh --url https://github.com/jvoidial/void-ai-apk --token <RUNNER_TOKEN> --labels gpu
./run.sh
```

`RUNNER_TOKEN` comes from **Settings → Actions → Runners → New self-hosted
runner**. Set the `HF_TOKEN` repository secret once and `upload_hf` publishes
without further setup. Free GitHub-hosted runners will not run these jobs; the
`gpu` label has to point at hardware you control or rent.

## Run it on Kaggle or Colab

Paste these cells in order. Kaggle: enable **GPU T4 x2** in notebook settings.
Colab: **Runtime → Change runtime type → T4 GPU**.

```bash
!git clone https://github.com/jvoidial/void-ai-apk
%cd void-ai-apk
!python -m pip install -q -r training/requirements.txt
```

Build the dataset from the repository's own curriculum (no external data needed):

```bash
!bash scripts/rebuild_curriculum.sh
```

That script generates the curriculum facets, joins them with the committed
reviewed corpus, dedupes, and splits three ways. Add `--check` to compare the
result with the published dataset, or `--publish` to upload it. The older
hand-written chain below is kept only to show what the reviewed corpus replaced;
on its own it rebuilds a much smaller set than the one that is published.

```bash
!python training/build_dataset.py astra/data/seed_conversations.jsonl \
    --out-dir training/data/seed --facet identity --source owned_conversations \
    --license owned --consent --attest-no-closed-model-outputs
```

Check what the card can hold, then train the largest base that fits:

```bash
!PYTHONPATH=python-src python -m voidai.cli own-model fit --vram 16
!python training/train_qlora.py \
    --base-model deepseek-ai/DeepSeek-R1-Distill-Qwen-14B \
    --train training/data/v2/train.jsonl \
    --val training/data/v2/val.jsonl \
    --output dist/voidai-r1-14b \
    --epochs 2 --max-seq-length 2048 --batch-size 1 --grad-accum 8 \
    --learning-rate 2e-4 --rank 16 --alpha 32 --merge
```

On a 16 GB T4, start at `--max-seq-length 1024` and raise it only if memory
allows. If you hit an OOM, drop to `deepseek-r1-7b` rather than fighting it.

Publish to the Hub:

```bash
import os
os.environ["HF_TOKEN"] = "hf_..."   # or use Kaggle/Colab secrets
!python scripts/hf_publish.py --model-dir dist/voidai-r1-14b-merged --repo-id YOURNAME/voidasi-r1-14b --public
```

Training writes the adapter to `dist/voidai-r1-14b` and the merged 16-bit
weights to `dist/voidai-r1-14b-merged`. Publish the merged directory; upload the
adapter as a second repo if you want the smaller download.

## Drive a GPU node from the phone

There are two ways to reach a GPU. The GitHub workflow above is one. The other is
a compute node: a small HTTP service on the GPU box that the phone, or an agent,
can queue jobs on.

```bash
# on the GPU box
export VOIDAI_NODE_TOKEN=$(python -c 'import secrets;print(secrets.token_urlsafe(24))')
python scripts/compute_node.py --host 0.0.0.0 --port 8765

# on the phone
voidai build plan --base deepseek-r1-14b --gpu rtx4090 --out plan.json
voidai build dispatch --plan plan.json --endpoint http://GPU_BOX:8765
voidai node manifest --endpoint http://GPU_BOX:8765 --id JOBID
voidai build publish --model-dir dist/voidai-deepseek-r1-14b-merged \
  --repo-id jvoidial/voidasi-r1-14b --public
```

The plan states the cost before anything runs: a 14B QLoRA over 274 examples at
2048 tokens is about 0.66 GPU-hours, roughly $0.22-0.49 on an RTX 4090. The
manifest that comes back lists every artifact with a SHA-256, so what you publish
is verifiable. The protocol is in [COMPUTE_NODE.md](COMPUTE_NODE.md).

## Serving what you built

On the GPU box, vLLM is the fastest path:

```bash
voidai own-model serve --model-path dist/voidai-r1-14b-merged --run
```

On the phone, you do not serve a 14B model. Use the on-device path in
`docs/OWN_MODEL.md`: a quantised 0.6B to 1.5B GGUF through llama.cpp or
LiteRT-LM, which is what the app's native bridge loads.

## About "producing DeepSeek's models"

DeepSeek-V3 and DeepSeek-R1 are 671B-parameter mixture-of-experts models trained
on thousands of GPUs over months. No individual and no phone reproduces that
pretraining run. What is reproducible:

- **DeepSeek-R1 distills** (1.5B, 7B, 14B, 32B) are MIT-licensed, published on
  the Hub, and fine-tune on one consumer GPU. They carry a useful share of R1's
  reasoning behaviour.
- **DeepSeek-R1** itself is MIT-licensed but 671B; serving it needs a multi-GPU
  host, and fine-tuning it is out of reach for a single card.
- **DeepSeek-V2-Lite** is under the DeepSeek model licence, not MIT, so it is
  deliberately not registered as a default base.

Owning a 7B or 14B R1 distill, fine-tuned on your own curriculum and served from
your own endpoint, is the realistic version of "my own DeepSeek-class model". The
671B checkpoints are a different product category with a different budget.

## Boundaries

- No run in this repository has produced a 671B model, and none claims to.
- Memory floors in `voidai own-model fit` are 4-bit QLoRA estimates, not
  guarantees; sequence length, batch size, and optimiser state move the real
  number.
- Free-tier GPUs are shared and preemptible. Save checkpoints and expect to
  resume.
