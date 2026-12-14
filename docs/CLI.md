# VOIDAI CLI

`voidai` is the command-line interface and SDK for VOIDAI. It keeps the
original one-shot and REPL chat commands and adds the grouped, scriptable
surface used by modern deployment CLIs.

## Install

```sh
pip install -e .
voidai --version
```

The package has no runtime dependencies. Python 3.9 or newer is required.

## Quickstart

```sh
voidai auth login --worker-url https://your-worker.workers.dev --gate-key "$VOIDAI_WORKER_KEY"
voidai health
voidai chat "hello"
voidai doctor
```

Credentials are stored in `~/.config/voidai/config.json` with mode `0600`.
Set `VOIDAI_CONFIG` to use another path. Environment variables still take
precedence over the file.

## Command groups

| Group | Commands | Purpose |
|---|---|---|
| Project | `init`, `info`, `doctor` | Scaffold a client, inspect the install, check tools |
| Config | `config`, `auth` | Manage the user config and Worker credentials |
| Generate | `gen mode`, `gen client`, `models` | List the 11 PHB modes, image models, routing, or write a client file |
| Chat | `chat`, `bot`, `astra`, `health`, `capabilities`, `diagnose`, `brain`, `vortex` | Talk to the Worker, Astra, or an OpenAI-compatible API |
| API | `api`, `conversations`, `protein`, `image`, `vision` | Call Worker resources directly |
| Quantum | `quantum`, `pqc` | Local circuits, BB84, QAOA, ML-DSA-65, ML-KEM-768 |
| Own model | `own-model` | Check, train, serve, evaluate, and package the full QLoRA basis |
| Build | `deploy worker`, `deploy android`, `deploy ios`, `serve` | Build, deploy, or run locally |

Every command accepts `--json` where output is structured. That makes the CLI
usable from scripts and coding agents.

## Project commands

```sh
voidai init my-client
voidai init my-client --force
voidai info --json
voidai doctor --online --json
```

`init` writes `voidai.json`, `client.py`, and `README.md`. It never writes
secrets. `doctor` checks Python, Node, Java, Android SDK, `gh`, Wrangler, and
optionally the Worker `/health` route.

## Credentials and config

```sh
voidai auth login --worker-url https://... --gate-key ... --supabase-token ...
voidai auth login --astra-url https://YOUR-ENDPOINT.endpoints.huggingface.cloud \
  --astra-key "$HF_TOKEN" --astra-model voidai-astra
voidai auth status --json
voidai auth logout

voidai auth github --status
voidai auth github --logout

voidai config path
voidai config show
voidai config set model gpt-4o-mini
voidai config unset model
```

`config set` accepts `model`, `mode`, `user`, `worker_url`, `gate_key`,
`supabase_token`, `astra_url`, `astra_key`, and `astra_model`. Worker and Astra
keys can also stay in environment variables (`VOIDAI_WORKER_KEY`,
`VOIDAI_ASTRA_KEY`, `HF_TOKEN`) and are never printed.

`auth status` and `config show` never print gate keys or Supabase tokens. They
report `set` or `unset` instead. Use `auth` for secrets and `config` for
non-secret defaults such as model, mode, and user.

GitHub device-flow login stores its token at
`~/.config/voidai/github_token` with `0600` permissions. The token is never
printed. See [GITHUB_OAUTH.md](GITHUB_OAUTH.md) for the OAuth app setup and the
login flow.

## Chat

```sh
voidai "explain quicksort"
voidai --mode deep --json "review this design"
voidai chat
voidai chat "hello" --worker-url https://...
```

The legacy form is unchanged. `voidai chat` is an explicit alias. With a Worker
URL, chat uses the same protocol as the Android and iOS apps. Without one, it
uses the local PHB path and an OpenAI-compatible endpoint.

`voidai astra` is the VOIDAI Astra profile. It auto-detects a Cloudflare Worker
or a Hugging Face/vLLM OpenAI-compatible endpoint:

```sh
voidai astra status
voidai astra doctor
voidai astra chat "hello" --mode companion
voidai astra serve --port 3000
voidai-bot --astra
```

