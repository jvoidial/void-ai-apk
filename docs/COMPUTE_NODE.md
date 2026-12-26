# Compute node protocol

A compute node is any device that serves four HTTP endpoints and runs a fixed
set of jobs. The reference implementation is `python-src/voidai/node_server.py`
with `scripts/compute_node.py` as its launcher; the client is
`python-src/voidai/node.py` and the CLI surface is `voidai node`.

The point is that the phone becomes addressable. An Android or iOS build that
implements this contract, plus a tunnel or a LAN address, can be driven by the
CLI and by an agent exactly like a GPU box. Nothing about the trainer changes.

## Why a protocol instead of a bespoke app

One contract means the phone, a laptop, and a rented GPU all answer the same
calls. The CLI does not care whether `train-cpu` lands on a Dimensity 8350 or an
A100; the node reports what it can do and the caller decides.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | device facts, whether a job is running, allowed kinds |
| `POST` | `/jobs` | queue a job, returns `202` with an id |
| `GET` | `/jobs` | list known jobs without logs |
| `GET` | `/jobs/{id}` | one job, with a log tail |
| `GET` | `/jobs/{id}/log` | log tail only |
| `GET` | `/jobs/{id}/manifest` | artifact manifest for a finished `build` |

`/health`:

```json
{
  "ok": true,
  "node": "voidai",
  "torch": true,
  "cuda": false,
  "cores": 8,
  "busy": false,
  "kinds": ["selftest", "train-cpu"]
}
```

`POST /jobs`:

```json
{"kind": "train-cpu", "params": {"steps": 40, "seq": 512, "output": "dist/node-run"}}
```

A job report:

```json
{
  "id": "9f2c1a7b3d4e",
  "kind": "train-cpu",
  "state": "running",
  "returncode": null,
  "log_tail": "..."
}
```

States are `running`, `done`, and `failed`. Only one job runs at a time; a
second submit gets `409`.

## Job kinds

| Kind | Params | Bounds |
| --- | --- | --- |
| `selftest` | none | runs `voidai own-model fit --json` |
| `train-cpu` | `steps`, `seq`, `train`, `val`, `output` | steps 1-5000, seq 128-2048, paths inside the node workdir |
| `build` | `base`, `epochs`, `seq`, `batch_size`, `grad_accum`, `merge`, `max_steps`, `save_steps`, `eval_steps`, `hub_model_id`, `train`, `val`, `output`, `dry_run` | base from the own-model registry, epochs 0.1-5, seq 128-8192 |

Requests cannot carry a command string, a shell fragment, or a path that
escapes the workdir. Anything else returns `400`. The node is not a remote
shell and must not be made into one.

## Full production builds from a phone

A phone cannot compute 14B weights, but it does not have to: it plans the build,
dispatches it to a node that has the GPU, and publishes the merged result. The
node is the same service either way, so the phone drives an RTX 4090 exactly the
way it drives itself.

```bash
voidai build plan --base deepseek-r1-14b --gpu rtx4090 \
  --repo-id jvoidial/voidasi-r1-14b --out plan.json

voidai build dispatch --plan plan.json --endpoint https://node.example.com

voidai build publish --model-dir dist/voidai-deepseek-r1-14b-merged \
  --repo-id jvoidial/voidasi-r1-14b --public
```

The plan is plain JSON and is exactly the job the node accepts, so it can be
stored, reviewed, or sent from the app without translation:

```json
{
  "base": "deepseek-r1-14b",
  "base_model": "deepseek-ai/DeepSeek-R1-Distill-Qwen-14B",
  "license": "MIT",
  "gpu": {"id": "rtx4090", "vram_gb": 24},
  "fits": true,
  "train_examples": 274,
  "tokens_b": 0.0011,
  "gpu_hours": 0.66,
  "cost_low": 0.22,
  "cost_high": 0.49,
  "job": {"kind": "build", "params": {"base": "deepseek-r1-14b", "epochs": 2.0, "seq": 2048, "output": "dist/voidai-deepseek-r1-14b"}},
  "artifacts": ["dist/voidai-deepseek-r1-14b/adapter", "dist/voidai-deepseek-r1-14b-merged", "manifest.json"]
}
```

