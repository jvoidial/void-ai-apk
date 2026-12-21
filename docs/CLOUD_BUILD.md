# Cloud build client

The terminal edition is a cloud client. It does not carry an Android SDK,
Xcode, CUDA, or a model runtime. It asks the Worker to dispatch a GitHub Actions
workflow. The runner does the build.

```text
terminal/app
  -> Cloudflare Worker /cloud/build
  -> GitHub Actions runner (Ubuntu, macOS, Windows)
  -> artifact / release asset
```

Supabase carries identity, memory, and conversation state. Hugging Face carries
the model weights, adapter, and the CPU Space preview. Cloudflare carries the
routing layer. GitHub carries the build runner.

This is an ephemeral CI runner, not a persistent virtual machine. Nothing keeps
a shell open between jobs, and the client never gets root or a device shell.

## Local compute

The client uses zero local CPU and zero local GPU for builds and model work.
The phone renders the terminal UI and sends requests. The runner and the model
Space do the work.

A build request does not make the phone a build server. It only queues a job.

## One-time Worker setup

Create a fine-grained GitHub token with:

- Repository access: `jvoidial/void-ai-apk`
- `Actions: Read and write`
- No `Contents: Write`
- No `Workflows: Write`

Set the Worker secrets:

```bash
cd cloudflare-worker
npx wrangler secret put GITHUB_DISPATCH_TOKEN
npx wrangler secret put GITHUB_DISPATCH_REPO
npx wrangler deploy
```

`GITHUB_DISPATCH_REPO` is `jvoidial/void-ai-apk`.

GitHub is also the primary app identity. Sign in with GitHub once to link
Supabase memory and cloud dispatch. Hugging Face and All Hands use separate
service keys:

```bash
npx wrangler secret put HF_TOKEN
npx wrangler secret put OPENHANDS_CLOUD_API_KEY
```

The OMP console shows the link matrix with `connect` and verifies keys with
`connect verify`. See [CONNECTIONS.md](CONNECTIONS.md). No token is returned to
the client.

Model builds are off by default. On an owner-controlled deployment, add:

```toml
[vars]
CLOUD_MODEL_BUILD = "1"
CLOUD_MODEL_HF_REPO = "VOIDASI/voidasi-astra-8b"
CLOUD_MODEL_RUNNER = "gpu"
CLOUD_MODEL_BASE = "Qwen/Qwen3-8B"
```

Do not enable these on the public Worker. A public gate key must not be able to
start GPU training.

Deploy the updated Worker, then open the terminal:

```text
cloud
cloud status
build android
build ios
build space
build model
```

`build android` dispatches `build.yml`. `build ios` dispatches
`ios-unsigned.yml`. `build space` dispatches `deploy-hf-space.yml`.
`build model` dispatches `build-astra.yml` only when the model build is
owner-enabled. It uses a self-hosted CUDA runner and can take hours.

## Routes

| Method | Route | Purpose |
|---|---|---|
| GET | `/connections/status` | GitHub, Hugging Face, All Hands, Cloudflare, Supabase, and own-model link state |
| POST | `/connections/link` | store a user's HF or All Hands account name |
| POST | `/connections/probe` | identity check for a configured service key |
| GET | `/cloud/status` | targets, latest runs, own-model and model-build state |
| POST | `/cloud/build` | dispatch one allow-listed workflow on `main` |

`POST /cloud/build` requires `X-VOID-KEY` and accepts one of four targets:
`android`, `ios`, `space`, or `model`. The `model` target also requires
`CLOUD_MODEL_BUILD=1` and a non-empty `CLOUD_MODEL_HF_REPO`. It never accepts an
arbitrary workflow, repository, or ref.

## Security boundary

- The GitHub token stays in the Worker secret store. It is never in the app,
  the terminal, localStorage, or the response body.
- The public gate key can queue only the four allow-listed workflows. It cannot
  tag, publish a release, change repository settings, or read repository
  contents. The model target is owner-gated on top of that.
- The dispatch is fixed to `main` so a branch cannot swap the workflow file.
- Release authority stays with `release.yml` on a tag. The terminal can show the
  ship checklist, but it cannot publish a release.
- The Worker rate limit still applies.

`phreak` / `weightphreak` in the terminal prints the separate
[weight-phreaking audit](WEIGHT_PHREAKING.md). It is not a model build.

## Limits

- GitHub-hosted minutes and concurrency apply. Private repositories consume
  included minutes; macOS runners consume at a higher multiplier.
- iOS builds need the Intel macOS runner configured in `ios-unsigned.yml`.
- Hugging Face CPU Spaces are for the 0.6B preview. Docker/Gradio Spaces require
  PRO on `cpu-basic`. The 8B production model needs a CUDA endpoint or a paid
  inference service; see [PRODUCTION_8B.md](PRODUCTION_8B.md).
- The cloud client is not 24/7, not a hosted desktop, and not a general-purpose
  VM. Jobs end when the workflow ends.