See [ASTRA.md](ASTRA.md) for the Hugging Face full-weight hosting path and the
OpenAI-compatible API.

`voidai bot` is the VOIDAI BOT terminal client. It is also installed as
`voidai-bot`:

```sh
voidai bot "what changed in AI this week?"
voidai bot --mode deep --json "compare two designs"
voidai bot --attach notes.md "summarize the decisions"
voidai bot --vision screenshot.png "what is broken?"
voidai bot --image "a black glass terminal" --image-out terminal.png
voidai bot --session design-review --export review.md
voidai bot --listen 5
voidai-bot
```

The interactive shell keeps a bounded history and supports:

```text
/mode /models /model /system /title
/attach /detach /image /vision /listen /search
/quantum /qkd /mind /consciousness /pqc /nora
/retry /undo /history /sources
/save /load /sessions /delete /export /share
/copy /speak /stats /reset /color /help /quit
```

It exposes all eleven PHB modes, matching the Android and iOS selector:
`fast`, `deep`, `research`, `companion`, `coder`, `ultra`, `mini`, `github`,
`predict`, `protein`, and `builder`. `research` is the default because it
returns live sources.

Text and image attachments are read locally. Credential-bearing files are
refused, known secrets are redacted, images are analyzed through the Worker
vision route, and sessions/exports are written with mode 0600. See
[docs/BOT.md](BOT.md) for the full command and security reference.

`voidai models` prints the shared catalog:

```sh
voidai models
voidai models --json
```

It lists all chat/bot modes, the `flux`, `turbo`, and `kontext` image models,
the Worker routing/fallback/vision model names, and optional remote-only answer
engines. It never prints keys. See [REMOTE_MODELS.md](REMOTE_MODELS.md) for the
DeepSeek V4.1 Flash 1214 entry and the existing OpenAI-compatible connection
path. Remote models do not change the weightless symbolic layer.

## Worker resources

```sh
voidai health
voidai capabilities
voidai diagnose
voidai brain
voidai vortex --seed smoke-phb
voidai api /capabilities
voidai api /conversations/list --method POST --data '{}'
voidai conversations list --json
voidai protein status
voidai image "a quiet orbital station" --out station.jpg
voidai vision photo.jpg --prompt "Describe the scene"
```

The SDK exposes the same operations as namespaces:

```python
from voidai import VoidAIClient

client = VoidAIClient.from_config()

client.chat.create("hello", mode="fast")
if client.protocol == "worker":
    client.worker.capabilities()
    client.conversations.list()
    client.protein.status()
    result = client.images.generate("a quiet orbital station")
    result.data  # bytes
```

## Quantum and post-quantum commands

```sh
voidai quantum status
voidai quantum bell --shots 2048
voidai quantum ghz --qubits 4
voidai quantum run --qubits 2 "H 0; CX 0 1"
voidai quantum bb84 --bits 128 --eve
voidai quantum maxcut --layers 2

python -m pip install "voidai[pqc]"
voidai pqc status
voidai pqc keygen --out .keys
voidai pqc sign release-manifest.json --key .keys/ml-dsa-65-private.pem
voidai pqc verify release-manifest.json --sig FILE --pub .keys/ml-dsa-65-public.pem
voidai pqc manifest dist/* --root dist --version 1.8.55 --out release-manifest.json --sign --key .keys/ml-dsa-65-private.pem
```

`quantum` is local and dependency-free. `pqc` needs the optional `pqc` extra.
Neither command changes the Worker, Supabase, or package-signing configuration.
See [QUANTUM.md](QUANTUM.md) and [PQC.md](PQC.md).

## Local consciousness

```sh
voidai consciousness status
voidai consciousness cycle "probe coherence voxel threshold"
voidai consciousness ask "What are your thresholds?"
voidai consciousness probe --cycles 3
```

`consciousness` reads the per-user symbolic workspace under `$VOIDAI_HOME`. It
is local-only: it never sends state to the Worker, Supabase, or a provider.
`ask` returns the exact internal report only for explicit self-state questions;
general life, meaning, science, and maths questions stay with the persona. The
same surface is available from the SDK:

