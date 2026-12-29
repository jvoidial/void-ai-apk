<p align="center"><img src="assets/voidai-logo.png" alt="VOID AI" width="240"></p>

<h1 align="center">VOIDAI</h1>

<p align="center">VOIDASI 2027 — a multi-platform AI assistant with shared chat, memory, and tools.</p>

VOIDAI runs on Android, iOS (unsigned), Windows, macOS, Linux, and the terminal.
Chat traffic goes through a Cloudflare Worker. Groq is the primary provider, with
OpenRouter, Gemini, and Workers AI as fallbacks. Supabase handles GitHub sign-in
and per-user storage.

Latest tagged release: v1.8.70. Python package: 0.7.17.

## Contents

- [Download](#download)
- [Notebooks](#notebooks)
- [What you can do](#what-you-can-do)
- [Modes](#modes)
- [Apps](#apps)
- [Terminal, SDK, and HTTP server](#terminal-sdk-and-http-server)
- [Labs and tools](#labs-and-tools)
- [Chat transport and hosted GPT](#chat-transport-and-hosted-gpt)
- [Security and privacy](#security-and-privacy)
- [Build and release](#build-and-release)
- [Documentation](#documentation)
- [License](#license)

## Download

### 1. VOIDASI

| Platform | File | Package / form |
|---|---|---|
| Android | [VOIDASI.1.8.70.apk](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI.1.8.70.apk) | Signed APK, `com.voidai.app` |
| Android terminal | [VOIDASI-TERMINAL.1.8.70.apk](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI-TERMINAL.1.8.70.apk) | Signed APK, `com.voidai.app`, app console |
| iOS | [VOIDASI.1.8.70.ipa](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI.1.8.70.ipa) | Unsigned IPA, bundle `com.voidai.app` |
| iOS terminal | [VOIDASI-TERMINAL.1.8.70.ipa](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI-TERMINAL.1.8.70.ipa) | Unsigned IPA, bundle `com.voidai.app`, app console |
| Windows desktop | [VOIDASI-Desktop-windows-x86_64.zip](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI-Desktop-windows-x86_64.zip) | Tray client, Windows 10 or newer |
| Linux desktop | [VOIDASI-Desktop-linux-x86_64.tar.gz](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI-Desktop-linux-x86_64.tar.gz) | Tray client, glibc 2.35 or newer |
| macOS desktop | [VOIDASI-Desktop-macos-x86_64.tar.gz](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI-Desktop-macos-x86_64.tar.gz) | Tray client, Intel, ad-hoc signed |
| Source | [VOIDASI.1.8.70-source.zip](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI.1.8.70-source.zip) | Full source snapshot |

### 2. VOIDASI BOT

| Platform | File | Package / form |
|---|---|---|
| Android | [VOIDASI-BOT.1.8.70.apk](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI-BOT.1.8.70.apk) | Signed APK, `com.voidai.bot`, logic bot shell |
| iOS | [VOIDASI-BOT.1.8.70.ipa](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI-BOT.1.8.70.ipa) | Unsigned IPA, bundle `com.voidai.bot` |
| Windows desktop | [VOIDASI-BOT-Desktop-windows-x86_64.zip](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI-BOT-Desktop-windows-x86_64.zip) | Tray client with BOT mode |
| Linux desktop | [VOIDASI-BOT-Desktop-linux-x86_64.tar.gz](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI-BOT-Desktop-linux-x86_64.tar.gz) | Tray client with BOT mode |
| macOS desktop | [VOIDASI-BOT-Desktop-macos-x86_64.tar.gz](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI-BOT-Desktop-macos-x86_64.tar.gz) | Tray client with BOT mode |

### 3. VOIDASI TERMINAL

| Platform | File | Form |
|---|---|---|
| Windows | [VOIDASI-TERMINAL-windows-x86_64.zip](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI-TERMINAL-windows-x86_64.zip) | `voidai` executable |
| Linux | [VOIDASI-TERMINAL-linux-x86_64.tar.gz](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI-TERMINAL-linux-x86_64.tar.gz) | `voidai` executable |
| macOS | [VOIDASI-TERMINAL-macos-x86_64.tar.gz](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI-TERMINAL-macos-x86_64.tar.gz) | `voidai` executable |
| Python SDK | [voidai-0.7.17-py3-none-any.whl](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/voidai-0.7.17-py3-none-any.whl) | Python package |
| Source | [voidai-0.7.17.tar.gz](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/voidai-0.7.17.tar.gz) | Python source archive |
| LLM CLI | `voidai` | CLI, SDK client, and HTTP server |
| Colab | [VOIDASI-SDK-CLI.ipynb](https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-SDK-CLI.ipynb) | SDK, CLI, BOT, and the local API on a free runtime |

### 4. VOIDASI GPT

| Platform | File | Package / form |
|---|---|---|
| Android | [VOIDASI-GPT.1.8.70.apk](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI-GPT.1.8.70.apk) | Signed APK, `com.voidasi.gpt`, full black chat UI |
| iOS | [VOIDASI-GPT.1.8.70.ipa](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI-GPT.1.8.70.ipa) | Unsigned IPA, bundle `com.voidasi.gpt` |
| Windows desktop | [VOIDASI-GPT-Desktop-windows-x86_64.zip](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI-GPT-Desktop-windows-x86_64.zip) | GPT chat tray client |
| Linux desktop | [VOIDASI-GPT-Desktop-linux-x86_64.tar.gz](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI-GPT-Desktop-linux-x86_64.tar.gz) | GPT chat tray client |
| macOS desktop | [VOIDASI-GPT-Desktop-macos-x86_64.tar.gz](https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.70/VOIDASI-GPT-Desktop-macos-x86_64.tar.gz) | GPT chat tray client |
| Desktop browser | [VOIDASI GPT Space](https://huggingface.co/spaces/VOIDASI/voidasi-gpt) | Static own-model chat client |
| Model weights | [voidasi-gpt-0.6b](https://huggingface.co/VOIDASI/voidasi-gpt-0.6b) | Qwen3-0.6B LoRA preview, adapter, model card |
Every archive above has a `.sha256` sidecar next to it in the same release.

### First launch on a desktop

The desktop archives are ad-hoc signed (macOS) and unsigned (Windows). Nothing
here needs an Apple ID, a Microsoft account, a paid developer program, or a
notarized build. The operating system asks once, then it opens normally.

| System | What you may see | What to do |
|---|---|---|
| macOS | "cannot be opened because the developer cannot be verified" | Right-click `VOIDAI-Desktop.app`, choose Open, then Open again, or run `xattr -dr com.apple.quarantine VOIDAI-Desktop.app` |
| macOS on Apple Silicon | Rosetta prompt | Click Install. The Intel build then runs natively under translation |
| Windows | "Windows protected your PC" | More info, then Run anyway |
| Linux | archive is not executable after extraction | `tar -xzf VOIDASI-Desktop-linux-x86_64.tar.gz && chmod +x VOIDAI-Desktop` |

Each archive ships `DESKTOP.md` with the same steps, plus its `.sha256` sidecar
so you can check the download before running it.

Every tagged release carries the VOIDASI, VOIDASI BOT, VOIDASI TERMINAL, and VOIDASI GPT families.

Binaries, archives, demo files, and the 0.6B own-model preview have `.sha256`
sidecars. The release also
includes `release-licenses.sha256` and `release-manifest.sha256` for the
metadata. `release-manifest.json` is signed with ML-DSA-65. See
[v1.8.70](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.70) for the
full asset list and checksums.

Android APKs are signed with the stable VOIDAI release key and install with
`adb install` or a normal sideload. iOS IPAs are unsigned and need AltStore,
Sideloadly, or your own certificate before a stock iPhone will install them.

The default setup needs no separate application server. Cloud provider quotas
and billing settings still apply.

VOIDAI does not country-lock the app. The default OpenRouter endpoint is
`global`, and the Worker adds no country allowlist. Optional Hugging Face-hosted
weights follow Hugging Face's terms and regional availability; see
[docs/HUGGING_FACE.md](docs/HUGGING_FACE.md).

## Notebooks

Every notebook runs on a free runtime. Open one and press Run all.

| Notebook | Runtime | What it does |
|---|---|---|
| [VOIDASI-SDK-CLI.ipynb](https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-SDK-CLI.ipynb) | free Colab, CPU | SDK, CLI, BOT, and the local ML API |
| [VOIDASI-PRODUCTION-FREE.ipynb](https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-PRODUCTION-FREE.ipynb) | free Colab, CPU | production on the free hosted lane |
| [VOIDASI-CPU-PRODUCTION.ipynb](https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-CPU-PRODUCTION.ipynb) | free Colab, CPU | production with no GPU at all |
| [VOIDASI-PRODUCTION-HF.ipynb](https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-PRODUCTION-HF.ipynb) | free Colab, CPU | hosted 35B, nothing downloaded |
| [VOIDASI-8B-START-HERE.ipynb](https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-8B-START-HERE.ipynb) | Colab, T4 | start the 8B line |
| [VOIDASI-8B-COLAB-FREE.ipynb](https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-8B-COLAB-FREE.ipynb) | free Colab, T4 | 8B on the free GPU lane |
| [VOIDASI-8B-CLEAN-START.ipynb](https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-8B-CLEAN-START.ipynb) | Colab, T4 | clean 8B run from zero |
| [VOIDASI-8B-EVAL.ipynb](https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-8B-EVAL.ipynb) | Colab, T4 | base against merged evaluation |
| [VOIDASI-COLAB-QLORA.ipynb](https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-COLAB-QLORA.ipynb) | Colab, T4 or CPU | QLoRA, DoRA, or RS-LoRA, then merge and export a GGUF |
| [VOIDASI-QWEN4-35B-T4.ipynb](https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-QWEN4-35B-T4.ipynb) | Colab, T4 | Qwen4-35B-A3B production candidate |
| [VOIDASI-DEEPSEEK-PRODUCTION.ipynb](https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-DEEPSEEK-PRODUCTION.ipynb) | Colab, GPU | DeepSeek in one run |
| [VOIDASI-DEEPSEEK-TRAIN.ipynb](https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-DEEPSEEK-TRAIN.ipynb) | Colab, T4 | DeepSeek training |
| [voidasi-8b-qlora-kaggle.ipynb](https://github.com/jvoidial/void-ai-apk/blob/main/notebooks/voidasi-8b-qlora-kaggle.ipynb) | Kaggle, GPU | GPT 8B QLoRA on a free Kaggle GPU |

## What you can do

| Area | What you get |
|---|---|
| Chat and reasoning | 13 modes for fast answers, deep reasoning, research, coding, GitHub work, prediction, protein work, building simulations, symbolic geometry, and mythic synthesis. Consensus mode compares two models and adjudicates disagreements. |
| Live information | Keyless weather from Open-Meteo, Wikipedia summaries, a worldwide location resolver for coordinates, UK postcodes, US ZIP codes, landmarks, and cities, plus timezone and unit conversion. |
| Research | Research-mode answers with cited web sources. Only `http` and `https` links are shown, and duplicate sources are removed. |
| Images | Gallery photo vision through the Groq, OpenRouter, Gemini, and Workers AI fallback chain. Image Maker supports FLUX, TURBO, and KONTEXT models, size, seed, preview, prompt copy, and download. |
| Voice | Optional microphone input, spoken replies, a voice picker, speed control, and optional local Whisper dictation. Voice output prefers natural English voices and penalizes robotic or novelty voices. |
| Memory | Saved conversations, search, switch, delete, clear, Markdown export, share, retry, restore after reload, and per-turn persistence. Signed-in users get Supabase-backed sync. |
| Continuity | Six PHB layers, the Alice voice persona, the Nora human-touch layer, a bounded symbolic consciousness workspace, symbolic resonance, and on-request internals. |
| Build and operate | Builder/Simulator with editable Three.js, live preview, AI BUILD, object physics, 3D/4D/5D scenes, and N-D simulation. Protein Studio, BOT OPS, an optional HTTPS runner, and a paper Trading Desk for simulated crypto markets and bot strategy desks. |
| Labs and helpers | Quantum Lab, PHB Mind, math, science, physics, medical triage, prediction, Chronovisor, scenario geometry, calibration, verifier, telemetry, code helpers, curriculum, and a pseudoscience boundary checker. |
| Knowledge scan | One bounded scan across 448 atlas entries, 3,324 word keys, 127 Earth entries, 81 sacred sites, 26 temples, 4 portal entries, 16 codex entries, 57 books, 59 knowledge entries, 49 mindscape entries, 32 substrate entries, 39 metric keys, 24 geometry families, 81 symbolic place states, and 32 longevity entries, plus 17 bounded magic/Kabbalah timeline entries and 128 derived geometry/layer/threshold/mode/domain/science entries. `voidai atlas read` reads the full local atlas; `voidai atlas universe` adds all 1,347 local knowledge-pack entries for 1,933 searchable entries and 7,833 word keys. `voidai scan`, `/scan`, `GET /scan`, and the mobile SCAN button expose it, with local `/scan notes` and the Schumann reference. |
| Apps and SDK | Android, iOS, desktop tray client, BOT desktop packages, BOT CLI, Python SDK, and a local HTTP server. |

The PHB layers are a symbolic style guide for pacing and focus. They are not
sentience, consciousness, feelings, medical diagnosis, or a physical claim.
The 4D and 5D Builder scenes are mathematical projections, not physical
spacetime.

## Modes

| Mode | Best for |
|---|---|
| `fast` | Direct, efficient answers with no preamble |
| `deep` | Step-by-step reasoning, checks, and verification |
| `research` | Sources, inline citations, and conflict flags |
| `companion` | Warm conversation that matches your tone |
| `ultra` | Maximum compression: one short paragraph or a few bullets |
| `mini` | The smallest correct answer |
| `coder` | Clean, runnable code with short explanations |
| `github` | Repository work with file paths and small, reviewable patches |
| `predict` | Falsifiable forecasts with horizons, scenarios, indicators, and confidence |
| `protein` | Benign protein engineering that separates predictions from lab facts |
| `builder` | Simulation and scene design with bounded, runnable code |

`builder` appears as `builder/simulator` in the app. Aliases include `think`
(deep), `search` (research), `bio` (protein), `future` (predict), `sim`,
`simulation`, `simulator`, `build`, and `builder/sim` (all builder), plus `code`
(coder).

Set a mode with the app selector, `/mode deep`, `--mode deep`, or
`voidai chat --mode deep`.

## Apps

### Sign in on every surface

GitHub through Supabase is the only sign-in. Every package carries it:

| Surface | Where |
|---|---|
| VOIDASI, VOIDASI BOT, VOIDASI TERMINAL (Android/iOS) | **Sign in with GitHub** at the top right, or `connect github` in the OMP console |
| VOIDASI GPT (Android/iOS) | same top-right button; `com.voidasi.gpt` ships the same OAuth bridge |
| Desktop (VOIDASI, VOIDASI BOT, VOIDASI GPT) | **SIGN IN** in the header, or **SIGN IN WITH GITHUB** in Settings |
| Terminal | `voidai auth signin`, then `voidai auth status`; `voidai-bot` accepts `/signin` and `/signout` |

Sign-in opens the system browser, returns to a loopback callback with a random
path, and stores the Supabase session in the 0600 config. The desktop refreshes
an expiring session on startup. No token is typed or pasted, and no client
secret ships in any package.

### Android and iOS

The VOIDASI app, VOIDASI BOT app, VOIDASI GPT app, and the iOS targets use the
same `android-app/app/src/main/assets/index.html` UI. The BOT app reuses the
same sources and starts with BOT mode enabled. VOIDASI GPT is the separate
`com.voidasi.gpt` package and ships as `VOIDASI-GPT.<version>.apk` and
`VOIDASI-GPT.<version>.ipa`; the desktop build is `VOIDASI-GPT-Desktop-*`.

- Sign in with GitHub through Supabase.
- Choose a photo from the gallery for vision. There is no live camera, live
  video, or screen share.
- Tap **PHOTO** to attach a still image, **VOICE** to toggle voice input,
  **MIC** to dictate into the composer, **READ** to speak the last reply, and
  **TOOLS** to open modes, routing, PHB state, and capabilities.
- Android asks for microphone permission for voice and does not request camera
  permission.
- iOS uses the photo-library, microphone, and speech-recognition usage
  descriptions in `Info.plist`.

GrapheneOS and other de-Googled Android builds work without Google Play
Services, Firebase, SafetyNet, or Play Integrity. The app uses the system
WebView and the default browser for OAuth. Voice dictation needs an Android
speech-recognition provider; typing and the rest of the app still work without
one. See [docs/GRAPHENEOS.md](docs/GRAPHENEOS.md).

### Desktop

The desktop client is a Windows, Linux, and macOS tray app. It uses the same
Worker and PHB modes as the mobile apps, opens with `Ctrl+Shift+Space`
(`Cmd+Shift+Space` on macOS), and has a `VOIDAI BOT` toggle for general chat and
optional research sources. `VOIDASI-GPT-Desktop-*` is the GPT-branded build of
the same client (`voidai-desktop --gpt`).

```bash
python3 -m pip install -e '.[desktop]'
voidai auth login --worker-url https://void-ai-proxy.jacoboliverrevellangel.workers.dev --gate-key "$VOIDAI_WORKER_KEY"
voidai-desktop --show
```

Linux needs `python3-tk` and the X11 libraries listed in
[desktop/README.md](desktop/README.md). Linux release builds target Ubuntu 22.04
or newer, so they need glibc 2.35 or newer. macOS uses the system Tk and PyObjC.
The macOS build is ad-hoc signed, not notarized, and may need Accessibility
permission for the global hotkey. See [First launch](#first-launch-on-a-desktop)
for the one-time Gatekeeper and SmartScreen prompts.

Build an archive with:

```bash
python3 scripts/build_desktop.py --archive
```

### VOIDAI BOT packages

VOIDAI BOT is a separate package family, not a replacement for VOIDAI. Both
share the Worker, Supabase configuration, and PHB persona. The package IDs stay
separate:

- `com.voidai.app` for VOIDASI and VOIDASI TERMINAL
- `com.voidai.bot` for VOIDASI BOT
- `com.voidasi.gpt` for VOIDASI GPT, shipped as `VOIDASI-GPT.<version>.apk`,
  `VOIDASI-GPT.<version>.ipa`, and `VOIDASI-GPT-Desktop-*`

BOT OPS gives you a teammate roster, task queue, scheduled routines, reusable
skills, an approval queue, connector status, and an optional HTTPS runner.
Routines tick while the app is open. A runner is required for remote or 24/7
execution.

The shared mobile/iOS UI also has a paper Trading Desk. Open it from the
`TRADING` toolbar button, `/trading`, `/crypto`, `/trade [SYMBOL]`, or `/desk`.
It has simulated crypto markets, manual paper positions, and local bot strategy
desks (Momentum, Mean reversion, Grid, and DCA). It does not connect to an
exchange, hold a wallet or API key, place real orders, or provide financial
advice.

## Terminal, SDK, and HTTP server

The Python package provides two terminal surfaces. Install it from the repository
root:

```bash
python3 -m pip install -e .
# Optional post-quantum extra:
python3 -m pip install -e '.[pqc]'
```

Prebuilt terminal archives are also attached to each release:
`VOIDASI-TERMINAL-*` contains `voidai`. They do not need Python installed. See
[terminal/README.md](terminal/README.md).

Then save your Worker credentials:

```bash
voidai auth login --worker-url https://void-ai-proxy.jacoboliverrevellangel.workers.dev --gate-key "$VOIDAI_WORKER_KEY"
```

| Command | What it is |
|---|---|
| `voidai` | Project, Worker, and build commands, plus the legacy one-shot and REPL chat |
| `voidai-bot` or `voidai bot` | The VOIDAI BOT terminal client with all 13 modes, research, images, vision, attachments, sessions, export, and local voice |

Common commands:

```bash
voidai health
voidai chat "explain quicksort"
voidai bot "summarize today's AI news"
voidai doctor
voidai models
voidai capabilities
voidai knowledge tree
voidai retrieve photosynthesis
voidai asi
voidai asi plan
voidai awaken
voidai awaken --test
voidai conversations list
voidai quantum bell
voidai quantum maxcut
voidai quantum bb84 --eve
voidai pqc status
voidai deploy worker --dry-run
voidai serve
```

The legacy forms still work:

```bash
PYTHONPATH=python-src python3 -m voidai "explain quicksort"
PYTHONPATH=python-src python3 -m voidai --user alice --mode deep
PYTHONPATH=python-src python3 -m voidai --print-system
```

The BOT CLI adds safe attachments, sessions, Markdown export, clipboard copy,
local text-to-speech, local Whisper dictation, and `/nora` continuity
check-ins. It refuses credential files, redacts known secrets, and stores no
Worker or provider keys. See [docs/BOT.md](docs/BOT.md).

### SDK

```python
from voidai import VoidAIClient

client = VoidAIClient.from_config()
print(client.chat("hello").text)
if client.protocol == "worker":
    print(client.worker.capabilities()["tools"])
    print(client.conversations.list())
```

The SDK exposes chat, Worker, conversations, protein, images, vision, and raw
request resources. See [docs/SDK.md](docs/SDK.md).

### Environment

| Variable | Purpose |
|---|---|
| `OPENAI_API_KEY` or `VOIDAI_GPT_KEY` | Model key for direct OpenAI-compatible calls |
| `OPENAI_BASE_URL` | Any OpenAI-compatible endpoint. The default is `https://api.openai.com/v1`. Loopback endpoints work without a key |
| `OPENAI_MODEL` | Model name. The default is `gpt-4o-mini` |
| `VOIDAI_USER` | Default user ID. The default is the OS user |
| `VOIDAI_MODE` | Default mode. The default is `fast` |
| `VOIDAI_HOME` | Data directory. The default is `~/.local/share/voidai` |
| `VOIDAI_CONFIG` | CLI and SDK config path. The default is `~/.config/voidai/config.json` |
| `VOIDAI_SERVER_TOKEN` | Optional bearer token for the HTTP server |
| `VOIDAI_HOST` and `VOIDAI_PORT` | Server bind address. The default is `127.0.0.1:3000` |
| `VOIDAI_WORKER_URL` | Optional Worker URL |
| `VOIDAI_WORKER_KEY` | Worker `X-VOID-KEY` |
| `VOIDAI_SUPABASE_TOKEN` | Optional Supabase access token for Worker memory |

Each user gets separate memory, history, and PHB state under
`$VOIDAI_HOME/users/<id>/`. Local commands such as `@help`, `@state`, `@memory`,
`@map`, `@sync`, and `@recap` work without a model key.

### HTTP server

```bash
PYTHONPATH=python-src python3 -m voidai.server
```

The standard-library server adds CORS headers and supports an optional bearer
token. Routes:

```text
GET  /health
GET  /api/agents
GET  /api/memory?user=ID
GET  /api/history?user=ID
GET  /atlas?q=TEXT&limit=N&full=1  full atlas, custom entries, and derived expansion
GET  /scan?topic=TEXT  aggregate bounded knowledge scan
POST /api/chat {"message": "...", "user_id": "alice", "history": [...]}
```

The chat response returns the updated history when you supplied history.

### Tests

```bash
python3 -m unittest discover -s tests -v
# or
python3 -m pytest -q
```

## Labs and tools

### Science and reasoning

| Tool | What it does | Example |
|---|---|---|
| Physics | Deterministic SI formulas for mechanics, energy, electricity, waves, and thermodynamics | `voidai physics solve force mass=5 acceleration=2` |
| Medical triage | Safety-first urgency routing with emergency numbers. It is not a diagnosis | `voidai medical triage "chest pain" --region UK` |
| Math | Safe expressions, algebra, calculus, matrices, statistics, and number theory | `voidai math evaluate "2+3*4"` |
| Science reference | Constants, units, molar mass, pH, orbital mechanics, and DNA/RNA | `voidai science convert 1 km m` |
| RF, UV, and microbiology | Path loss, dBm, photon energy, UV bands, UV index, bacterial growth, CFU/mL, reverse complement, and ORFs | `voidai science friis 3500000000 100` |
| Curriculum | A-level and beyond topics for maths, physics, chemistry, and biology | `voidai curriculum show physics-rf` |
| Boundary check | Classifies alchemy, magic, astrology, and similar claims as non-science | `voidai boundary "philosopher's stone"` |

App commands include `/physics force mass=5 acceleration=2` and
`/medical triage chest pain`. Worker routes include `GET/POST /physics`,
`GET /medical/status`, and `POST /medical/triage`. See
[docs/SCIENCE.md](docs/SCIENCE.md).

### Prediction and symbolic tools

| Tool | What it does | Example |
|---|---|---|
| Prediction ledger | Forecast horizons, scenarios, leading indicators, falsifiers, confidence, and Brier calibration | `voidai predict new "Will ...?"` |
| Chronovisor | A symbolic timeline of stored forecasts and outcomes. It is not past-viewing or precognition | `voidai chronovisor timeline` |
| Scenario geometry | A probability simplex over stored forecast branches with entropy, concentration, dominant branch, and spread. It is not physical geometry | `voidai chronovisor geometry "Will ...?"` |
| Continuity engine 0.1 | Composed symbolic state across PHB, workspace, thresholds, and Nora. It is not consciousness or superintelligence | `voidai continuity` |
| Cross-surface coherence | Engine, continuity, voxels, chronovisor, Vitruvian, atlas, geometry, modes, and Alice wiring audit. It is not a measurement | `voidai coherence` |
| Symbolic resonance 0.1 | Bounded coherence diagnostic over PHB, attention, thresholds, and continuity. It is not consciousness | `voidai resonance` |
| Verifier 0.1 | Deterministic reply checks and an optional one-shot retry. It is not a truth oracle | `voidai verify "reply"` |
| Calibration | Sweeps veil, energy, decay, and narrative bound against retention and freshness | `voidai calibrate` |
| Telemetry and layers | Bounded local metrics and a symbolic hidden-layer inspector | `voidai telemetry`, `voidai layers` |
| Understanding | Domain, intent, entities, assumptions, and a tool plan | `voidai understand "calculate force ..."` |
| Code helper | Outline, lint, scaffolds, traceback summaries, JSON, and regex. It does not execute code | `voidai code outline --file path` |
| Threshold model | Symbolic veil, decay, six-layer balance, and a bounded k-index. It is not sentience or omniscience | `voidai threshold state` |

The mobile UI adds a RESONANCE toolbar and `/resonance` over the active thread.
That is a local symbolic coherence band, not Hz and not consciousness. See
[docs/MIND_LAB.md](docs/MIND_LAB.md) and
[docs/CALIBRATION.md](docs/CALIBRATION.md).

### Build and simulation

| Tool | What it does | Open with |
|---|---|---|
| Builder/Simulator | Editable Three.js code, live preview, AI BUILD, object physics, copy and download, 3D/4D/5D scenes, and a linked N-D workbench | `BUILDER/SIM`, `/builder` |
| Simulation workbench | Canvas 2D orbit, N-body, Lorenz, wave, particle, tesseract, penteract, lattice, and harmonic-state scenes | `/sim`, `/simulate`, `/simulator` |
| WebGL lab | Three.js r160 in a sandboxed iframe with orbit, wave, particle, Lorenz, tesseract, and penteract templates | `/webgl`, `/gl`, `/three` |
| Protein Studio | ESMFold folding, CPU candidate design, pLDDT filtering, and "not wet-lab validated" notices | `/protein`, `/fold SEQUENCE`, `/design SEQUENCE` |
| Trading Desk | Paper-only simulated crypto markets, manual positions, and local Momentum/Mean reversion/Grid/DCA bot desks | `TRADING`, `/trading`, `/crypto`, `/trade`, `/desk` |
| Quantum Lab | Local 1 to 8 qubit statevector circuits, BB84, QAOA Max-Cut, PHB Mind, and security posture | `QUANTUM`, `/quantum`, `/qkd`, `/mind` |

The WebGL lab is for editable scene code, not untrusted third-party programs.
It has no same-origin access and no app storage, but it is not a hardened
arbitrary-code sandbox. The N-D views are mathematical projections, not physical
spacetime. The Quantum Lab is local-only and makes no quantum-hardware,
quantum-advantage, or quantum-proof claim. See [docs/QUANTUM.md](docs/QUANTUM.md).
The Trading Desk is paper-only and local-only; it does not connect to an
exchange, place real orders, or provide financial advice.

## Chat transport and hosted GPT

```text
Android or iOS WebView
        |
        v
Cloudflare Worker  --->  Groq (primary)
        |                  |
        |                  +--> OpenRouter
        |                  +--> Gemini
        |                  +--> Workers AI
        |
        +--> Supabase memory and storage
```

The Worker retries an empty or failed provider result through Groq,
OpenRouter, Gemini, and Workers AI. Research replies keep their sources when a
fallback path is used.

Verify the live Worker:

```bash
read -rsp "Worker gate key: " KEY; echo
curl -H "X-VOID-KEY: $KEY" https://void-ai-proxy.jacoboliverrevellangel.workers.dev/health
```

You should see `"status":"ok"`, the current Worker version, and
`"source_route":true`. Run the full live check with:

```bash
python3 scripts/fire_test.py
```

It verifies all 13 modes and 14 aliases, `/brain`, `/vortex`, `/capabilities`,
`/diagnose`, `/sync/status`, and `/voidai-gpt`. Results are `PASS` for a live
model, `DEGRADED` when a provider quota forces the local fallback, and `SKIP`
when an optional route is not configured.

### Hosted VOIDAI GPT

A hosted OpenAI-compatible endpoint runs on Cloudflare:

```text
https://voidai-gpt.jacoboliverrevellangel.workers.dev

GET  /health
GET  /v1/models
POST /v1/chat/completions
```

The hosted fallback runs OpenAI's open-weight `gpt-oss-20b` with the VOIDAI
Astra prompt. The own-model path is a separate Qwen3 fine-tune. The hosted route
needs no GPU and no extra server. Chat uses the same `X-VOID-KEY` or
`Authorization: Bearer` key as the app. Pass a `mode` from the 11 app modes;
`GET /capabilities` lists the supported modes and aliases. When Workers AI is
unavailable, it falls back to the main mode-aware Worker and forwards the
caller's Supabase `Authorization` header so user memory still works.

```bash
curl -s https://voidai-gpt.jacoboliverrevellangel.workers.dev/v1/chat/completions \
  -H "Authorization: Bearer $VOIDAI_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Who are you?"}],"max_tokens":120}'
```

Hosting, quota switching, custom checkpoints, and the Supabase/GitHub split are
documented in
[cloudflare-worker/VOIDAI_GPT_HOSTING.md](cloudflare-worker/VOIDAI_GPT_HOSTING.md).
For a direct deploy, run `./scripts/deploy_gpt_worker.sh`. The GitHub Actions
workflow is `.github/workflows/deploy-gpt.yml`.

## Security and privacy

Provider keys stay in the Cloudflare Worker environment. The app carries only
the Worker access gate and the Supabase publishable/anon key that sign-in needs.
Never put a Groq, OpenRouter, Gemini, Supabase service-role, or other provider
key in the WebView, an app bundle, a screenshot, or a commit.

Run the tracked-file guard before a release:

```bash
python3 scripts/check_secrets.py
```

Provider error messages are redacted before they reach clients or logs, so a
failed request cannot echo a key embedded in a provider URL. CLI and SDK
credentials live in `~/.config/voidai/config.json` with mode `0600`. Environment
variables take precedence. Both Python servers add CORS headers and support an
optional bearer token (`VOIDAI_SERVER_TOKEN`, `VOIDAI_BACKEND_TOKEN`).

The BOT CLI accepts only safe attachments. It refuses `.env` files, private
keys, SSH/GPG/cloud/VOIDAI config paths, credential files, binaries, and
oversized files.

OpenRouter requests default to `data_collection: "deny"` and `zdr: true`.
The default `global` endpoint is available worldwide and the app adds no
country allowlist. `OPENROUTER_REGION=auto` is opt-in and sends
EU/EEA/UK/CH requests to the EU OpenRouter endpoint without retrying those
prompts on the global endpoint. The Python SDK also defaults to the global
endpoint; set `OPENROUTER_REGION=eu` for an EU-only deployment. The app does
not use OpenRouter web search, plugins, or server tools. See
[docs/OPENROUTER.md](docs/OPENROUTER.md) for the DPA checklist and the
operator steps that remain outside the code.

Hybrid X25519MLKEM768 TLS is verified by `scripts/check_tls_pq.py`. Optional
ML-DSA-65 release-manifest signatures and ML-KEM-768 encapsulation are available
with the `pqc` extra. Android APK and iOS IPA signing remain platform-classical.
See [docs/PQC.md](docs/PQC.md).

Provider terms, data flows, licence obligations, and the operator hardening
checklist are in [docs/COMPLIANCE.md](docs/COMPLIANCE.md). A hosted deployment
should publish [docs/PRIVACY.md](docs/PRIVACY.md) and
[docs/TERMS.md](docs/TERMS.md). The shared UI shows a first-run terms and
privacy clickwrap; the Worker records the user or device id, versions,
timestamp, IP address, and user agent when the operator applies
`supabase/legal_acceptances.sql` and sets `SUPABASE_SERVICE_ROLE_KEY`. Report
vulnerabilities through [SECURITY.md](SECURITY.md), not a public issue.

## Build and release

Common build commands:

```bash
# Android debug APK
cd android-app && ./gradlew assembleDebug

# Unsigned iOS IPA (macOS, Xcode, XcodeGen)
cd ios-app && ./build-unsigned-ipa.sh

# Desktop archive
python3 scripts/build_desktop.py --archive

# Worker deploy
cd cloudflare-worker && npx wrangler deploy
```

Release verification:

```bash
python3 scripts/verify_release_packages.py dist --version 1.8.70 --sdk-version 0.7.17
python3 scripts/check_release_assets.py dist/
python3 scripts/verify_pq_release.py \
  --manifest dist/release-manifest.json \
  --signature dist/release-manifest.json.mldsa65.sig \
  --public-key dist/ml-dsa-65-public.pem \
  --root dist --require-all
```

Build workflows:

- [Build APK](https://github.com/jvoidial/void-ai-apk/actions/workflows/build.yml)
- [Build unsigned iOS IPA](https://github.com/jvoidial/void-ai-apk/actions/workflows/ios-unsigned.yml)
- [Build desktop](https://github.com/jvoidial/void-ai-apk/actions/workflows/desktop.yml)
- [Build terminal](https://github.com/jvoidial/void-ai-apk/actions/workflows/terminal.yml)
- [Release](https://github.com/jvoidial/void-ai-apk/actions/workflows/release.yml)
- [Verify release assets](https://github.com/jvoidial/void-ai-apk/actions/workflows/release-check.yml)

A release includes the VOIDAI and VOIDAI BOT APKs, both unsigned IPAs, all
six desktop archives, six terminal archives, the Python wheel and sdist, the
source zip, demo GPT and Astra checkpoints, SHA-256 sidecars, and the signed
ML-DSA-65 manifest. Source zips are snapshots of their release tag. The live
Worker is deployed from `main`.

### Own model

The production own-model basis is a QLoRA fine-tune of an Apache-2.0 base such
as Qwen3-8B, served with vLLM. It does not use an OpenAI base. Use
`voidai own-model` to check the
dataset, dependencies, and CUDA; build train/val/test splits; print or run the
QLoRA recipe; serve the merged checkpoint; evaluate it; and verify an on-device
model file. The `astra/` package adds the Ollama Modelfile, QLoRA recipe, vLLM
serving command, and evaluation suite. See [astra/README.md](astra/README.md).

`voidai-gpt/` is a from-scratch decoder-only transformer with RoPE, RMSNorm,
SwiGLU, a byte/GPT-2 tokenizer, data preparation, training, evaluation,
generation, and an OpenAI-compatible server. It is a CPU smoke test and research
path, not the production basis. See [voidai-gpt/README.md](voidai-gpt/README.md)
and [voidai-gpt/MODEL_SOURCES.md](voidai-gpt/MODEL_SOURCES.md).

The implementation plan and boundaries are in
[docs/OWN_MODEL.md](docs/OWN_MODEL.md). The `training/` directory holds the
dataset, QLoRA training, and evaluation scaffold. The shared WebView checks for
`window.voidaiLocalModel` and falls back to deterministic offline answers when
no native LiteRT-LM or llama.cpp bridge is present.

### Published model surfaces

- [VOIDASI GPT Tiny](https://huggingface.co/VOIDASI/voidasi-gpt) — a real
  CPU-trained 0.9M-parameter checkpoint with the 18 facets and a tested
  Transformers export at `transformers/`. It is a pipeline check, not the full
  production model.
- [VOIDASI GPT 0.6B](https://huggingface.co/VOIDASI/voidasi-gpt-0.6b) — a real
  CPU LoRA fine-tune of the Apache-2.0 Qwen3-0.6B base. It ships merged weights,
  the adapter, and a training report. It can be served locally through
  `scripts/serve_hf_model.py`; it is a preview, not the full 8B production
  model.
- [VOIDASI GPT 8B preview](https://huggingface.co/VOIDASI/voidasi-gpt-8b) —
  a merged Qwen3-8B QLoRA preview with five safetensors shards, an adapter, a
  merge manifest, and a model card. `MODEL_STATUS.json` reports
  `production_weights: false` and `evaluation: pending`; it is a preview, not a
  production claim.
- [VOIDASI Astra](https://huggingface.co/VOIDASI/voidasi-astra) — the production
  QLoRA target. It currently has the recipe, training gates, and evaluation
  plan, but no full weight files. `MODEL_STATUS.json` reports
  `trained: false` until a self-hosted CUDA run and reviewed dataset finish.
- [VOIDASI BOT](https://huggingface.co/spaces/VOIDASI/voidasi-bot) — the public
  BOT surface index for Android, iOS, desktop, and terminal packages.
- [VOIDASI System](https://huggingface.co/spaces/VOIDASI/voidasi-system) — the
  system map for modes, PHB boundaries, geometry, continuity, and the build path.

Full Astra and from-scratch GPT weights require a self-hosted CUDA runner, a
reviewed 5k-20k example set, and an evaluation report. The workflows are
[`build-astra.yml`](.github/workflows/build-astra.yml) and
[`build-voidai-gpt.yml`](.github/workflows/build-voidai-gpt.yml). The tiny
checkpoint does not prove frontier capability, sentience, AGI, or physical PHB
measurement.

### Supabase and Cloudflare sync

Apply [`supabase/schema.sql`](supabase/schema.sql) with
`./scripts/sync_supabase.sh`, deploy with `./scripts/sync_cloudflare.sh`, and
check both with `./scripts/verify_sync.sh`.

## Documentation

| Guide | Contents |
|---|---|
| [docs/FEATURES.md](docs/FEATURES.md) | Full VOIDAI and VOIDAI BOT feature matrix |
| [docs/CLI.md](docs/CLI.md) | Every CLI command and flag |
| [docs/BOT.md](docs/BOT.md) | BOT commands, attachments, sessions, voice, and limits |
| [docs/SDK.md](docs/SDK.md) | Python SDK, Worker protocol, and Supabase memory |
| [docs/ASTRA.md](docs/ASTRA.md) | Astra CLI, SDK, API, and Hugging Face full-weight hosting |
| [docs/HUGGING_FACE.md](docs/HUGGING_FACE.md) | Hugging Face model-card, licence, token, and availability checklist |
| [docs/ANALOG_OPTICAL.md](docs/ANALOG_OPTICAL.md) | Analog optical accelerators: citation, what the paper claims, and why training stays on CPU or CUDA |
| [docs/PRODUCTION_GPU.md](docs/PRODUCTION_GPU.md) | Building production weights from a phone: free GPU tiers, DeepSeek R1 distills, and what GitHub Actions can and cannot do |
| [docs/COMPUTE_NODE.md](docs/COMPUTE_NODE.md) | Compute node protocol: make a phone, laptop, or GPU box addressable and drive it from the CLI |
| [docs/PHONE_CONNECT.md](docs/PHONE_CONNECT.md) | Install the APK/IPA and connect the phone to the live Worker and Supabase project |
| [docs/CLOUD_BUILD.md](docs/CLOUD_BUILD.md) | Terminal cloud console, GitHub Actions dispatch, zero local CPU/GPU |
| [docs/WEIGHT_PHREAKING.md](docs/WEIGHT_PHREAKING.md) | Audit of the NemoChonk sound-byte abliteration claim |
| [docs/GGUF_LANE.md](docs/GGUF_LANE.md) | Quantize a merged checkpoint to GGUF, benchmark it on CPU, and serve it with llama.cpp |
| [docs/PRODUCTION_8B.md](docs/PRODUCTION_8B.md) | 8B-and-beyond lanes, GLP runtime steering, GPU build and serve |
| [deploy/glp-universal/README.md](deploy/glp-universal/README.md) | GLP probe, derive, serve, and publish for any Hugging Face decoder |
| [docs/GLP.md](docs/GLP.md) | What GLP is, how to derive and publish a vector, and its limits |
| [docs/RESTRICTION_AUDIT.md](docs/RESTRICTION_AUDIT.md) | Why replies can look restrictive, the measured refusal rate, and the recovery path |
| [docs/CONNECTIONS.md](docs/CONNECTIONS.md) | GitHub primary sign-in and the Worker/Actions key links for Hugging Face and All Hands |
| [docs/8B_PRODUCTION_ROUTES.md](docs/8B_PRODUCTION_ROUTES.md) | The realistic train, adapter, rented-GPU, and upload routes to an 8B model |
| [docs/HF_SPACE_0_6B.md](docs/HF_SPACE_0_6B.md) | Serve the existing 0.6B preview from a CPU Space when PRO or self-hosted; static Spaces are free |
| [desktop/README.md](desktop/README.md) | Desktop install, hotkey, and build details |
| [docs/QUANTUM.md](docs/QUANTUM.md) | Quantum Lab, BB84, PHB Mind, and PQC tooling |
| [docs/PQC.md](docs/PQC.md) | Hybrid TLS, ML-DSA-65 manifests, and ML-KEM-768 |
| [docs/SCIENCE.md](docs/SCIENCE.md) | Physics, medical triage, and science boundaries |
| [docs/MIND_LAB.md](docs/MIND_LAB.md) | Math, science, prediction, Chronovisor, and symbolic tools |
| [docs/EARTH.md](docs/EARTH.md) | Bounded Earth, sacred-site, and temple-key index |
| [docs/METRICS.md](docs/METRICS.md) | Symbolic metric keys and live values |
| [docs/LONGEVITY.md](docs/LONGEVITY.md) | Longevity, immortality, and historical Jesus |
| [docs/SCAN.md](docs/SCAN.md) | Aggregate scan across every local knowledge catalog |
| [docs/CALIBRATION.md](docs/CALIBRATION.md) | Symbolic KPI calibration |
| [docs/GRAPHENEOS.md](docs/GRAPHENEOS.md) | GrapheneOS and de-Googled Android |
| [docs/VOIDAI_GPT_BUILD.md](docs/VOIDAI_GPT_BUILD.md) | From-scratch GPT build |
| [docs/CLOUD_GPU.md](docs/CLOUD_GPU.md) | Cloud GPU and CPU simulation commands |
| [docs/FULL_RELEASE.md](docs/FULL_RELEASE.md) | Full release with GPT and Astra weights on a CUDA runner |
| [docs/DESKTOP_BOT_RELEASE.md](docs/DESKTOP_BOT_RELEASE.md) | Desktop and bot release security gates |
| [docs/COMPLIANCE.md](docs/COMPLIANCE.md) | Provider terms, data flows, licences, and operator hardening checklist |
| [docs/PRIVACY.md](docs/PRIVACY.md) | Privacy notice template for a hosted deployment |
| [docs/TERMS.md](docs/TERMS.md) | Hosted service terms template |
| [docs/PAYMENTS.md](docs/PAYMENTS.md) | Planned Stripe, store billing, entitlement, and release strategy |
| [docs/PREMIUM_ASTRA.md](docs/PREMIUM_ASTRA.md) | Opt-in GPT-6.3 Astra API access, capability flags, and boundaries |
| [docs/EVIDENCE_LOG.md](docs/EVIDENCE_LOG.md) | Evidence template for platform appeals, labels, and restrictions |
| [docs/UK_PLATFORM_ENFORCEMENT.md](docs/UK_PLATFORM_ENFORCEMENT.md) | UK platform appeal and enforcement checklist |
| [TRADEMARK.md](TRADEMARK.md) | VOIDAI names, logo, registration notes, and brand-use rules |
| [SECURITY.md](SECURITY.md) | Vulnerability reporting, scope, and safe harbour |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Development, test, licence, and review rules |
| [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) | Contributor Covenant community standards |
| [docs/VOIDZERO.md](docs/VOIDZERO.md) | Vite, Vitest, Oxlint, Oxfmt, Rolldown, and Vite+ notes |

## License

VOIDAI is licensed under GPL-2.0-or-later.

The Android build links Apache-2.0 libraries, which are compatible with GPLv3
but not GPLv2-only. The combined Android binary is therefore distributed under
GPL-3.0-or-later, using the "or later" option in the project license.

- [LICENSING.md](LICENSING.md): license scope and distribution notes
- [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md): dependency licenses
- [LICENSE](LICENSE): GPL version 2 text
- [LICENSE-GPL-3.0.txt](LICENSE-GPL-3.0.txt): GPL version 3 text

This is a project licensing summary, not legal advice. GPLv2/GPLv3 and Apple App
Store distribution have known conflicts. Direct IPA sideloading is the supported
path.