A finished build returns a manifest: every file under the adapter and merged
directories with its size and SHA-256, plus the base model id and licence. That
is what makes the result shareable — the recipient can verify what they
downloaded instead of trusting the uploader.

A 16 GB T4 cannot merge 8B weights in 16-bit. Plan an adapter-only build:

```bash
voidai build plan --base astra --gpu t4 --seq 768 --no-merge \
  --max-steps 300 --save-steps 25 --eval-steps 50 \
  --hub-model-id VOIDASI/voidasi-astra-adapter --out plan.json
```

The node passes `--merge` only when the plan says `merge: true`. With
`hub_model_id` set, the trainer uploads every checkpoint; a dead Kaggle or
Colab session can resume from the Hub.

```bash
voidai node manifest --endpoint URL --id JOBID
```

The economics are the point: a 14B QLoRA over 274 examples at 2048 tokens is
about 0.66 GPU-hours, which is well under a dollar on a rented card. The phone
is a good place to decide that and a bad place to execute it.

## Auth

Every request carries `Authorization: Bearer <token>` when the node was started
with a token. `scripts/compute_node.py` refuses to start without one unless you
pass `--allow-anonymous` on a loopback bind, and it refuses to bind a public
address without a token at all.

Keep the bind on `127.0.0.1` and put a tunnel in front when you need remote
access. A public, tokenless node is someone else's free compute.

## Run a node on the phone

Termux, one time:

```bash
pkg install python git
git clone https://github.com/jvoidial/void-ai-apk
cd void-ai-apk
python -m pip install --upgrade pip
```

Run the node:

```bash
export VOIDAI_NODE_TOKEN="$(python -c 'import secrets;print(secrets.token_urlsafe(24))')"
python scripts/compute_node.py --port 8765
```

From the same device, or from a laptop on the same network:

```bash
voidai node probe --endpoint http://127.0.0.1:8765
voidai node submit --endpoint http://127.0.0.1:8765 --kind selftest --wait
voidai node submit --endpoint http://127.0.0.1:8765 --kind train-cpu --steps 40 --seq 512 --wait
```

Remote access through a tunnel:

```bash
pkg install cloudflared
cloudflared tunnel --url http://127.0.0.1:8765
```

The printed `https://…trycloudflare.com` URL is the endpoint. Put an access
policy on it; a quick tunnel is public.

## Phone browser to a free Kaggle GPU

The phone is the control plane. A Kaggle notebook is the GPU node:

```python
# Kaggle notebook, T4 x2
!git clone https://github.com/jvoidial/void-ai-apk
%cd void-ai-apk
!python -m pip install -q -r training/requirements.txt

import os, secrets
os.environ["VOIDAI_NODE_TOKEN"] = secrets.token_urlsafe(24)
os.environ["HF_TOKEN"] = "..."  # use Kaggle Secrets; never commit it
!nohup python scripts/compute_node.py --port 8765 > /kaggle/working/node.log 2>&1 &

# public tunnel for the phone; the node still requires the bearer token
!wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -O cloudflared
!chmod +x cloudflared
!nohup ./cloudflared tunnel --url http://127.0.0.1:8765 > /kaggle/working/tunnel.log 2>&1 &
!grep -o 'https://[^ ]*trycloudflare.com' /kaggle/working/tunnel.log | head -1
```

On the phone:

```bash
export VOIDAI_NODE_TOKEN="the same token"
voidai node probe --endpoint https://YOUR-TUNNEL.trycloudflare.com
voidai build plan --base astra --gpu t4 --seq 768 --no-merge \
  --max-steps 300 --hub-model-id VOIDASI/voidasi-astra-adapter --out plan.json
voidai build dispatch --plan plan.json --endpoint https://YOUR-TUNNEL.trycloudflare.com
```

