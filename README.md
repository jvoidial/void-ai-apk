<p align="center"><img src="assets/voidai-logo.png" alt="VOID AI" width="240"></p>

<h1 align="center">VOIDAI</h1>

Android app, unsigned iOS clone, desktop tray client, and VOIDAI BOT terminal CLI with GitHub sign-in, Supabase storage, and AI chat via Cloudflare Workers + Groq.

## Download

- **VOIDAI APK** — [latest release](https://github.com/jvoidial/void-ai-apk/releases/latest), download `VOID-AI-Odyssey-1.8.46-release.apk`
- **VOIDAI iOS IPA (unsigned)** — [latest release](https://github.com/jvoidial/void-ai-apk/releases/latest), download `VOID-AI-Odyssey-1.8.46-unsigned.ipa`
- **VOIDAI BOT APK (separate package)** — download `VOID-AI-BOT-1.8.46-release.apk`, package `com.voidai.bot`
- **VOIDAI BOT iOS IPA (unsigned, separate package)** — download `VOID-AI-BOT-1.8.46-unsigned.ipa`, bundle `com.voidai.bot`
- **VOIDAI Desktop (Windows/Linux/macOS)** — tray client archives attached to this release
- **VOIDAI BOT Desktop (Windows/Linux/macOS, separate package)** — `VOIDAI-BOT-Desktop-*` archives attached to this release
- **VOIDAI BOT CLI** — install from source with `pip install -e .`, then run `voidai-bot` or `voidai bot`; see [docs/BOT.md](docs/BOT.md)
- **Build artifacts** — [Build APK](https://github.com/jvoidial/void-ai-apk/actions/workflows/build.yml), [iOS IPA](https://github.com/jvoidial/void-ai-apk/actions/workflows/ios-unsigned.yml), and [Desktop](https://github.com/jvoidial/void-ai-apk/actions/workflows/desktop.yml) workflows
- **Source** — [Download ZIP](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.46/VOID-AI-Odyssey-1.8.46-source.zip)

The Android APKs are signed with the project release key and install with
`adb install` or a normal sideload. The iOS IPAs remain unsigned and need
AltStore, Sideloadly, or your own certificate.

## Features

- Chat, code, math, reasoning — GPT-OSS 120B via Groq with OpenRouter/Gemini fallbacks
- Live weather anywhere on Earth — Open-Meteo (keyless)
- Live facts — Wikipedia summary API
- Worldwide location resolver — coords, UK postcodes, US zips, landmarks, cities
- Consensus reasoning — two models in parallel, adjudication on disagreement
- Time & units — timezone clock, C-F, km-mi, kg-lb, m-ft
- Image vision — attach a photo, downscaled on-device, analyzed through a Groq → OpenRouter → Gemini → Workers AI fallback chain
- Image Maker tab — prompt, FLUX/TURBO/KONTEXT model, size, seed, preview, copy prompt, and download
- Astra media layer — gallery photo vision, optional voice input, and spoken replies
- Voice output — natural/neural female English voices preferred, robotic and novelty voices penalized, plus a voice picker and speed control
- Optional Whisper listening — record a clip and send it to a local Whisper service (see `local-media/README.md`)
- Eleven modes — fast, deep, research, companion, ultra, coder, mini, github, predict, protein, builder/simulator
- Conversation history — saved chats, search, switch, delete, share/export Markdown, retry the last turn, restore after reload, clear, and per-turn persistence including errors and tool commands
- Windows/Linux/macOS tray client — native popup chat, global hotkey, all modes, and the VOIDAI BOT chat toggle
- Standalone VOIDAI BOT packages — separate APK, unsigned IPA, and desktop apps that start in BOT mode with the same Worker, Supabase, and PHB configuration
- Synchronized feature list — type `/features` in the app, desktop, or CLI; see [docs/FEATURES.md](docs/FEATURES.md) for the VOIDAI/BOT/Grok-style matrix
- VOIDAI BOT CLI — `voidai-bot` / `voidai bot` with all 11 modes, web research, image generation, vision, safe file attachments, sessions, Markdown export/share, local TTS, and local Whisper dictation
- Builder/Simulator tab — editable Three.js code, live sandboxed preview, AI BUILD, object physics, COPY/DOWNLOAD, 3D/4D/5D scenes, and a linked N-D simulation workbench
- BOT OPS — multi-teammate roster, task queue, scheduled routines, reusable skills, approval queue, connector status, and an optional HTTPS runner (`/botops`)
- PHB layers — coherence, reflex, working, circuit, intent, narrative; they shape pacing and focus qualitatively
- On-request internals — ask Alice for thresholds, voxel energies, coherence persistence, temporal resonance, detrium-style decay, powers, abilities, or features; normal chat stays free of unsolicited telemetry
- Alice continuity persona — warm human voice and cross-turn continuity, explicit preferences, wins, open loops, and optional push-to-talk voice input
- PHB God-Code Vortex — sandboxed symbolic geometry engine (`/vortex`, `/godcode`, `/codex`) with coherence, codex sequence, portal, veil, energy, and evolution; no network, shell, or file access in the port
- Sign-in — GitHub OAuth via Supabase (Android + iOS)
- Storage — per-user files, RLS-isolated
- Cost: **$0**

### Astra photo and voice

Tap **PHOTO** to choose a still image from the gallery. Type a question and send
it, or tap **VOICE** to toggle voice input: VOIDAI transcribes your speech, sends
the turn, and speaks the answer. **MIC** dictates into the composer, **READ**
speaks the last reply, and **TOOLS** opens the mode, routing, PHB, and capability
panel.

There is no live camera, live video, or screen share. Photos come from the
gallery only.

The same tools are available as commands:

    /live  /astra  /photo  /camera  /look PROMPT  /voice  /read  /tools
    /builder  /images  /image PROMPT  /mode  /mode deep  /help  /sync  /recap
    /vortex  /godcode  /codex

Android asks for microphone permission for voice and never requests camera
permission. iOS uses the photo-library, microphone, and speech-recognition usage
descriptions in `Info.plist`; live video is rejected.

### Secrets

Provider keys (Groq, OpenRouter, Gemini, Supabase service role) stay in the
Cloudflare Worker environment. The app only carries the Worker access gate and
the Supabase publishable/anon key that sign-in needs. The Android build no
longer embeds Groq, OpenAI, or OpenRouter keys. No key is shown in the UI, chat,
or capability panel. Never put a provider key in the WebView, a bundle, a
screenshot, or a commit. Run the tracked-file guard before releasing:

    python3 scripts/check_secrets.py

Provider-error messages are redacted before they reach clients or logs, so a
failed request cannot echo a key embedded in a provider URL.

## CLI (GPT, PHB basis)

The Python CLI runs on a bare Python 3.9+ install. It keeps the original
one-shot and REPL chat interface and adds grouped project, Worker, and build
commands.

    pip install -e .
    voidai auth login --worker-url https://your-worker.workers.dev --gate-key "$VOIDAI_WORKER_KEY"
    voidai health
    voidai chat "explain quicksort"
    voidai bot "summarize today's AI news"
    voidai doctor

Command groups:

    voidai init my-client          # scaffold a client project
    voidai info --json             # package, config, modes
    voidai config show             # redacted user config
    voidai auth status             # credential state, never secrets
    voidai gen mode                # list the 11 PHB modes
    voidai capabilities            # Worker capabilities
    voidai conversations list      # archived conversations
    voidai quantum bell            # local statevector circuit
    voidai quantum maxcut          # QAOA Max-Cut demo
    voidai quantum bb84 --eve      # BB84 key-exchange simulation
    voidai pqc status              # optional ML-DSA / ML-KEM tooling
    voidai deploy worker --dry-run # show the exact deploy command
    voidai serve                   # local HTTP server

The legacy forms still work:

    PYTHONPATH=python-src python3 -m voidai "explain quicksort"
    PYTHONPATH=python-src python3 -m voidai --user alice --mode deep
    PYTHONPATH=python-src python3 -m voidai --print-system

Modes: `fast`, `deep`, `research`, `companion`, `ultra`, `coder`, `mini`,
`github`, `predict`, `protein`, `builder` (displayed as builder/simulator). Each mode sets a circuit emphasis, and the PHB
layers update after each turn through a short behavioral reflection pass.

Prediction commands:
- `@future` forecasts the default AI/AGI/robotics/biotech/energy/quantum outlook.
- `@predict TOPIC` focuses the forecast on one technology or market.
- `@vortex`, `@godcode`, or `@codex` prints the symbolic God-Code Vortex packet.
- `@quantum` runs the local statevector simulator; `@qkd` runs BB84; `@mind`
  shows the five-axis PHB mind state.
- `--mode predict "..."` uses the same forecast rules in one-shot or REPL mode.

Forecasts are explicitly speculative: they use horizons, scenarios, leading
indicators, falsifiers, and confidence labels, and the prompt forbids invented
citations or exact dates.

Environment:

| Variable | Purpose |
|---|---|
| `OPENAI_API_KEY` (or `VOIDAI_GPT_KEY`) | model key |
| `OPENAI_BASE_URL` | any OpenAI-compatible endpoint (default `https://api.openai.com/v1`; localhost endpoints work without a key) |
| `OPENAI_MODEL` | model name (default `gpt-4o-mini`) |
| `VOIDAI_USER` | default user id (default: OS user) |
| `VOIDAI_MODE` | default answer mode (default `fast`) |
| `VOIDAI_HOME` | data directory (default `~/.local/share/voidai`) |
| `VOIDAI_CONFIG` | CLI/SDK config path (default `~/.config/voidai/config.json`) |
| `VOIDAI_SERVER_TOKEN` | optional bearer token required by the HTTP server |
| `VOIDAI_HOST` / `VOIDAI_PORT` | server bind address (default `127.0.0.1:3000`) |
| `VOIDAI_WORKER_URL` | optional Worker URL for `voidai --worker-url` |
| `VOIDAI_WORKER_KEY` | Worker `X-VOID-KEY` |
| `VOIDAI_SUPABASE_TOKEN` | optional Supabase access token for Worker memory |

Each user gets separate memory, history and PHB state under
`$VOIDAI_HOME/users/<id>/`. Local commands (`@help`, `@state`, `@memory`, `@map`,
`@sync`, `@recap`) work without a key.

The same package is an SDK with resource namespaces:

```python
from voidai import VoidAIClient

client = VoidAIClient.from_config()
print(client.chat("hello").text)
if client.protocol == "worker":
    print(client.worker.capabilities()["tools"])
    print(client.conversations.list())
```

`voidai models` lists the eleven PHB modes, the `flux`/`turbo`/`kontext`
image models, and the Worker routing names.

See [docs/SDK.md](docs/SDK.md) for the Worker protocol and Supabase memory,
[docs/CLI.md](docs/CLI.md) for the full command reference, and
[docs/ASTRA.md](docs/ASTRA.md) for Astra CLI/SDK/API use and Hugging Face
full-weight hosting. The automated from-scratch GPT build is documented in
[docs/VOIDAI_GPT_BUILD.md](docs/VOIDAI_GPT_BUILD.md). The one-command full
release, including GPT and Astra weights on a CUDA runner, is documented in
[docs/FULL_RELEASE.md](docs/FULL_RELEASE.md). Cloud GPU and CPU simulation
commands are in [docs/CLOUD_GPU.md](docs/CLOUD_GPU.md). The desktop client is
documented in [desktop/README.md](desktop/README.md). The local Quantum Lab,
BB84 simulation, PHB mind state, and optional ML-DSA-65 / ML-KEM-768 tooling are
documented in [docs/QUANTUM.md](docs/QUANTUM.md). Hybrid post-quantum TLS and
release-manifest signing are documented in [docs/PQC.md](docs/PQC.md). The next
desktop/bot release and its security gates are specified in
[docs/DESKTOP_BOT_RELEASE.md](docs/DESKTOP_BOT_RELEASE.md).

HTTP server (standard library, CORS enabled):

    PYTHONPATH=python-src python3 -m voidai.server
    # GET /health, GET /api/agents, GET /api/memory?user=ID, GET /api/history?user=ID
    # POST /api/chat {"message": "...", "user_id": "alice", "history": [...]}
    # The chat response returns the updated history when history was supplied.

Run the tests:

    python3 -m unittest discover -s tests -v

## VOIDAI BOT CLI

`voidai-bot` is the terminal client for VOIDAI BOT. It has all 11 modes, live
research with sources, image generation, vision, text/image attachments,
sessions, Markdown export/share, clipboard copy, local TTS, local Whisper
dictation, and the Nora human-touch layer with `/nora` check-ins and local
continuity. It refuses credential files, redacts known secrets, and stores no
Worker or provider keys.

```sh
python3 -m pip install -e .
voidai auth login --worker-url https://void-ai-proxy.jacoboliverrevellangel.workers.dev --gate-key "$VOIDAI_WORKER_KEY"
voidai-bot
# or: voidai bot
```

See [docs/BOT.md](docs/BOT.md) for commands, attachments, sessions, voice, and
security limits.

## VOIDAI Desktop

`voidai-desktop` is a Windows/Linux/macOS tray client that reuses the same
Worker and PHB modes as the mobile apps. It defaults to the same Worker endpoint
as the APK and IPA; add the gate key in Settings or with `voidai auth login`. It lives in the tray, opens with
`Ctrl+Shift+Space` (`Cmd+Shift+Space` on macOS), and has a `VOIDAI BOT` toggle
for Grok-like conversation, with optional research sources.

```sh
python3 -m pip install -e '.[desktop]'
voidai auth login --worker-url https://void-ai-proxy.jacoboliverrevellangel.workers.dev --gate-key "$VOIDAI_WORKER_KEY"
voidai-desktop --show
```

Linux needs `python3-tk` plus the X11 libraries listed in
[desktop/README.md](desktop/README.md). macOS uses the system Tk and PyObjC;
the unsigned/ad-hoc build may need Accessibility permission for the global
hotkey. The desktop executable is built by
`scripts/build_desktop.py` and attached to the [desktop release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.46); it does not replace the
APK or IPA.

## iOS unsigned IPA

`ios-app/` is a WKWebView clone that reuses the same `index.html`. It supports
image attachment, gallery photo vision, and two-way voice when the installed iOS runtime allows it,
and Supabase GitHub sign-in through `ASWebAuthenticationSession`.

    brew install xcodegen
    cd ios-app
    ./build-unsigned-ipa.sh

The IPA is intentionally unsigned, so it must be signed with AltStore, Sideloadly,
or your own certificate before a stock iPhone will install it. The
`ios-unsigned.yml` workflow builds the same artifact on a macOS runner.

## Science helpers

- **Physics calculator** — deterministic SI formulas: `voidai physics solve force mass=5 acceleration=2`.
- **Medical triage** — safety-first urgency routing, not diagnosis: `voidai medical triage "chest pain" --region UK`.
- **App commands** — `/physics force mass=5 acceleration=2` and `/medical triage chest pain`.
- **Worker routes** — `GET/POST /physics`, `GET /medical/status`, `POST /medical/triage`.

See [docs/SCIENCE.md](docs/SCIENCE.md) for the boundaries and full examples.

## Mind Lab

- **Math** — safe expressions, algebra, calculus, matrices, statistics, and number theory: `voidai math evaluate "2+3*4"`.
- **Science** — constants, units, molar mass, pH, orbital mechanics, and DNA/RNA: `voidai science convert 1 km m`.
- **Prediction** — horizons, scenarios, leading indicators, falsifiers, confidence, and Brier calibration: `voidai predict new "Will ...?"`.
- **Chronovisor** — a symbolic timeline of stored forecasts and outcomes. It is not past-viewing or precognition: `voidai chronovisor timeline`.
- **Scenario geometry** — a probability simplex over stored forecast branches with entropy, concentration, dominant branch, and spread; not physical geometry: `voidai chronovisor geometry "Will ...?"`.
- **Continuity engine 0.1** — composed symbolic state across PHB, workspace, thresholds, and Nora; not consciousness or superintelligence: `voidai continuity`.
- **Symbolic resonance 0.1** — bounded coherence diagnostic over PHB, attention, thresholds, and continuity; not consciousness: `voidai resonance`.
- **Resonance engine (mobile)** — RESONANCE toolbar and `/resonance` in the shared Android/iOS UI; local symbolic coherence band over the active thread, not Hz and not consciousness.
- **Verifier 0.1** — deterministic reply checks and an optional one-shot GPT retry: `voidai verify "reply"`.
- **Symbolic calibration** — sweeps veil, energy, decay, and narrative bound against retention and freshness outcomes: `voidai calibrate`; see [docs/CALIBRATION.md](docs/CALIBRATION.md).
- **Telemetry and layers** — bounded local metrics and a symbolic hidden-layer inspector: `voidai telemetry`, `voidai layers`.
- **Understanding** — domain, intent, entities, assumptions, and a tool plan: `voidai understand "calculate force ..."`.
- **Code** — outline, lint, scaffolds, traceback summaries, JSON, and regex; no execution: `voidai code outline --file path`.
- **RF, UV, microbiology** — path loss, dBm, photon energy, UV bands, UV index, bacterial growth, CFU/mL, reverse complement, and ORFs: `voidai science friis 3500000000 100`.
- **Curriculum** — A-level and beyond topics for maths, physics, chemistry, and biology: `voidai curriculum show physics-rf`.
- **Boundary** — alchemy, magic, astrology, and similar claims are classified as non-science: `voidai boundary "philosopher's stone"`.
- **Threshold model** — symbolic veil, decay, six-layer balance, and a bounded k-index; not sentience or omniscience: `voidai threshold state`.

See [docs/MIND_LAB.md](docs/MIND_LAB.md) for examples and boundaries.

## Architecture

    APK WebView -> Cloudflare Worker -> Groq (LLM)
         |               |          |
         |          OpenRouter    Gemini (fallbacks)
         |               |
         |          Supabase memory + storage
         |
    gallery photo / mic -> /vision (Groq, OpenRouter fallback)

## Verify the live Worker

    read -rsp "Worker gate key: " KEY; echo
    curl -H "X-VOID-KEY: $KEY" https://void-ai-proxy.jacoboliverrevellangel.workers.dev

Expected: `{"status":"ok","model":"openai/gpt-oss-120b","provider":"groq","search":false}`

## GrapheneOS and de-Googled Android

The APK has no Google Play Services, Firebase, SafetyNet, or Play Integrity
dependency. It uses the system WebView and the default browser for GitHub OAuth.
Install it by sideloading the signed release APK; camera access is not requested
because photos come from the gallery. See [docs/GRAPHENEOS.md](docs/GRAPHENEOS.md).

Voice dictation needs an Android speech-recognition provider. If the device has
none, typing and the rest of the app still work.

## VoidZero tooling

Vite, Vitest, Oxlint, Oxfmt, Rolldown, and Vite+ are MIT and compatible with the
project license. VOIDAI does not use them at runtime. See
[docs/VOIDZERO.md](docs/VOIDZERO.md) for the safe migration order.

## Own model

See [docs/OWN_MODEL.md](docs/OWN_MODEL.md) for the investigation and 90-day plan
for a VOIDAI-owned model: QLoRA fine-tuning of an Apache-2.0 base, vLLM serving,
and an on-device LiteRT-LM fallback. The `training/` directory has the dataset,
training, and evaluation scaffold.

The custom **VOIDAI Astra** package is in [`astra/`](astra/README.md). It is built
on OpenAI's Apache-2.0 `gpt-oss-20b`, not GPT-6 Astra, and includes an Ollama
Modelfile, QLoRA recipe, vLLM serving command, and evaluation suite.

Supabase and Cloudflare sync: apply [`supabase/schema.sql`](supabase/schema.sql)
with `./scripts/sync_supabase.sh`, deploy with `./scripts/sync_cloudflare.sh`, and
check both with `./scripts/verify_sync.sh`.

### Hosted VOIDAI GPT on Cloudflare

A hosted OpenAI-compatible endpoint is live on the existing Cloudflare account:

```text
https://voidai-gpt.jacoboliverrevellangel.workers.dev
GET  /health
GET  /v1/models
POST /v1/chat/completions
```

It runs OpenAI's open-weight `gpt-oss-20b` with the VOIDAI Astra prompt. No GPU
and no extra server are required. Chat requires the same `X-VOID-KEY` or
`Authorization: Bearer` key as the app. Pass an optional `mode` matching any of
the 11 app modes; `GET /capabilities` lists the supported modes and aliases.
When Workers AI is unavailable, the Worker falls back to the main mode-aware
Worker and forwards the caller's Supabase `Authorization` header so user memory
still works.

```bash
curl -s https://voidai-gpt.jacoboliverrevellangel.workers.dev/v1/chat/completions \
  -H "Authorization: Bearer $VOIDAI_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Who are you?"}],"max_tokens":120}'
```

Deployment, quota switching, custom-checkpoint hosting, and the Supabase/GitHub
split are documented in
[`cloudflare-worker/VOIDAI_GPT_HOSTING.md`](cloudflare-worker/VOIDAI_GPT_HOSTING.md).
For a direct deploy, run `./scripts/deploy_gpt_worker.sh`; the ready-to-copy
GitHub Actions workflow is `scripts/deploy-gpt.workflow.yml`.

### Live fire test

Run the full live check against the Worker:

```bash
python3 scripts/fire_test.py
```

It verifies all 11 modes and 10 aliases, `/brain`, `/vortex`,
`/capabilities`, `/diagnose`, `/sync/status`, and `/voidai-gpt`. Results are
reported as `PASS` (live model), `DEGRADED` (local fallback because a provider
quota is exhausted), or `SKIP` (optional source route not configured).

The full from-scratch model is in [`voidai-gpt/`](voidai-gpt/README.md): a
decoder-only transformer with RoPE, RMSNorm, SwiGLU, a byte/GPT-2 tokenizer,
data preparation, training, evaluation, generation, and an OpenAI-compatible
server. It scales from a CPU smoke test to a 1B-parameter config. Open-weight
GPT-family sources and license boundaries are in
[`voidai-gpt/MODEL_SOURCES.md`](voidai-gpt/MODEL_SOURCES.md).

## License

VOIDAI is licensed under **GPL-2.0-or-later**.

The Android build links Apache-2.0 libraries, which are compatible with GPLv3
but not GPLv2-only. The combined Android binary is therefore distributed under
**GPL-3.0-or-later**, using the "or later" option in the project license.

- [LICENSING.md](LICENSING.md) — license scope and distribution notes
- [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) — dependency licenses
- [LICENSE](LICENSE) — GPL version 2 text
- [LICENSE-GPL-3.0.txt](LICENSE-GPL-3.0.txt) — GPL version 3 text

This is a project licensing summary, not legal advice. GPLv2/GPLv3 and Apple App
Store distribution have known conflicts; direct IPA sideloading is the supported
path.
