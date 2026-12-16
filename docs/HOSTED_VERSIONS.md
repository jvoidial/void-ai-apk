# Hosted versions

The same two Workers serve every VOIDAI surface:

| Surface | Endpoint | Entry point |
|---|---|---|
| Android APK | `void-ai-proxy` | WebView app and BOT shell |
| iOS IPA | `void-ai-proxy` | WebView app and BOT shell |
| Desktop | `void-ai-proxy` | `voidai-desktop` |
| Terminal | `void-ai-proxy` | `voidai` / `voidai-bot` |
| Hosted GPT | `voidai-gpt` | OpenAI-compatible `/v1/chat/completions` |
| Python SDK | either Worker | `VoidAIClient` |

## Live endpoints

```text
https://void-ai-proxy.jacoboliverrevellangel.workers.dev
https://voidai-gpt.jacoboliverrevellangel.workers.dev
```

The Astra Worker exposes:

```text
GET  /health
GET  /v1/models
POST /v1/chat/completions
POST /voidai-gpt
GET  /capabilities
```

The main Worker exposes the app and BOT routes, memory, research, image,
vision, and the PHB symbolic routes.

## Verify every version

```bash
python3 scripts/verify_hosted_versions.py
python3 scripts/verify_hosted_versions.py --chat
python3 scripts/verify_hosted_versions.py --json
```

The check is read-only unless `--chat` is passed. It tests both Worker health
routes, the Astra model list, the Hugging Face `VOIDASI` profile, the CLI, the
BOT CLI, the desktop diagnostic, and the presence of the Android, iOS, desktop,
and terminal source trees. `--chat` also sends one live prompt to each Worker
using the public app gate key already shipped in the Android WebView asset.
Missing build artifacts are warnings because a source checkout does not contain
release binaries.

The Hugging Face line reports the public repository counts. The profile now
publishes two models, two datasets, and the system Space
<https://huggingface.co/spaces/VOIDASI/voidasi-system>. A zero count would not
mean the account is empty: private repositories are invisible without a token.
See [HUGGING_FACE.md](HUGGING_FACE.md) for the token check.

## Wire each version

### Terminal and BOT

```bash
voidai auth login \
  --worker-url https://void-ai-proxy.jacoboliverrevellangel.workers.dev \
  --gate-key "$VOIDAI_WORKER_KEY"

voidai health
voidai-bot
```

### Desktop

```bash
voidai auth login \
  --worker-url https://void-ai-proxy.jacoboliverrevellangel.workers.dev \
  --gate-key "$VOIDAI_WORKER_KEY"

voidai-desktop --show
voidai-desktop --check
```

### Hosted GPT / SDK

```bash
export VOIDAI_ASTRA_URL=https://voidai-gpt.jacoboliverrevellangel.workers.dev
export VOIDAI_ASTRA_KEY="$VOIDAI_KEY"

voidai astra chat "Who are you?"
```

Or use the OpenAI-compatible route:

```bash
curl -s https://voidai-gpt.jacoboliverrevellangel.workers.dev/v1/chat/completions \
  -H "Authorization: Bearer $VOIDAI_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Who are you?"}],"max_tokens":120}'
```

### Android and iOS

The mobile WebView clients use the main Worker. They do not bundle provider
keys or the gate key. Build them from the repository:

```bash
# Android, on a machine with the Android SDK
cd android-app
./gradlew assembleDebug

# iOS, on macOS with XcodeGen and Xcode
cd ios-app
./build-unsigned-ipa.sh
```

Release workflows build the APK, unsigned IPA, desktop archives, and terminal
archives. A source checkout does not contain those binaries.

## Deploy the Workers

Deployment needs an authenticated Wrangler session or a
`CLOUDFLARE_API_TOKEN` plus `CLOUDFLARE_ACCOUNT_ID`:

```bash
cd cloudflare-worker
npx wrangler deploy --config wrangler.gpt.toml
npx wrangler deploy
```

The existing hosted endpoints were live when this page was written:

- main Worker version `3.8.43`
- Astra Worker version `1.2.0`

The hosted Astra model is `gpt-oss-20b` with the VOIDASI prompt. It is not a
custom full-weight checkpoint. Custom weights require the QLoRA path in
[OWN_MODEL.md](OWN_MODEL.md) and `OWN_MODEL_URL`.

## Boundary

All versions share the same non-sentience boundary. The symbolic layers are
control, diagnostic, and visualization constructs, not consciousness or
physical measurement. No version should claim AGI.