The plan's `hub_model_id` uploads checkpoints during training. Publish the final
adapter from the node (or from the phone after pulling the adapter from the Hub):

```bash
# on the node, where the artifact exists
voidai build publish --model-dir dist/voidai-astra \
  --repo-id VOIDASI/voidasi-astra-adapter
```

Kaggle sessions are capped at 12 hours. The checkpoint upload is what makes the
run survive the cap. Do not expose a tokenless node; a quick tunnel is public.

## Cloud GPU VM

A cloud GPU VM is the practical answer to "run the 8B build from the phone".
The phone runs the terminal and the CLI; the VM runs the trainer. Virtualisation
does not add compute to the phone, but it does put a real GPU behind it.

On any Ubuntu GPU VM with a CUDA image:

```bash
git clone https://github.com/jvoidial/void-ai-apk
cd void-ai-apk
export VOIDAI_NODE_TOKEN="$(python3 -c 'import secrets;print(secrets.token_urlsafe(24))')"
export HF_TOKEN="..."  # provider secret, never committed
bash scripts/cloud_gpu_bootstrap.sh
```

In a second shell on the VM, expose the loopback node:

```bash
cloudflared tunnel --url http://127.0.0.1:8765
```

On the phone, use the printed `https://...trycloudflare.com` endpoint and the
same token:

```bash
export VOIDAI_NODE_TOKEN="the same token"
voidai node probe --endpoint https://YOUR-TUNNEL.trycloudflare.com
voidai build plan --base astra --gpu rtx4090 --dataset training/data/v2 --out plan.json
voidai build dispatch --plan plan.json --endpoint https://YOUR-TUNNEL.trycloudflare.com
```

VRAM guidance:

| Card | 8B QLoRA | Merge 8B 16-bit | Notes |
| --- | --- | --- | --- |
| T4 16 GB | adapter-only | no | `--no-merge --seq 768 --max-steps 300` |
| RTX 4090 24 GB | yes | tight | close other processes; watch peak RAM |
| L40S / A6000 48 GB | yes | yes | comfortable production lane |
| A100 80 GB | yes | yes | fastest, highest cost |

A CPU-only virtual machine is not a GPU node. `nvidia-smi` must work and the
VM image must include the NVIDIA driver; otherwise the bootstrap script refuses
to start.

## Native APK or IPA

The contract is small enough to implement natively: a foreground service that
binds a socket and answers the five calls, backed by either

- the same Python trainer under a bundled interpreter, or
- a native runtime (MediaPipe/LiteRT, llama.cpp, MLX) for inference and LoRA,
  with the job report wired to its progress.

Android specifics that matter more than the protocol: use a foreground service
so the process survives screen-off, hold a partial wake lock, keep the device
charging, and expect thermal throttling after 10-20 minutes of sustained work.

## What actually fits on a phone

| Base | Params | Fits in 12 GB shared RAM | Notes |
| --- | --- | --- | --- |
| `qwen3-0.6b` | 0.6B | yes | the practical on-device training target |
| `deepseek-r1-1.5b` | 1.5B | yes, tight at 4-bit | hours per short run |
| `deepseek-r1-7b` | 7B | no | needs a GPU or a laptop with 16 GB |
| `deepseek-r1-14b` | 14B | no | GPU |

The `build` kind inherits the same limit: dispatching `deepseek-r1-14b` at a
phone node will not work, and the plan says so before you send it (`fits: false`
when the card is too small).

So the phone node is real, and its ceiling is 0.6B to 1.5B. That is enough to
produce a genuine fine-tune of the preview model, and it is not enough to
produce an 8B or 14B production checkpoint. `voidai own-model fit` answers this
per device.

## Boundaries

- A node runs jobs; it does not become a general command endpoint.
- Reports are job state and log tails, not proof of correctness.
- On-device training is limited by RAM and thermals, not by the protocol.
- Nothing here makes a phone faster than a GPU; it makes the phone reachable.