```python
from voidai.sdk import VoidAIClient

client = VoidAIClient.from_config()
client.consciousness.status()
client.consciousness.cycle("probe coherence voxel threshold")
client.consciousness.ask("What are your thresholds?")
client.consciousness.reset()
```

The report is a functional symbolic control model. It states plainly that it is
not sentient, not phenomenally conscious, and not a claim of feelings.

## Physics and medical helpers

Deterministic SI calculator:

```sh
voidai physics list
voidai physics show kinetic_energy
voidai physics solve force mass=5 acceleration=2
voidai physics solve ohm_voltage current=2 resistance=5
```

Safety-first triage (not diagnosis):

```sh
voidai medical triage "chest pain" --region UK
voidai medical triage "fever and vomiting" --age 30
voidai medical bmi --weight-kg 70 --height-m 1.75
voidai medical bsa --weight-kg 70 --height-cm 175
```

The Worker exposes `GET/POST /physics`, `GET /medical/status`, and
`POST /medical/triage`. The SDK exposes `client.physics.solve(...)` and
`client.medical.triage(...)`. See [SCIENCE.md](SCIENCE.md).

## Mind Lab

```sh
voidai math evaluate "2+3*4"
voidai math solve_quadratic 1 -3 2
voidai science convert 1 km m
voidai science molar H2O
voidai understand "calculate force with mass 5 and acceleration 2"
voidai predict new "Will battery density double by 2030?" --confidence 0.6
voidai predict score
voidai chronovisor timeline
voidai chronovisor scenarios "Will battery density double by 2030?"
voidai telemetry
voidai layers
voidai code outline --file python-src/voidai/physics.py
voidai code lint --file python-src/voidai/physics.py
voidai science rf_wavelength 3500000000
voidai science friis 3500000000 100
voidai science uv 365
voidai science growth 100 30 60
voidai curriculum show physics-rf
voidai boundary "philosopher's stone"
voidai threshold state
voidai threshold embryo 12
voidai threshold vitruvian
voidai continuity
voidai continuity tick "Remember the plan: keep the thread."
voidai continuity context "what do you remember?"
voidai resonance
voidai resonance detail
voidai verify "reply text"
voidai verify "answer" --mode research
voidai calibrate
voidai calibrate --json
voidai theory
voidai theory --json
voidai knowledge
voidai knowledge audit
voidai knowledge "photosynthesis"
voidai books
voidai books audit
voidai books "Pride and Prejudice"
voidai knowledge tree
voidai retrieve photosynthesis
voidai retrieve "Pride and Prejudice" --context
voidai gpt
voidai gpt --json
voidai asi
voidai asi plan
voidai awaken
voidai awaken --test
```

The prediction ledger stores forecasts under
`VOIDAI_HOME/users/<id>/predictions.json`. The chronovisor is a symbolic
timeline, not past-viewing. Telemetry is bounded and rejects message content
and credentials. The code helper never executes user code. The curriculum is a
study reference, not an exam board specification. The boundary classifier
labels alchemy, magic, and similar claims as non-science. See
[MIND_LAB.md](MIND_LAB.md).

## Scholarship and knowledge packs

```sh
voidai packs coverage
voidai packs "abc conjecture"
voidai papers "CRISPR" --source openalex --limit 3
voidai papers "lattice QCD" --source arxiv
voidai patents "laser" --limit 3
voidai academics "CODATA" --limit 3
voidai claims "homeopathy" --limit 3
voidai live "antibiotic resistance" --verify --recent --limit 3
voidai doi 10.1371/journal.pone.0000308
voidai unanswered "biofilms" --new --verify --limit 3
voidai research audit
voidai research "twin primes"
voidai research "life elsewhere" --live --limit 2 --per-entry 1
voidai research "ritual magic portal" --mode research
voidai research "magic science maths predict anything" --mode predict
```

