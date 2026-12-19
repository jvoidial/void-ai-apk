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

Requests cannot carry a command string, a shell fragment, or a path that
escapes the workdir. Anything else returns `400`. The node is not a remote
shell and must not be made into one.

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

So the phone node is real, and its ceiling is 0.6B to 1.5B. That is enough to
produce a genuine fine-tune of the preview model, and it is not enough to
produce an 8B or 14B production checkpoint. `voidai own-model fit` answers this
per device.

## Boundaries

- A node runs jobs; it does not become a general command endpoint.
- Reports are job state and log tails, not proof of correctness.
- On-device training is limited by RAM and thermals, not by the protocol.
- Nothing here makes a phone faster than a GPU; it makes the phone reachable.