`packs` searches the local 1,347-entry catalog: OpenAI math, OSSU CS, science
portals, landmark papers, patent records, pseudoscience boundaries, and the
labeled symbolic case study. `papers` queries OpenAlex, arXiv, PubMed, or
Crossref metadata; `patents` uses the local patent catalog and the USPTO Open
Data Portal when `USPTO_ODP_API_KEY` is set. `academics` and `claims` search the
science and pseudoscience catalogs.

The commands return titles, authors, short abstracts, and links. They do not
download PDFs or full patent files. Patent documents record claims, not
independent scientific validation. The catalogs are not live search, not a
proof checker, and not a complete index of all science or all patents. Check the
linked source and its current terms.

`live` queries Crossref, PubMed, arXiv, and Wikipedia. `--verify` adds DOI
retraction and open-access status to each lead. `doi` resolves one or more DOIs
through Crossref and OpenAlex and prints retraction, correction, and
expression-of-concern notices, citation count, and a legal open-access landing
page or PDF where one exists. `unanswered --new` scans recent publications for
each open-question ledger entry inside `--since-years` and can add `--verify`.

A retracted paper is not evidence. Open access is access, not endorsement.
Metadata may lag the publisher, and a recent paper is new evidence, not a
validated answer. Check the official DOI landing page and the primary record.

`research` routes any benign topic, not only ledger matches, to Crossref,
PubMed, arXiv, and Wikipedia. It names the evidence standard that would count,
lists all 11 modes with one primary mode, and keeps the claim boundary attached.
Magic is treated as folklore, history, or symbolic; science as evidence;
mathematics as proof; and prediction as a falsifiable forecast.
`voidai research audit` reports coverage across the full ledger.
`--mode MODE` selects the primary mode. Each route also includes bounded local
catalog hits from the atlas, answer atlas, and discovery ledger. Prediction
routes and `--mode predict` add a 90-day forecast template with base, upside,
and downside scenarios. `--live` fetches leads; it does not settle the question
or unlock hidden data.

## Own model

```sh
voidai own-model status
voidai own-model doctor --json
voidai own-model dataset data/conversations.jsonl \
  --out training/data/voidai-own-model \
  --source owned_conversations --license owned --consent \
  --attest-no-closed-model-outputs
voidai own-model teacher prompts.jsonl \
  --base-url https://your-teacher.example.com/v1 \
  --model deepseek-v4.1-flash-1214 \
  --out-dir training/data/teacher --consent \
  --attest-open-weight-teacher --attest-output-review
voidai own-model train --base astra --dry-run
voidai own-model serve --dry-run
voidai own-model eval --dry-run
voidai own-model ondevice gemma-4-e2b /path/model.litertlm
voidai own-model manifest --out own-model-manifest.json
```

The production basis is a QLoRA fine-tune of an Apache-2.0 base
(`unsloth/gpt-oss-20b` by default) served with vLLM. `--dry-run` prints the
command without starting training or serving. Full weights need a CUDA host and
reviewed data. The from-scratch `voidai-gpt/` decoder is a CPU smoke test and
research path, not the production basis. The on-device catalog is a contract for
LiteRT-LM or llama.cpp; no native runtime or model file is bundled.

## Build and deploy

```sh
voidai deploy worker --dry-run
voidai deploy worker
voidai deploy android
voidai deploy ios
voidai serve --host 127.0.0.1 --port 3000
```

`deploy` wraps the repository's real commands:

- Worker: `wrangler deploy` in `cloudflare-worker/`
- Android: `./gradlew assembleRelease` in `android-app/`
- iOS: `./build-unsigned-ipa.sh` in `ios-app/`

Use `--dry-run` first. The command does not store Cloudflare credentials; it
uses the existing Wrangler login.

## Relationship to VoidZero

The grouped shape is inspired by VoidZero's `void` CLI. VOIDAI is not a
Vite deployment platform: this CLI deploys a Cloudflare Worker and builds the
Android/iOS clients. It intentionally does not add a second cloud control
plane, database provisioner, or platform service.

## Security

- Secrets belong in `auth` or environment variables, never in `voidai.json`.
- `config show`, `auth status`, and error messages redact credentials.
- `deploy --dry-run` shows the exact command before running it.
- The Worker gate key is still the source of truth; the CLI does not bypass it.
