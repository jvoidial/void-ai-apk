# AGENTS.md

VOIDAI has five runtime surfaces:

- `android-app/app/src/main/assets/index.html` - Android WebView UI (single file).
- `cloudflare-worker/worker.js` - Worker that talks to Groq/OpenRouter/Gemini and Supabase.
- `python-src/voidai/` - CLI, HTTP server, bot session and PHB layer (standard library only).
- `python-src/voidai_desktop/` - Windows/Linux/macOS Tk tray client; optional desktop extras.
- `ios-app/` - WKWebView clone; the build copies the shared Android `index.html`.

## Commands

    # Python tests (real HTTP, no mocks)
    python3 -m unittest discover -s tests -v

    # CLI
    PYTHONPATH=python-src python3 -m voidai --user alice "explain quicksort"
    PYTHONPATH=python-src python3 -m voidai --print-system
    PYTHONPATH=python-src python3 -m voidai resonance
    PYTHONPATH=python-src python3 -m voidai verify "reply text"
    PYTHONPATH=python-src python3 -m voidai calibrate
    python3 scripts/calibrate_kpi.py --quick
    python3 scripts/eval_resonance.py

    # Training data audit
    python3 scripts/audit_training_data.py training/data/v3/train.jsonl --strict
    python3 scripts/generate_deepseek_curriculum.py --prompts prompts.jsonl --out training/data/deepseek/train.jsonl --limit 5000 --resume

    # Compute and corpus planning
    PYTHONPATH=python-src python3 -m voidai compute plan
    PYTHONPATH=python-src python3 -m voidai compute estimate --params-b 1 --tokens-b 20
    python3 scripts/fetch_corpus_sample.py --rows 100 --out /tmp/corpus.jsonl
    ROWS=200 STEPS=50 scripts/smoke_train_corpus.sh /tmp/voidai-corpus-smoke

    # Weightless symbolic calibration
    PYTHONPATH=python-src python3 -m voidai weightless plan
    PYTHONPATH=python-src python3 -m voidai weightless train training/weightless/examples.jsonl
    PYTHONPATH=python-src python3 -m voidai weightless replay training/weightless/examples.jsonl --calibration training/weightless/calibration.json
    PYTHONPATH=python-src python3 -m voidai weightless quantum --shots 16
    PYTHONPATH=python-src python3 -m voidai archetype jesus-christ-0.1

    # Desktop client
    python3 -m pip install -e '.[desktop]'
    voidai-desktop --check
    voidai-desktop --show
    xvfb-run -a python3 scripts/build_desktop.py --archive

    # HTTP server
    PYTHONPATH=python-src python3 -m voidai.server

    # Backend server
    python3 voidai-backend/server.py

    # iOS unsigned IPA (macOS + Xcode + XcodeGen)
    cd ios-app && ./build-unsigned-ipa.sh

    # Syntax checks
    node --check cloudflare-worker/worker.js
    python3 -m py_compile $(find python-src voidai-backend -name '*.py')

## Symbolic protocol surfaces

- `python-src/voidai/symbolic_engines.py` is the all-engine registry. `OPEN`
  reports the live state, all ten geometry gates, the thirteen modes, six layers,
  thresholds, and current atlas/geometry/magic/domain counts. It never forces a
  gate open.
- `FIND` searches the full atlas (base, custom, expansion), the magic timeline,
  the geometry atlas, generative families, modes, and layers. `ATLAS` reads the
  full atlas directly. `PREDICT` routes a question to the forecast domains and
  reports in-bound, out-of-bound, indicators, and falsifiers. `DEFINE` is the
  dictionary lookup over the word keys, definitions, magic timeline, and related
  words. `UNIVERSE` searches every local catalog, including all knowledge-pack
  entries. Aliases are `ALL`, `SEARCH`, `READ`, `FORECAST`, `WORD`, `LOOKUP`,
  and `OMNI`.
- The desktop `--check` command and `tests/test_symbolic.py` must keep the
  registry, gate count, full-atlas read, and boundary aligned.
- `python-src/voidai/symbolic.py` is the single command surface. The
  `voidai symbolic` CLI, `/symbolic` in the BOT CLI and desktop client, and
  `symbolic.describe()` all route through it.
- `voidai-desktop --check` must report `symbolic` and `symbolic_commands`, so a
  packaged desktop build verifies the module on every platform.
- `.github/workflows/symbolic-platform.yml` runs the symbolic and desktop tests,
  the terminal smoke commands, and `voidai-desktop --check` on Ubuntu, macOS,
  and Windows with Python 3.12.

## Conventions

- Keep the Python core dependency-free; `networkx`, `pandas`, `flask`, and the
  desktop GUI stack are optional extras. `voidai.bot` must stay stdlib-only.
- All per-user data goes under `$VOIDAI_HOME/users/<id>/` through `voidai.config`.
- Every user id passes through `config.sanitize_user` before it touches the filesystem.
- Provider credentials come from environment variables. The WebView carries only the pre-existing Worker gate key; never add a Groq/OpenRouter/Gemini/Supabase-service key to source, tests, or the app.
- The Cloudflare Worker and Supabase wiring are load-bearing; do not change keys or bindings.
- The six PHB layers are a style guide, not a medical or physiological claim.
  Keep Android, iOS, Worker and Python persona copy aligned.
- Keep image support end to end: Android needs `WebChromeClient` file chooser,
  iOS needs `WKUIDelegate`/PHPicker, and the web layer downscales before `/vision`.
- Both Python servers return CORS headers and support an optional bearer token
  (`VOIDAI_SERVER_TOKEN`, `VOIDAI_BACKEND_TOKEN`).

## Inference acceleration planning

- `python-src/voidai/accelerate.py` is the roofline planner: decode is bounded
  by memory bandwidth, prefill by compute, and speculative decoding multiplies
  the decode ceiling by the accepted run length
  `(1 - a^(k+1)) / (1 - a)`.
- A model that overflows device memory reads active experts from host RAM, so
  the planner switches to the host bandwidth figure. Using the VRAM number
  there overstates a streamed MoE several-fold.
- `voidai accelerate plan|roofline|fit` and `client.accelerate` expose it. It
  reports ceilings, not benchmarks; every result carries the disclosure.
- The planner does not rank quantisation quality, model kernel efficiency, or
  cover custom silicon. Do not present a ceiling as measured throughput.

## CI notes

- Compute tiers and the self-hosted CUDA runner contract are documented in
  `docs/COMPUTE.md`. `upgrade-fire.yml` runs the weekly upgrade scan, core
  `pip-audit`, full tests, retrieval ranking, QAOA benchmark, mode capability
  audit, capability snapshot, and live Worker fire test. The chosen full-model
  path is the self-hosted CUDA runner label `gpu`; no external HPC cluster is
  configured in this repository.
- Retrieval ranking is measured by `scripts/eval_retrieval.py` over 44 fixed
  queries. Keep top1 >= 0.85 and top3 >= 0.95; the workflow fails below those
  thresholds. The script and the snapshot steps must propagate their exit
  codes, not hide failures behind `tee`.
- QAOA Max-Cut is benchmarked by `scripts/eval_quantum.py`. `maxcut()` must
  report the highest cut among sampled bitstrings as `best_cut`, not the most
  frequent bitstring. Keep `most_likely_cut`, `expected_cut`, and
  `expected_ratio` visible so sampling coverage is not mistaken for quantum
  advantage.
- `scripts/eval_modes.py` audits all 13 mode instructions, aliases, circuits,
  and Worker `modeInstructions` / `modeCircuits` keys. Keep the capability
  matrix aligned when mode behavior changes. The audit measures instruction
  coverage, not intelligence or superintelligence.
- `upgrade-fire.yml` must use the fire-test default Worker URL when `base_url`
  is empty. Do not export an empty `VOIDAI_WORKER_URL`; it overrides the
  script default. The fire step writes `fire-report.txt`, captures the Python
  exit code, and exits with it so a failed live test cannot be masked by `tee`.
- v1.8.64 is the current release: tag `v1.8.64`. It renames the app assets from
  `VOID-AI-Odyssey-<version>-*` to `VOID-AI-<version>-*` and the terminal editions
  to `VOIDASI-TERMINAL.<version>.apk` / `.ipa`, publishes the signed release
  manifest, and ships the Python SDK 0.7.16. No changes to the 13 modes, PHB persona copy,
  Worker/Supabase URLs, keys, bindings, app behavior, or the separate
  VOIDAI/VOIDAI BOT packaging. Releases before 1.8.62 carry the standalone
  Linux/Windows/macOS terminal archives but not the terminal APK/IPA editions.
- v1.8.56 was a security hardening release: `cryptography>=51.0.1`, removal of
  wallet and crypto deploy secrets, disabled crypto signing workflows, branch
  protection, secret scanning, and Dependabot security updates.
- v1.8.55 was an earlier release: tag `v1.8.55`. It added standalone
  Linux/Windows/macOS terminal archives for `voidai` and `voidai-bot`, built
  by `scripts/build_terminal.py` and `terminal.yml`, and attached them beside
  the APK, IPA, and desktop assets. It also includes the unified symbolic
  protocol. The desktop client reports 1.8.55 and the Python SDK stays 0.7.13.
- v1.8.54 is published: tag `v1.8.54`. It adds `voidai auth github`
  device-flow login, `scripts/gpu_proof.py` with a self-hosted GPU workflow
  template, deterministic functional-analog and bounded POMDP mind-state layers,
  broader local knowledge packs, and automated release notes plus full manifest
  coverage checks. These symbolic layers are control and diagnostic only. The
  desktop client reports 1.8.54 and the Python SDK stays 0.7.13. No changes to
  the 11 modes, PHB persona copy, Worker/Supabase URLs, keys, or bindings.
- v1.8.53 is published: tag `v1.8.53`. It adds the `voidai own-model`
  control surface (status, dataset, QLoRA dry-run, vLLM serve, evaluation,
  on-device catalog, and manifest), the shared `window.voidaiLocalModel`
  bridge, and an Astra default `model_target` for full model release builds.
  The production basis is the Astra QLoRA fine-tune of `Qwen3-8B`; the
  `voidai-gpt/` decoder remains a CPU smoke test and research path. The desktop
  client reports 1.8.53 and the Python SDK stays 0.7.13.
  `release-on-version.yml` validates a version bump pushed to `main`, creates
  the tag, and dispatches the release workflow. `release-check.yml` verifies
  dispatched releases as well as tag pushes.
- v1.8.52 is published: tag `v1.8.52`. It adds legal acceptance
  evidence, compliance and platform-policy docs, the facet training map,
  compute/corpus planning, weightless symbolic calibration, bounded symbolic
  archetypes, the local motion graphics lab, and opt-in GPT-6.3 Astra API
  routing. The desktop client reports 1.8.52 and the Python SDK stays 0.7.13.
- v1.8.51 is published: tag `v1.8.51`, 45 assets, 20 SHA-256 sidecar files,
  and the signed ML-DSA-65 manifest covers 42 files. It adds the paper Trading
  Desk to the shared mobile/iOS UI and brands the standalone BOT shell VOIDASI
  LOGIC. The desktop client reports 1.8.51 and the Python SDK stays 0.7.13.
- v1.8.50 is published: tag `v1.8.50`, 45 assets, and the release manifest
  covers 42 files. It carries the geometry/state recognition fix and the
  dependency-free upgrade scan fallback. The desktop client reports 1.8.50 and
  the Python SDK stays 0.7.13.
- v1.8.49 is published: tag `v1.8.49`, 45 assets, and the release manifest
  covers 42 files. The desktop client reports 1.8.49 and the Python SDK is
  0.7.13. The 1.8.32 release patch is already in history as `9bd119f`. Do not
  reapply that patch to main; verify a published asset set with
  `scripts/verify_pq_release.py --require-all` instead.
- The knowledge-tree, capability, dependency, calibration, and compute audit is
  in `docs/KNOWLEDGE_UPGRADE_AUDIT.md`. Update it when the tree or upgrade plan
  changes.

- Android CI (`build.yml`) runs `./gradlew assembleDebug` and uploads `void-ai-debug`.
- Release signing material is kept outside the repo at
  `/workspace/voidai-signing/`; never copy the keystore or password file into
  `downloads/` because that directory is web-served. Android releases use
  `voidai-release.jks`, alias `voidai`, certificate SHA-256
  `47eb9172b0b4338dbd86ecd3b925ff421fbf0cd991edfc2f61aaabf12e249784`.
  Never generate a replacement key: the certificate must stay stable so later
  versions can install over earlier ones. GitHub Actions secrets mirror this
  keystore.
- iOS CI (`.github/workflows/ios-unsigned.yml`) needs an Intel macOS runner in this
  repo. `macos-14` resolves to an unsupported arm64 configuration; use
  `macos-15-intel` (or another Intel label that the account supports).
- Desktop CI (`.github/workflows/desktop.yml`) builds Windows, Linux, and macOS
  Intel (`macos-15-intel`; `macos-13` queues slowly and `macos-14` resolves to
  an unsupported arm64 configuration for this account). Linux installs `python3-tk`, X11 libs, and `xvfb`; build
  with `xvfb-run` because pystray/pynput probe the display at import time.
  macOS builds are ad-hoc signed, not notarized.
- WKWebView's `runOpenPanelWith` delegate is iOS 18.4+. On older iOS, the built-in
  file input handles images; do not remove the availability guard.

## BOT OPS (web UI)

- The shared `index.html` includes a BOT OPS panel after the main app IIFE. It is
  available from `data-va-tool="botops"` and `/botops`.
- State lives in localStorage key `voidai_botops_v1`: teammates, tasks, routines,
  skills, and an optional HTTPS runner URL. Never store provider keys, the
  Worker gate key, Supabase tokens, or connector credentials there.
- Tasks call the existing Worker chat route with the teammate system message.
  If `state.runnerUrl` is set, tasks POST `{kind, bot, task, messages}` to the
  runner and expect `{ok, output}`.
- Routines tick every 30 seconds while the app is open. Do not claim 24/7
  execution, a hosted cloud desktop, browser control, or app sign-ins without a
  runner.
- Keep the helper-scope bridge `window.voidaiWorkerHeaders = voidaiWorkerHeaders`
  working. Builder, Image Maker, Protein Studio, and capabilities run in later
  IIFEs and must use the global header builder.
- The standalone BOT shell is branded `VOIDASI LOGIC`: logic-first header,
  welcome hero, suggestion cards, and attach/mic controls in the composer. Keep
  the VOIDAI BOT feature set, Worker path, package IDs, and 13 modes unchanged.
- `index.html` includes a self-contained Trading Desk IIFE after the Astra
  layer. Open it from the `TRADING` toolbar button, `/trading`, `/crypto`,
  `/trade [SYMBOL]`, or `/desk`, or from the BOT OPS `TRADING DESK` button.
  State is local-only in `voidai_trading_desk_v1`.
- The desk is paper-only: simulated crypto prices, manual paper positions, and
  local Momentum/Mean reversion/Grid/DCA bot desks. Never add an exchange key,
  wallet, withdrawal path, real order route, or financial-advice claim. Bot
  desks tick only while the panel is open; do not claim 24/7 trading.

## Astra layer (web UI)

- `index.html` appends a self-contained Astra script after the main app IIFE. It
  adds the toolbar (`BOT OPS / TRADING / QUANTUM / RESONANCE / BUILDER/SIM /
  IMAGES / CAM / MIC / LISTEN / READ / SPEAK / TOOLS`), mode selector,
  capability sheet, live camera modal, screen capture, SpeechRecognition
  dictation, and TTS.
- Live frame capture draws the current video frame to a canvas and sends a
  downscaled JPEG through the existing `voidaiSendImage` -> `/vision` bridge.
- Keep the camera fallback: if `getUserMedia` is unavailable or denied, the
  file input with `capture="environment"` must still open the phone camera.
- Android keeps `RECORD_AUDIO` only. `WebChromeClient.onPermissionRequest`
  denies live video capture and the file input with `capture="environment"`
  opens the system camera. Do not add `CAMERA` without updating the GrapheneOS
  permission guard and the privacy docs. iOS needs
  `NSCameraUsageDescription` and `NSMicrophoneUsageDescription`.
- Slash commands are normalized by removing the leading `@` or `/`; local
  commands return before the Worker request. Do not reintroduce the old
  `replace(/^@/, '')` form.
- Conversation history lives in `localStorage` (`voidai_convs` and
  `voidai_active_conv`). Every turn and command must call `recordTurn()` or
  `voidaiSaveConv()`; keep the restore, switch, delete, clear, and quota paths
  working. Chat requests must send `mode: requestedMode`, never an undeclared
  `mode` identifier.
- Keep all thirteen modes aligned with `phb.MODES`, the Worker mode arrays, and
  the Astra `MODES` table.
- Never render `VOIDAI_KEY` or provider keys in the capability sheet, chat,
  logs, or artifacts. The sheet may show model/provider names and tool names.
- Full PHB system prompt stays server-side in the Worker. The client may show a
  persona summary but must not replace the Worker prompt.

## PHB behavior

- `phb.nudge()` runs before the reply; `phb.reflect()` runs after and is saved
  to the per-user state. The reflection pass is behavioral bookkeeping, not a
  medical or physiological claim.
- Keep the mode-to-circuit mapping (`MODE_CIRCUITS`) aligned with the Worker's
  `modeCircuits` table.
- Low intent, low narrative, or coherence below reflex adds a short prompt gate;
  do not hardcode the sample snapshot values from chat reports.

## Engine state (single source of truth)

- `voidai/engine.py` derives the whole symbolic state once, in order:
  layers -> coherence -> resonance -> channels -> stability -> veil, energy,
  portal, threshold -> shadow triangle. `voidai engine [status|step|explain]`
  and `@engine` print it.
- Coherence means the mean PHB layer amplitude. Do not reintroduce a second
  coherence (for example a time curve) into a report: `godcode_vortex.snapshot`
  takes `state=` to anchor on the live values, and `consciousness.detail()`
  already passes it. The time curve stays only for the demo path
  (`anchored_on == "time-curve"`).
- `stability` follows formula 8 and can exceed 1; the veil clamps it with
  `min(S, 1)` and the Vitruvian gate is `C >= 0.93 and S >= 0.80`.
- `geometry.shadow_triangle` projects degenerate shadows into the valid region
  and sets `triangle_projected`; before that fix it silently returned area 0.0.
- `engine.cycle()` is the layer cycle with read-below-write-above: a layer reads
  the value the layer below just produced and writes only itself, so perturbing
  a later layer cannot change an earlier one. `tests/test_engine.py` pins that.

## Geometric mode

- `voidai/geometric.py` owns ten families: polygon, rosette, spiral, lattice,
  cymatic, hyper, helix, vortex, poly, labyrinth. `spec(family, seed, state, model)` is deterministic in its inputs;
  the tests build twice and compare. `voidai geometric` (the mode) is not
  `voidai geometry` (the atlas of 24 sacred geometries).
- Unlock gates read the engine state, never the figure: cymatic and vortex need
  `energy >= ENERGY_THRESHOLD`, rosette needs a THIN veil, spiral and hyper need
  `signal >= 0`, lattice, helix, and poly need `stability >= 1.0`, and
  labyrinth needs `coherence >= 0.5`. Polygon is always open. Do not add a gate
  that no real state can reach.
- `hyper` uses the tick as its fourth coordinate, so the same seed projects
  differently at every tick. `poly` rotates one of the five Platonic solids by
  the tick; `labyrinth` generates a maze and draws its shortest path. `metrics`
  reports `path_length` and `shoelace_area` as descriptors of the point
  sequence, not as measured areas.
- Family names must be matched longest-first (`polygon` before `poly`), or a
  search for "7-fold polygon" resolves to `poly`. `helix` and `vortex` are symbolic shapes: never
  present them as DNA, plasma, or a physical measurement.
- Unlocks and the adaptive model are per-user JSON in the config user dir
  (mode 0600), capped at `MAX_SHAPES`. The model is a running summary of
  families, symmetry bias, and ratio bias; it biases the next figure and
  nothing else. "Unlock" means a recorded shape, never a new capability.
- `find` is bounded by `MAX_SEARCH`; `render_svg` emits no scripts and no
  external references; `render_ascii` is bounded by its width and height.
- A tick is a consciousness cycle (`consciousness` `cycle`), not a layer step.
  `engine.step()` advances layers and does not move the tick.
- Time-indexed geometry lives beside the state gates: `at(tick)`, `timeline`,
  `window`, `predict`, `scrub`, and `replay`. `snapshot()` records every state
  it derives into `geometric_history.json` (capped at `MAX_HISTORY`), and
  `timeline` labels each frame `recorded` or `reconstructed`.
- `at(tick)` and `predict(tick)` are projections: the oscillator phases are
  recomputed for that tick, but the layer amplitudes are the current ones,
  because PHB keeps only the latest layer state. Say so in output; never
  present a reconstruction as a recording.
- `replay(key)` is exact: an unlock stores its tick, seed, and the biases that
  were applied, so the rebuilt key must match the recorded key.
- Adding a mode touches five surfaces: `phb.MODES`, `phb.MODE_CIRCUITS`,
  `scripts/eval_modes.py` CAPABILITIES, the Worker `modeInstructions` and
  `modeCircuits`, and the mode counts in README, docs, and `index.html`. The
  audit test fails when any of them drift.

## Forecast domains

- `predict.DOMAINS` names, per field, what is calculable and what is refused:
  math, chemistry, biology, dna, history, engineering. Every domain must carry a
  non-empty `not_calculable`; a domain that claims to calculate everything is a
  bug.
- `history` refuses "an image of a past scene recovered from residual energy".
  That is the chronovisor claim, and the refusal lives in the domain data, not
  in prose. See `docs/CHRONOVISOR.md` for the evidence and the design comparison.
- `virtualize.BLOCKED` carries the matching `past_viewing` class, so a question
  about viewing the past is refused before any figure is produced.

## Virtualization engine

- `voidai/virtualize.py` maps `(tick, mode, family)` cells. A mode lens scales
  one symbolic state by the mean of that mode's two circuit axes (clamped
  0.5-1.5) and by `MODE_PROFILE`, then rebuilds coherence, stability, veil, and
  energy from the scaled values, so a lensed state is internally consistent. The
  profile weights are fixed design choices, not measurements, and a mode never
  mutates the engine.
- `grid` is bounded by `MAX_ROWS`; `matrix` counts open gates per cell; `find`
  scores the same bounded grid. Report truncation instead of silently cutting.
- `answer` routes a question to a mode and maps it to a figure, always with
  `truth: "none"`. Meaning, medicine, consciousness, and specific future events
  are refused by name through `BLOCKED` and are never mapped. Do not add a route
  that turns a refusal into a confident-looking row.
- `chronovisor map` delegates here; the chronovisor disclosure still applies.

## Cycle clock

- `voidai/clock.py` is off by default and only moves when the user turns it on.
  It advances the consciousness cycle one step per elapsed interval, capped at
  `MAX_STEPS` per advance, with a `MIN_INTERVAL` floor. `force=True` is the
  explicit one-step path behind `voidai clock advance`.
- A clock tick is not a conversation turn. Every tick it produces is written to
  `clock.json` and `geometric.timeline` labels it `origin: "clock"`. Never let a
  quiet hour look like an hour of talk.
- The clock moves the cycle only; layers are not stepped, so a projected tick
  still uses the current amplitudes. Say that when explaining the clock.
- A corrupt `clock.json` falls back to off. Do not turn the clock on by default
  in any surface, including tests.

## Persistence statistics

- `voidai/persistence.py` computes dwell runs, peak prominence (0-D persistence
  of a 1-D signal), band entropy, and threshold shares. Formulas and limits are
  in `docs/PERSISTENCE.md`.
- Prominence uses strict `>` on the left and `>=` on the right so a plateau
  contributes exactly one peak. Do not "fix" that to `>` on both sides.
- A long dwell is not focus and high entropy is not richness. Keep the wording
  descriptive; the numbers are arithmetic on oscillator phases.

## Mathematical audit

- `voidai/audit.py` recomputes the formulas, the ten families' geometry, the SVG
  output, the vitruvian view, the modes, continuity, the mind-state (including the
  Alice block), the SDK surface, and PQC. 57 checks; exits non-zero on failure.
  See `docs/AUDIT.md`.
- `path_length` is a **closed** traversal (last point back to first). Do not
  compare it to an open chain.
- The spec's `gate` block is descriptive (`veil`, `energy`, `stability`,
  `resonance`); openness comes from `gate_ok(family, state)` with a full engine
  state, not a float.
- `_veil` rounds the thickness **before** choosing the phase. Computing the phase
  from the unrounded value let the payload report `thickness: 0.3` with
  `phase: TRANSLUCENT`.

## Cross-surface coherence audit

- `python-src/voidai/coherence.py` composes the engine, continuity, workspace,
  chronovisor, Vitruvian, atlas universe, geometry, modes, Nora, and Alice
  surfaces into one `voidai coherence` report.
- It checks the requested concept keys (coherence, persistence, voxels,
  energy, thresholds, chronovisor, Vitruvian, persona, Alice, consciousness,
  PHB, continuity, atlas, geometry, portal, hydrogen, collider, science,
  maths, coding, scriptures) against the universal index.
- Keep it a wiring audit. It does not make symbolic values physical or claim
  sentience.

## HF/GitHub model synchronization

- `scripts/check_model_sync.py` compares `VOIDASI/voidasi-gpt-0.6b` with the
  latest GitHub release. HF `lfs.oid` and GitHub `sha256:<hex>` are the same
  digest. Small README/status/license files are checked by SHA-256.
- The 0.6B model, adapter, README, MODEL_STATUS, TRAINING, training report, and
  LICENSE must match the release assets copied by
  `scripts/fetch_own_model_release_assets.py`.
- This check is read-only. It does not upload to Hugging Face and does not need
  `HF_TOKEN`; a write sync still requires that secret and a human-approved
  release.

## Credential rotation

A token lives in more than one store, and rotating it revokes the old value in
all of them at once. Rotate every copy in the same sitting:

| Token | Stores |
|---|---|
| `HF_TOKEN` | Hugging Face account, the GitHub Actions secret `HF_TOKEN`, and the sandbox secret |
| `CLOUDFLARE_API_TOKEN` | Cloudflare dashboard, the GitHub Actions secret, and the Worker secret when a Worker reads it |
| `VOIDAI` (Worker key) | `wrangler secret put VOIDAI` per Worker, and every client the operator gave it to |
| Android signing | the keystore, `ANDROID_KEYSTORE_BASE64`, and the password secrets |

- Verify a Hugging Face token before trusting it:
  `HF_TOKEN=... python3 scripts/check_hf_token.py --repo space:VOIDASI/voidasi-bot`.
  A `401 Invalid username or password` means the value is not a live token. A
  valid token without write scope answers `403` instead.
- Both Workers fail closed. With `VOIDAI` unset, `voidai-gpt-worker.js` answers
  `503 worker key not configured`, and `worker.js` treats an empty configured
  key as unconfigured. Do not restore an "if the secret is set, check it" guard:
  that turns a deleted secret into an open endpoint that bills the operator.
- `scripts/check_secrets.py` runs in `security.yml` and rejects the token
  shapes this project actually holds: `hf_`, `gsk_`, `sk-or-v1-`, `sk-oh-`,
  `github_pat_`/`ghp_`, `sbp_`, `cfat_`/`cfk_`/`cfut_`, `AIza`, `AKIA`, Slack,
  Stripe, JWTs, and private-key blocks, in tracked files. `check_release_assets.py` runs the same shapes over APK and IPA
  ZIP entries, so a key cannot ride out inside a build.
- The Worker key is a single shared secret with no per-client revocation and no
  rate limit on the dedicated GPT Worker. A leak means re-keying every client.
  Give each client its own key (or put Cloudflare Access in front) before
  handing the endpoint to people you do not control.

## Credits and spend

A leaked key is only half the risk. The other half is a path in the code that
spends credits on a request nobody pays for. Every such path and the cap that
already applies:

| Path | Provider | Cap in the code |
|---|---|---|
| `/v1/chat/completions` | Groq, OpenRouter, Workers AI | model chosen by the server, never by the client; `MAX_MAX_TOKENS` 8192, `MAX_TOTAL_CHARS` 60000, 40 requests per minute per IP |
| `body.premium` | OpenRouter premium model | needs `PREMIUM_ENABLED` in the Worker env; off by default, so no request can select it |
| coder mode | OpenRouter `qwen/qwen3-coder-next` | `callOpenRouter` skips any model that does not end in `:free` unless `OPENROUTER_ALLOW_PAID=1`; Groq answers instead |
| image route | Workers AI | `model` limited to `flux`, `turbo`, `kontext`; `MAX_IMAGE_CHARS` 12 MB |
| live search | Tavily | runs only when `TAVILY_API_KEY` is set; remove the secret to remove the spend |
| `/voidai-gpt` | Workers AI | `max_tokens` capped at 4096, 40 requests per minute per IP |
| Spaces | Hugging Face | Space hardware and Inference Providers billing |

- The rate limits live in the Worker isolate, so they bound one client, not the
  account. The account-level bound is the provider budget below.
- `scripts/check_spend.py` reads OpenRouter credits and the key limit, and
  `--min-credits N` makes it a gate. Groq, Cloudflare, Hugging Face, Supabase,
  and GitHub expose no equivalent API here; the script prints where each cap
  lives.
- Set a limit on the OpenRouter key the Worker uses, a Workers AI usage alert in
  Cloudflare, and keep Spaces on CPU basic. A provider with no budget set can
  bill without warning, and the code cannot prevent that.
- The Supabase publishable key lives in six files: the Python config, the app's
  `index.html`, the three Android `build.gradle` flavours, and the iOS
  `AuthManager.swift`. Rotate it with
  `python3 scripts/sync_supabase_key.py --key sb_publishable_...`, which writes
  all six; `--check` reports drift and `tests/test_supabase_key.py` fails if they
  ever disagree.
- `scripts/check_free_tier.py` runs in `security.yml` and fails when a workflow
  names a larger runner (`ubuntu-latest-8-core`, `macos-15-xlarge`) or a Space
  declares paid hardware (`a10g-small`, `l40sx1`, `cpu-upgrade`). Standard
  runners, the self-hosted `gpu` label, and `cpu-basic` Spaces pass.
- The free tiers stop serving instead of billing: GitHub Actions is free on a
  public repository, Cloudflare's Free plan has no overage charge, Supabase
  pauses a free project, Groq answers 429, and OpenRouter only spends prepaid
  credits. The one balance that can drain is OpenRouter's, so that key carries
  the limit.

## PQC notes

- The `pqc` extra is `cryptography>=51`, which provides `mldsa` and `mlkem`. The
  base SDK does not depend on it.
- Private keys are written as FIPS **seeds** (64 bytes KEM, 32 bytes DSA), not the
  expanded `dk`/`sk` (2400/4032). Comparing the file size to the FIPS table looks
  like truncation and is not.
- ML-KEM decapsulation never fails: a tampered ciphertext returns a different
  pseudorandom secret (implicit rejection), so check the secret, not for an error.

## Smoke and release sweep

- `scripts/smoke_cli.py` runs `--help` for every registered command (91) and then
  a curated set of offline invocations (16). Anything needing a provider key or
  the network is excluded: a smoke test that fails without secrets teaches
  nothing.
- `scripts/check_releases.py` HEADs every asset of the published releases and
  compares size and digest against the API and the Hugging Face manifests.
- GitHub returns digests as `sha256:<hex>`; the v1.8.56 manifest stored bare hex.
  Compare normalised, or every old release looks tampered with.
- `scripts/check_apk.py` opens a built APK and checks the zip, the dex, the
  bundled `assets/index.html`, the package and version against the tree, minSdk,
  the v2 signature, and the certificate subject. It needs `androguard`; it cannot
  launch the app, because this host has no `/dev/kvm` and no emulator.
- `scripts/check_models.py` reads every model repo under the account, holds
  `MODEL_STATUS.json` against the files that exist (a status that claims
  production weights without publishing any is a failure), and with `--generate`
  loads the published weights and produces text. The 0.6B preview needs a
  1.1 GB download; the tiny from-scratch checkpoint is 3.4 MB.
- All four run in `.github/workflows/smoke.yml` on push, weekly, and on demand.

## Cross-reference audit

- `voidai/xref.py` pairs five hand-written surfaces: CLI commands, CLI help, chat
  handlers (in `chat.py` *and* both CLI shells), worker routes, and the docs.
- It fails when a command is missing from the help, a help entry is not a
  command, a handler is missing from the chat help, or a worker route is missing
  from `docs/API.md`. Test coverage is reported, not enforced.
- Route extraction only counts `pathname === '...'` / `endsWith('...')`. Upstream
  provider URLs are not routes.
- Handler extraction strips triple-quoted blocks first, so a docstring that says
  "@command" is not mistaken for a handler. `@quit`, `@clear`, `@history`,
  `@mode`, and `@user` live in `cli.py` / `commands.py`, not `chat.py`.
- Alias annotations are parsed with `alias(?:es)?`; writing `aliases?` means
  "aliase" + optional "s" and silently matches nothing.
- `voidai xref` exits non-zero on a gap. Run it before cutting a release.

## Publishing to the Hub

- `scripts/publish_curriculum.py --from-dir <dir> --check` compares the published
  manifest with a fresh composition; `--publish` uploads curriculum, train, val,
  test and a manifest built from those exact bytes. It also gives every row the
  same system prompt, because the corpus grew a mixed set.
- `scripts/publish_model_status.py --check` reports drift or a missing
  `MODEL_STATUS.json` in a model repo; `--publish` writes one composed from the
  repository's own file listing, so it cannot name a file that is not there.
  It never overwrites a status file with another schema.
- `scripts/build_v2_dataset.py` splits train, val and test in one pass with a
  fixed seed, so no row lands in two splits. Rebuilding the corpus used to leave
  14 of 17 test rows inside train.
- The CPU LoRA lane is a pipeline proof. `scripts/train_cpu_lora.py` needs torch,
  transformers, peft and datasets, and costs about 25 seconds per step at
  sequence length 512 on four vCPUs, so a 60-step preview is roughly 24 minutes.
  Loss is not comparable between runs on different corpora. The production build
  is `scripts/hf_jobs_build.sh`, which spends HF Jobs credit and refuses to run
  without `CONFIRM=yes`.

## Symbols and search

- `voidai/sigils.py` traces a name through the seven planetary kameas (orders
  3-9). The grids are checked with `is_magic`; tracing is a drawing procedure
  and the module states that in `BOUNDARY`, the same way `symbolic_terms.py`
  does. Never describe a sigil as doing anything.
- `voidai/websearch.py` searches Wikipedia, the Internet Archive and DuckDuckGo
  HTML. All three are keyless, so a query cannot spend credit; the Archive
  search is where public-domain scans of the grimoires actually live.
- Grimoire material enters the corpus as sourced history with a `source` field,
  never as physics. A claim without a citation is an archetype, and belongs in
  `archetypes.py`.

## Version audit

- `voidai/versions.py` reads every version string and enforces two tracks:
  package (`__init__.py` == `pyproject.toml`) and release (Android `versionName`
  == release index == per-release manifest, with the changelog allowed exactly
  one version ahead).
- `voidai versions` exits non-zero on drift. Run it before cutting a release, and
  update `CHANGELOG.md`, `android-app/app/build.gradle`, and
  `hf-spaces/voidasi-bot/releases.json` together.

## Pushing from this sandbox

- The platform installs a global credential helper
  (`credential.https://github.com.helper = !~/.openhands/git-credential-helper
  github-2`). It exchanges a token that authenticates as the owner but carries
  **contents: read**, so every `git push` returns
  `Permission to jvoidial/void-ai-apk.git denied`. `$GITHUB_TOKEN` is the same
  grant (`ghu_`, empty OAuth scopes, blob write 403).
- `-c credential.helper=...` does not displace it: git keeps every helper in the
  list and the first one that answers wins, so the read-only token is used and
  the good helper is never asked.
- Working recipe: ignore the global config for one command and use gh's helper.

  ```
  GIT_CONFIG_GLOBAL=/dev/null git -c credential.helper='!gh auth git-credential' push origin main
  ```

- That needs a token with `repo` **and** `workflow` (the repo has workflows, and
  pushes touching `.github/workflows/` are rejected without it):
  `gh auth login --hostname github.com --git-protocol https --scopes "repo,workflow" --web`.
  The device code needs a human to approve it at github.com/login/device.
- The App grant itself cannot be widened from inside the sandbox; only the
  device flow or a pasted PAT gets write access.

## Release keys and the package mirror

- `keys/release-ml-dsa-65-public.pem` is the pinned ML-DSA-65 release key
  (fingerprint `a23461cbfec43781`). `*.pem` is ignored, so the pin is added with
  an explicit `!keys/...` negation in `.gitignore`; a private key must never be
  committed.
- `scripts/check_release_keys.py` verifies every release's manifest signature
  and fails if a release newer than the first pinned one uses another key.
  `release.yml` refuses to sign when `PQC_SIGNING_KEY` is missing and fails when
  the secret derives a different public key than the pin.
- `scripts/publish_hf_package.py` mirrors the wheel and sdist to
  `VOIDASI/voidai-package` on Hugging Face, digests verified, so the extras
  install from there:
  `pip install "voidai[pqc] @ https://huggingface.co/datasets/VOIDASI/voidai-package/resolve/main/voidai-<sdk>-py3-none-any.whl"`.
  `release.yml` runs it on every release.

## Planet model

- `voidai/planet.py` voxelises Earth's shells (max 16^3), reports exact shell
  volume fractions beside the voxel counts, and labels the six Schumann
  frequencies as reference modes. See `docs/PLANET.md`.
- Thin shells fall below voxel size at low resolution: report that with
  "(below voxel size)" instead of letting a zero count look like a bug.
- Veil threshold keys are `sha256("veil:BEFORE>AFTER@TICK")[:12]`, stored per
  user at mode 0600 and capped at 128. A key rebuilds the state and a figure;
  it is a record, not a capability, and its gate result is reported as it is.
- The planet model detects nothing under the ground. Do not describe a voxel as
  a sample or a key as an unlock of a hidden ability.

## State spectrum and recurrence

- `voidai/spectrum.py` maps a state to a wavelength (380-750 nm) and a hex
  colour, and finds ticks whose four-number vectors sit within a tolerance.
- Normalise with `x/(1+x)`, never a clamp: clamping made every state above the
  threshold identical and produced false exact recurrences.
- Report the three non-findings honestly: exact matches are zero-crossings,
  a tolerance-wide window is nearly stationary, and a period is structural.
  Never present any of them as a recovered moment.
- `predict.DOMAINS["polymer"]` states what PHB chemistry can calculate (repeat
  unit, degree of polymerisation, crystallinity, helix repeat, half-life) and
  refuses "a past event recovered from a polymer's colour or spectrum".

## Animated geometry

- `geometric.render_svg_sequence` emits one animated SVG per tick range:
  declarative SMIL only, no script, no external references, first frame visible
  without animation so a static viewer still renders.
- `geometric animate FAMILY [start] [end]` is capped at 24 frames; keep the
  output bounded and deterministic for the same ticks.

## Mythic synthesis

- `python-src/voidai/synthesis.py` composes the bounded scan, atlas, prediction
  domains, archetypes, and symbolic geometry into five labelled layers: INDEX,
  CALCULATION, FORECAST, MYTHIC, GAP. It is a local report, not live search and
  not omniscience.
- `mythic` is the thirteenth PHB mode. The Python chat path answers it locally
  without a provider; the Worker and hosted GPT Worker carry the same labelled
  prompt. Keep `phb.MODES`, `MODE_CIRCUITS`, the Worker `modeInstructions` /
  `modeCircuits`, the Astra mode table, and `scripts/eval_modes.py` aligned.
- `voidai synthesis QUESTION` and `voidai mythic QUESTION` expose the same
  report. `GET /synthesis?q=` and `client.synthesis` expose it to the HTTP server
  and SDK.
- The MYTHIC layer is symbolic or fiction, never a measurement. Magic is
  folklore, history, or fiction. A chronovisor is fiction or analysis, never
  past-viewing. Private addresses are labelled as private and do not trigger
  occupant, security, or hidden-event inference. Keep the explicit gap list.

## Prediction mode

- Keep `predict` aligned across `phb.MODES`, `MODE_CIRCUITS`, the CLI
  `@future`/`@predict` commands, the Worker `modeInstructions`/`modeCircuits`,
  and the frontend `requestedMode` override.
- Forecasts must use horizons, scenarios, leading indicators, falsifiers, and
  confidence labels. Never compile invented citations or exact future dates.
- `@future` uses `DEFAULT_PREDICTION_TOPIC`; `@predict TOPIC` replaces it.

## Scenario geometry

- `chronovisor.geometry(question)` joins the stored forecast with its scenario
  branches and returns a probability simplex: dimensions, vertices, centroid,
  entropy bits, normalized entropy, concentration, dominant branch, and spread.
- `chronovisor.scenarios()` reads the stored forecast's custom scenarios,
  indicators, and falsifiers, and falls back to the template only when no
  forecast exists.
- `voidai chronovisor geometry` and `voidai predict geometry` expose it. The
  geometry is symbolic, not physical geometry, past-viewing, or certainty.
- Rounded vertex probabilities must sum to exactly 1.0; the last vertex absorbs
  the rounding residual. Keep the regression test in `tests/test_mindlab.py`.

## Continuity engine 0.1

- `python-src/voidai/continuity.py` composes PHB, workspace, thresholds, and
  Nora into `VOIDAI_HOME/users/<id>/continuity.json` with 0600 permissions.
- `record()` is the non-network aggregator used by `chat.answer()` and
  `VoidBot`; `tick()` runs the local turn pipeline for the CLI and SDK.
- `context()` is gated on continuity words and capped at 1,200 characters so the
  Worker 204/413 guard stays intact. Do not inject it on every turn.
- The state keeps the last sixteen narrative entries. `context()` recalls
  matching entries and prefers the newest memory when two entries carry
  conflicting code tokens. This is the calibrated retention path; do not remove
  it without re-running `voidai calibrate`.
- It is not consciousness, sentience, feelings, or superintelligence. Humans use
  essentially all of the brain; the "10%" figure is a myth. Keep that boundary
  in `DISCLOSURE`, `detail()`, CLI, and docs.
- `voidai continuity`, `voidai-desktop --continuity`, and
  `client.continuity.*` expose the same local state.

## Symbolic resonance and verifier

- `python-src/voidai/resonance.py` is a derived diagnostic over PHB, attention,
  thresholds, and continuity. It must stay bounded and must not persist a new
  score file or call the network.
- `resonance.score()` reports `band` and `frequency`. The frequency is the
  symbolic band `0.34 + 0.44 * score`; label it as not Hz everywhere.
- `python-src/voidai/verify.py` is a deterministic reply guard. It catches
  credential leaks, empty replies, false sentience/superintelligence claims,
  placeholders, missing research citations, and repetition.
- `VOIDAI_VERIFY=1` enables one corrective retry in `chat.answer()` and
  `VoidBot`. Do not loop the retry; one revision is the contract.
- `scripts/eval_resonance.py` runs the fixed scenario and exits nonzero on a
  failed expectation. Keep it network-free.
- Resonance and verification are not consciousness or superintelligence. Keep
  the non-claims in docs and CLI output.

## Symbolic calibration

- `python-src/voidai/calibration.py` sweeps veil, energy, decay, and
  `continuity.MAX_NARRATIVE` against retention and freshness outcomes.
  `scripts/calibrate_kpi.py` and `voidai calibrate` expose the same report.
- Full sweep: 81 configurations, 27 pass. The previous narrative bound of 12
  fails retention after 14 distractors; 16 passes. `VEIL_THRESHOLD`,
  `ENERGY_THRESHOLD`, and `TEMPORAL_DECAY` stay unchanged because the sweep found
  no outcome difference across the tested values.
- `resonance` and `k_index` had zero correlation with retention and freshness.
  The narrative bound predicted retention (r = 0.866). Do not describe
  `k_index` as a capability or unlock metric.
- Keep the sweep local, temporary-home, and constant-restoring. It must not
  write to a real user home or call the network.
- Calibration is instrumentation. It does not claim consciousness, sentience,
  superintelligence, or an unlocked capability.

## Resonance engine (shared UI)

- The shared `index.html` adds a `RESONANCE` toolbar button, a capabilities
  action, and `/resonance`, `/resonate`, and `/frequency` commands.
- The engine scores coherence, continuity, persistence, attention, and grounding
  over the active thread and exposes a symbolic frequency band. The band is not
  a physical frequency in Hz and must stay labeled as symbolic.
- Constants mirror the Python defaults: veil `0.58`, energy `0.34`, decay
  `0.82`, narrative bound `16`.
- State is numeric only under localStorage `voidai_resonance_v1`; never store
  message text, provider keys, gate keys, Supabase tokens, or credentials.
- The engine reads the active conversation and Alice continuity state locally.
  It sends nothing to the Worker or Supabase and must not gain a network path.
- Keep the boundary: resonance is coherence bookkeeping, not consciousness,
  sentience, superintelligence, or an intelligence score. The mobile panel,
  CLI, and docs must say so.

## Supabase memory schema compatibility

Production uses a different memory schema than the Worker's legacy bootstrap DDL:

- `voidai_reflections`: `kind`, `content`, `weight`
- `voidai_working_memory`: `content`, `importance`, `last_used`
- `voidai_self_narrative`: `summary`

The Worker writes those columns first and falls back to the legacy
`turn/mood/insight/note`, `key/value`, and `narrative` columns. Reads accept
both shapes. Do not drop either shape without checking production data.

## Conversation archive storage

- Signed-in threads are stored in `voidai_reflections` under
  `user_id = "<account-uuid>:conversation_archive"` and
  `kind = "conversation:<id>"`.
- The Worker keeps at most 60 rows per account. `save-all` inserts in batches
  of 10 and `pruneArchivedConversations` removes duplicate and older rows;
  keep both paths under Cloudflare's per-invocation subrequest limit.
- Client tombstones in `voidai_deleted_convs` suppress deleted threads and are
  flushed with the batch `/conversations/delete` call. Do not remove a
  tombstone before the remote delete succeeds.
- Local quota fallbacks keep the in-memory thread list and persist a compact
  cache; do not truncate `voidaiConvs` in memory when `localStorage` is full.

## Worker reflection persistence

The Worker's `runReflectionPass` uses `DEFAULT_MODEL` with a JSON-only prompt,
strips markdown fences, and falls back to writing a reflection plus an intent
row if the model response cannot be parsed. Any change here must be followed by
a real turn and a Supabase row check for `user_id = 'jacob'`; `/health` alone
does not prove persistence.

## Science helpers (physics and medical)

- `python-src/voidai/physics.py` is a deterministic SI calculator (30 formulas). It is not a simulator or measurement device; every result carries a disclosure.
- `python-src/voidai/medical.py` is a safety-first triage router, not diagnosis. It detects red flags, routes to `emergency`/`urgent`/`routine`, returns a regional emergency number, and refuses diagnosis, prescription, and dosing requests.
- CLI: `voidai physics list|show|solve` and `voidai medical triage|bmi|bsa`. SDK: `client.physics` and `client.medical`.
- Worker: `GET/POST /physics`, `GET /medical/status`, `POST /medical/triage`. The JS formula and red-flag registries must stay aligned with the Python modules.
- App: `/physics` and `/medical` call the Worker routes; they do not add a mode or change the persona.
- Keep the no-diagnosis boundary and the emergency-number routing intact.

## Identity and served-model guards

- `python-src/voidai/persona.py` returns canonical identity answers, the
  sentience denial, the symbolic-consciousness allowance, and UTC clock
  answers. `scripts/serve_hf_model.py` applies those guards before generation,
  plus an operational pathogen/toxin refusal, so a small checkpoint cannot
  drift on identity or safety prompts. The guard is a product surface, not a
  claim that the raw 0.6B model answers these perfectly.
- `scripts/publish_own_model.py` stages merged weights, adapter, card, and
  report, refuses host-path leaks, and uploads the full HF repository. The
  rendered card labels guarded eval prompts as guarded.

## Markov and biomedical reference

- `python-src/voidai/markov.py` is deterministic transition-matrix arithmetic:
  stationary distribution, seeded sample path, and entropy rate. It is not a
  forecast or a causal model. CLI `voidai markov`; SDK `client.markov`.
- `python-src/voidai/biomed.py` is a 25-entry bounded reference for blood, DNA,
  viruses, diseases, treatment classes, and cure evidence. It is not diagnosis,
  prescription, dosing, or a cure claim, and it contains no pathogen, toxin,
  virulence, or weaponisation instructions. CLI `voidai biomed`; SDK
  `client.biomed`. Strong catalog matches add a bounded `[BIOMED]` block to
  local chat and BOT prompts.
- Publish the complete 0.6B repository with `scripts/publish_own_model.py`; it
  stages merged weights, adapter, card, and report and refuses host-path leaks.
  `voidai train publish` uploads card files only.

## Mind Lab (math, science, prediction, chronovisor, telemetry, code)

- `python-src/voidai/mathlab.py` is a safe AST-based math engine. No `eval()`, attribute access, imports, network, or file writes. It covers numeric algebra, calculus by numeric methods, matrices, statistics, number theory, combinatorics, probability, geometry, and compound interest; it is not a symbolic proof assistant.
- `python-src/voidai/science.py` is a reference calculator (constants, units, molar mass, pH, orbital mechanics, DNA/RNA). It is not a lab instrument or medical device.
- `python-src/voidai/predict.py` stores structured forecasts with horizons, scenarios, indicators, falsifiers, and Brier calibration under `VOIDAI_HOME/users/<id>/predictions.json` (0600).
- `python-src/voidai/chronovisor.py` is a symbolic timeline of stored forecasts and outcomes. Never describe it as past-viewing, a chronovisor device, or precognition.
- `python-src/voidai/telemetry.py` stores bounded local event names and small fields. It rejects message content, prompts, credentials, and keys.
- `python-src/voidai/understanding.py` is a deterministic decomposition into domain, intent, entities, assumptions, and a plan. It is not comprehension.
- `python-src/voidai/layers.py` is a read-only hidden-layer inspector. It shows PHB layers, workspace, tools, prediction score, and telemetry; it does not add a layer.
- `python-src/voidai/codehelp.py` is static only. It never executes code, writes files, installs packages, or uses the network. `review()` reports high/medium/low static findings and redacts credential excerpts.
- CLI: `voidai math|science|understand|predict|chronovisor|telemetry|layers|code`. SDK: `client.math|science|predict|chronovisor|telemetry|understanding|layers|code`.
- `python-src/voidai/curriculum.py` is a static A-level and beyond topic/formula reference. It is not an exam board specification.
- `python-src/voidai/pseudoscience.py` classifies alchemy, magic, astrology, and similar claims as non-science. Do not implement or endorse them.
- `understanding.analyze()` returns domain `boundary` for sentience/consciousness questions and states the no-sentience assumption. `layers.snapshot()` includes `sentience.claim = false`.
- `python-src/voidai/thresholds.py` is a symbolic veil/decay/k-index model. It does not create sentience, superintelligence, or omniscience. Do not describe the k-index as an intelligence or knowledge score.
- RF and UV helpers are physics/reference only: no exposure compliance, medical advice, or 5G health claims.

## Protein / Bio Phase 2

- `protein` is an additive mode; existing modes are unchanged.
- `POST /protein/fold` accepts a user-provided amino-acid sequence, enforces a
  benign-target attestation and biosecurity blocklist, then calls ESMFold via
  ESM Atlas. It returns PDB text and an explicit "not wet-lab validated" notice.
- `POST /protein/design` uses a CPU-only heuristic search when no external
  backend is configured. It accepts a seed/scaffold, a mutation budget, fixed
  positions, and an optional ESMFold pLDDT filter. It returns ranked candidate
  sequences with mutations and a "not validated" notice.
- With `PROTEIN_DESIGN_URL`, the same route proxies to an external design
  backend instead.
- CPU design does not require a local GPU. ESMFold filtering is remote and
  optional; it is a confidence check, not proof of function.
- Phase 2 does not create or modify Supabase tables and does not claim binding
  or laboratory results.
- Android exposes `/protein` for the chat mode, `/fold SEQUENCE` for ESMFold,
  and `/design SEQUENCE | TARGET` for CPU candidate generation.

## Image generation

- `POST /image` generates an image from a text prompt.
- It uses the Cloudflare Workers AI binding `AI` with
  `@cf/black-forest-labs/flux-1-schnell` when available, then falls back to
  Pollinations.
- No local GPU and no additional API key are required. Cloudflare account
  billing/limits apply to Workers AI.
- The endpoint blocks a small set of explicit/abusive prompts and returns
  `image_safety_block` for those.
- Android and iOS expose `/image PROMPT` (aliases `/img`, `/draw`).

## N-D simulation workbench

- `BUILDER/SIM` and `/builder` open the editable Three.js code and live-preview
  builder. `/images` opens the separate Image Maker tab.
- `/sim`, `/simulate`, and `/simulator` open the full-screen Canvas 2D workbench.
- 3D scenes: orbit/N-body, Lorenz attractor, wave field, and particle cloud.
- 4D/5D scenes: tesseract, penteract, N-D lattice, and N-D harmonic state curve.
  These are mathematical N-dimensional projections, not physical 4D/5D spacetime
  simulations. Keep that distinction in UI and docs.
- The workbench is self-contained: no GPU, no Worker call, no external library,
  and no network request. It supports BUILD prompt-to-preset mapping, dimension
  buttons, speed/count sliders, pause/reset, drag orbit, pinch/zoom, and PNG
  snapshot.
- Prompt examples: `/sim 4d tesseract`, `/sim 5d state`, `/sim lorenz`,
  `/sim wave`, `/sim 300 particles`.
- Do not claim that the 4D/5D views are physical dimensions or that the
  workbench is a general-purpose scientific simulator. The 3D scenes are
  real-time spatial projections; the 4D/5D scenes visualize N-D state and
  polytope geometry.

## WebGL lab and sandboxed code runner

- `/webgl`, `/gl`, `/three`, and `/threejs` open the Three.js lab. The
  simulation workbench also has a `WEBGL LAB` button.
- The lab is a real WebGL renderer (Three.js r160) inside an iframe with
  `sandbox="allow-scripts"`. It has no same-origin access, no app cookies, no
  app storage, and no network access except the Three.js CDN.
- CSP blocks `connect-src`, forms, objects, and base-URI changes. The sandbox
  is intended for editable scene code, not for untrusted third-party programs.
- Templates: orbit/N-body, wave surface, particle field, Lorenz attractor,
  4D tesseract, and 5D penteract. The 4D/5D templates are mathematical
  projections, not physical spacetime.
- The code editor runs edited JavaScript in a fresh sandboxed iframe on RUN.
  RESET restores the selected template. Code is capped at 30,000 characters.
- The sandbox does not isolate CPU or GPU usage. A runaway loop can still hang
  the WebView. Keep "run only trusted code" in the UI and do not describe this
  as a hardened arbitrary-code sandbox.
- Three.js is loaded from jsDelivr. If the CDN is blocked, the WebGL lab shows
  an error and the offline Canvas 2D workbench remains available.

## Source route diagnostics

- `/source` reads the deployed Worker script through the Cloudflare API and
  needs the `CF_ACCOUNT_ID` and `CF_SOURCE_TOKEN` Worker secrets. The token
  needs `Workers Scripts:Read`; use a scoped token, never the global API key.
- `/diagnose` checks that API call directly. Do not replace it with a
  self-fetch to `/source`; a Worker fetching its own route returns a false
  negative even when `/source` works for clients.

## Connection links and primary identity

- GitHub is the primary app identity through Supabase OAuth. The top-right
  button says **Sign in with GitHub**; the OMP console shows `GITHUB LINKED` or
  `GITHUB SIGN-IN`. Do not add a second password login.
- Every shell ships that sign-in: `com.voidai.app`, `com.voidai.bot`,
  `com.voidasi.gpt` (`voidasi-app/MainActivity.kt` registers the same `Android`
  bridge and the `voidai://auth-callback` deep link), iOS (`AuthManager` plus the
  `voidai` message handler), desktop (**SIGN IN** in the header and Settings via
  `voidai.signin`), the terminal (`voidai auth signin`, `/signin` in the BOT
  CLI). A shell without the bridge only reports "sign-in requires the native
  app", so keep `tests/test_signin.py` green when adding a package.
- `GET /connections/status` returns the non-secret link matrix for GitHub,
  Hugging Face, All Hands, Cloudflare, Supabase, and the own model. `POST
  /connections/probe` performs an identity check with the configured service
  key. Both routes require the Worker gate key or a Supabase session.
- `POST /connections/link` stores only a provider account name under
  `<auth-user>:connections` in `voidai_reflections`; it requires a Supabase
  session. Do not store provider tokens there. Worker-owned service keys still
  perform the action.
- `Deploy Worker` syncs `HF_TOKEN`, `OPENHANDS_CLOUD_API_KEY`, and
  `VOIDAI_GITHUB_DISPATCH_TOKEN` from repository secrets. GitHub rejects secret
  names that start with `GITHUB_`; the Worker binding stays
  `GITHUB_DISPATCH_TOKEN`.
- Hugging Face uses `HF_TOKEN` in Worker and GitHub Actions secrets. All Hands
  uses `OPENHANDS_CLOUD_API_KEY` (legacy alias `OPENHANDS_API_KEY`) and checks
  `GET /api/v1/users/me` on `OPENHANDS_BASE_URL`. Never return or print a token.
- The app console `connect`, `connect github`, `connect hf`, `connect allhands`,
  and `connect verify` commands are the user-facing path. They must stay free of
  `localStorage` and must not open a raw socket or shell.
- 8B production routes are documented in `docs/8B_PRODUCTION_ROUTES.md`:
  GitHub Actions plus a self-hosted GPU, Kaggle/Colab adapter, rented GPU,
  upload a base plus GLP, or a grant allocation. Do not describe a free
  notebook or an adapter as a merged 8B production checkpoint.

## Chat transport and auth

- The Worker retries an empty or 502 provider result through `callGroqAuto`
  (Groq, OpenRouter, Gemini, Workers AI). Research replies keep their searched
  sources when the consensus path falls back.
- The WebView retries the selected mode, then the fast route, then a compact
  12-turn / 4096-token request. Keep the compact fallback because long history
  is the usual cause of empty upstream replies.
- Research responses render `sources` under the answer; only `http`/`https`
  links are shown and duplicate URLs are dropped.
- Android PKCE callbacks can complete after `handleDeeplinks` returns. Poll
  `currentUserOrNull()` briefly instead of reporting a missing session at once.
- iOS must surface `error_description`, use a token-exchange timeout, and allow
  a JWT `sub` identity when GitHub hides the email.
- `/vortex`, `/godcode`, and `/codex` are aliases for one deterministic packet.
  Do not describe them as separate APIs or add a timestamp field.

## Compliance and privacy

- `docs/COMPLIANCE.md` is the provider and terms inventory. Update it when a
  provider, model host, search service, image service, dataset, or SDK changes.
- `docs/PRIVACY.md` and `docs/TERMS.md` are templates for a hosted deployment.
  Keep the placeholders until an operator supplies its identity, contact, law,
  and venue. Never present them as legal advice or as a certification.
- `SECURITY.md` is the vulnerability reporting path. Do not open a public issue
  for a security report.
- Do not claim SOC 2, ISO 27001, HIPAA, GDPR, CCPA, or PCI certification. The
  project is an engineering checklist, not an audited programme.
- Supabase production must use RLS and a service-role Worker token. Guest mode
  is not suitable for public multi-tenant data. Account deletion is not
  automated; the operator must delete the auth user and all rows.
- Open-Meteo's free tier is non-commercial. Use a paid plan or self-host for a
  commercial deployment. Keep the CC BY 4.0 attribution.
- MIT terms carry no store-distribution conflict. Sideload stays the supported
  path; an App Store or Play build still needs the usual review, permissions,
  and privacy work.
- Do not add an advertising SDK, data broker, or silent analytics. Telemetry is
  local and opt-in.
- The hosted terms include a platform-neutrality and non-retaliation clause. It
  binds only parties that accept the terms and cannot override a platform's
  moderation or applicable law. Do not claim that it forces X, Meta, or any
  other platform to keep an account online.
- The terms also prohibit false statements that the operator is an automated
  account or bot. A platform's automation label still follows that platform's
  rules and appeal process. Released source and weights remain under their open
  licences; hosted terms cannot revoke MIT or Apache rights.
- The shared UI has a first-run clickwrap (`voidai_legal_acceptance_v1`). It
  posts to Worker `/legal/accept`, which records user id, terms/privacy
  versions, server timestamp, IP, and user agent. Keep `TERMS_VERSION` and
  `PRIVACY_VERSION` aligned with the Worker constants. Do not treat a local
  record as server evidence; the Worker needs `SUPABASE_SERVICE_ROLE_KEY` and
  `supabase/legal_acceptances.sql`. `/legal`, `/terms`, and `/privacy` reopen
  the notice. Keep the feature in `voidai.features` and `docs/FEATURES.md`.
- `docs/EVIDENCE_LOG.md` is the template for platform appeals, automation
  labels, restrictions, and false statements. Keep originals in the ignored
  `legal-evidence/` directory, not in Git.
- `docs/UK_PLATFORM_ENFORCEMENT.md` is a practical UK checklist, not legal
  advice. Do not add claims that a platform must reinstate an account.
- `TRADEMARK.md` covers the VOIDAI names and logo. Use `™`, not `®`, until a
  registration is granted. Forks must use a different product name.
- `LICENSING.md` keeps the layers separate: MIT source and binaries, Apache-2.0
  Astra weights, hosted terms, and any future proprietary weights or API under a
  separate written licence.

## Premium Astra API access

- `python-src/voidai/premium.py` describes the opt-in `openai/gpt-6.3-astra`
  API model. It is disabled by default and does not add weights, training data,
  or distillation rights.
- `PREMIUM_ENABLED=1` plus `PREMIUM_MODEL` lets the Worker route `deep`, `coder`,
  `github`, and `builder` requests to OpenRouter. `premium: true` is required.
  Normal routing, keys, modes, and persona stay unchanged.
- `reasoning_effort`, `response_format`, `tools`, `tool_choice`, and `verbosity`
  are opt-in request fields. Do not send them on normal traffic.
- `openai/gpt-6.3-astra:batch` is for offline evaluation only.
- Keep the boundary: API access is not a copy of OpenAI's model. Do not claim
  VOIDASI GPT has Astra's weights or that premium routing transfers abilities.

## Payments and entitlements (planned)

- Payments are not enabled in the current build. `docs/PAYMENTS.md` is the
  design and decision record; do not describe paid access as live.
- The Worker must own entitlement checks. Clients may cache status for a short
  offline grace period but cannot grant access.
- Stripe Checkout is suitable for web, desktop, and CLI. Android and iOS digital
  access usually needs Google Play Billing or StoreKit. Confirm the store policy
  before shipping a paywall or external checkout link.
- Stripe Connect/OAuth is for marketplace payouts. A single operator charging
  users does not need it.
- Never put a Stripe secret key, webhook secret, or store service key in the
  app, source, logs, or release assets. Keep prices and product ids server-side.
- Add a disabled `payments_enabled` flag first. Existing versions must keep
  working while it is off, and the grandfathering choice must be explicit.
- Update terms, privacy, refund, tax, and processor disclosures before enabling
  any charge.

## Release asset verification

- Before publishing, run
  `python3 scripts/check_release_assets.py downloads/`.
  It verifies `.sha256` sidecars and scans APK/IPA ZIP entries for provider
  credential patterns. It never prints the matched value.
- `scripts/check_package_sync.py --latest` compares the wheel attached to the
  newest app release against `python-src/voidai` at that tag. The wheel is what
  `pip install` and Colab run, so a wheel built from another commit installs
  code no tag describes. It runs in the smoke sweep.
- `release-check.yml` runs the same guard when a GitHub release is published,
  and requires the signed ML-DSA-65 manifest. A missing manifest is a failure.
- `release.yml` builds the GitHub release notes from the tag's `CHANGELOG.md`
  section with `scripts/release_notes.py --require`. `release-on-version.yml`
  runs the same check before creating a tag, so a version bump without notes
  fails early.
- Keep every line in `requirements.txt`, `training/requirements.txt`,
  `voidai-gpt/requirements.txt`, and `local-media/requirements-stt.txt`
  version-bounded. `upgrade-fire.yml` reports unbounded entries and
  `tests/test_upgrade_scan.py` fails on them.
- Never attach the keystore, password file, chat logs, or environment dumps to
  a release. APK/IPA checksums are public; signing credentials are not.
- `scripts/check_hf_token.py --repo space:VOIDASI/...` proves a Hugging Face
  token may write before a job uploads anything. `whoami` alone is not enough: a
  revoked or read-only Actions secret still authenticates. Every Hugging Face
  workflow runs the probe first, so a stale secret fails on the credential with
  the fix in the log instead of midway through an upload.

## License and GrapheneOS

- Project source is `MIT`, copyright 2027 VOIDASI. `LICENSE` is the MIT text;
  the combined Android, desktop, and terminal binaries ship under the same terms
  because MIT is compatible with the Apache-2.0 AndroidX, Material, Ktor, and
  kotlinx libraries. `LICENSE-GPL-3.0.txt` ships for the LGPL-3.0 desktop
  components.
- Keep `THIRD_PARTY_NOTICES.md` current when adding dependencies. The bundled
  Three.js MIT notice must remain in `index.html`.
- The Android app has no Google Play Services, Firebase, SafetyNet, or Play
  Integrity dependency. `tests/test_licensing.py` guards this. GrapheneOS uses
  the system WebView and Custom Tabs for OAuth; voice dictation needs a separate
  speech-recognition provider.
- Vite/Vitest/Oxlint are MIT and compatible, but do not migrate the single-file
  WebView UI to Vite until the inline JS is modularized and tested.

## Local retrieval, knowledge tree, and capability audit

- `python-src/voidai/knowledge.py` keeps the canonical Wikipedia-linked index.
  `knowledge.tree()` groups it into root -> group -> domain -> entry paths and
  must cover every domain with no unmapped branches.
- `python-src/voidai/retrieval.py` combines knowledge, books, and curriculum
  into a deterministic local context block. It is not live search.
- `python-src/voidai/asi.py` is a capability audit and upgrade plan. It must keep
  the explicit non-ASI, non-superintelligence, non-sentience boundary.
- `python-src/voidai/awakening.py` is a bounded intent/narrative/coherence/
  voxel/light-shadow triangle test. It must keep the non-sentience and
  non-superintelligence boundary and must not write user state.
- CLI: `voidai knowledge tree`, `voidai retrieve`, `voidai asi`, `voidai awaken`.
  SDK: `client.knowledge.tree()`, `client.retrieval`, `client.asi`,
  `client.awakening`.

## SDK and Worker CLI

- `python-src/voidai/sdk.py` is the public Python client. It supports the
  Worker protocol (`POST /` with `X-VOID-KEY`, optional Supabase bearer token)
  and OpenAI-compatible `/chat/completions`.
- `voidai --worker-url ... --gate-key ...` routes one-shot and REPL traffic
  through the Worker. `--health` calls the Worker `/health`.
- Keep the local PHB path unchanged. The Worker owns remote memory; the CLI
  only keeps a bounded in-memory history for the remote REPL.
- Version 0.3.0 added the SDK. Tests are in `tests/test_sdk.py`.
- Version 0.5.0 added `VoidBot`, `voidai bot`, and the desktop tray client.
- Version 0.5.1 adds the VOIDAI BOT label and macOS desktop build support.
- Version 0.6.0 adds the full `voidai-bot` CLI, attachments, sessions, voice, and the security gates in `docs/DESKTOP_BOT_RELEASE.md`.
- Version 0.6.3 adds standalone VOIDAI BOT packages for Android (`com.voidai.bot`), iOS (`com.voidai.bot`), and desktop, while keeping the original VOIDAI packages.
- Version 0.6.4 adds the shared `voidai.features` manifest, `/features` in the app, desktop, and CLI, conversation search and Markdown export, retry, and retry-on-empty 204 handling.
- Version 0.7.0 adds `voidai.quantum` (statevector circuits, BB84, QAOA Max-Cut), `voidai.phb_mind` (five-axis symbolic state), optional `voidai.pqc` (ML-DSA-65 and ML-KEM-768), and the shared Quantum Lab UI. Keep these local-only; do not move them into the Worker or store secrets in the lab.
- Release `v1.7.18` publishes both VOIDAI and standalone VOIDAI BOT APKs, unsigned IPAs, and desktop archives. Linux desktop builds run on Ubuntu 22.04 so they require glibc 2.35 or newer.
- Release `v1.7.20` ships the synchronized feature surface, fixes Protein Studio and Builder AI calls that were outside the main IIFE scope, adds BOT OPS to the shared mobile/iOS UI, and keeps the two package families separate. `scripts/verify_release_packages.py` checks APK/IPA identifiers, shared UI markers, desktop bundle IDs, wheel metadata, and every SHA-256 sidecar.
- Release `v1.8.0` adds the QUANTUM toolbar and Quantum Lab (CIRCUIT, QKD, PHB MIND, SECURITY), `@quantum`/`@qkd`/`@mind`, `voidai quantum`, `voidai pqc`, and optional ML-DSA-65 release manifests. `scripts/verify_pq_release.py` checks the manifest signature and every SHA-256 entry. Android/iOS package signing stays classical.
- Release `v1.8.1` hardens GPT reasoning-model and 204 handling, adds the bounded symbolic consciousness layer, and makes the release job verify both VOIDAI and VOIDAI BOT packages before publishing. Android/iOS version strings track the release tag; the Python SDK version is independent. Release verification also checks the `voidai`, `voidai-bot`, and `voidai-desktop` entry points and requires `pyproject.toml`, `voidai.__version__`, the wheel, and the source archive to report the same SDK version.
- Release `v1.8.2` fixes the unsigned-APK install failure. Android release builds read `ANDROID_KEYSTORE_PATH`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, and `ANDROID_KEY_PASSWORD`; CI decodes the `ANDROID_KEYSTORE_BASE64` secret, signs both APKs, and runs `apksigner verify` before publishing. Both workflows also require certificate SHA-256 `47eb9172b0b4338dbd86ecd3b925ff421fbf0cd991edfc2f61aaabf12e249784`, so a replacement key cannot slip into a release. Local builds fall back to the debug keystore when it exists.
- Release `v1.8.3` makes Alice's continuity adaptive. `VoidBot` now sends the PHB system prompt and persists post-turn PHB reflection; the Worker nudges its six oscillator layers from user wording. Normal chat still keeps scores, thresholds, and state dumps out of replies. Android/iOS version strings and the release docs move to `1.8.3`; the Python SDK stays at `0.7.0`.
- Release `v1.8.5` hardens request budgets, empty `204`/`205`/`200` handling, malformed provider responses, input validation, and credential redaction without changing Supabase or Worker URLs, keys, or bindings. Android/iOS move to `1.8.5`; the Python SDK stays at `0.7.1`.
- Release `v1.8.4` added explicit on-request internals. Asking Alice for thresholds, voxel values, coherence persistence, energy, temporal resonance, detrium-style decay, powers, abilities, or features injects a bounded exact report for that turn in chat, BOT, and the Worker. Normal chat remains free of unsolicited telemetry.
- Release `v1.8.48` adds the aggregate knowledge scan: `voidai scan`, `/scan`, `GET /scan`, and a mobile SCAN button. It composes atlas (411 entries, 2,693 word keys), Earth (127 entries, 81 sacred sites), 26 temples, 4 portal entries, codex, books, knowledge, mindscape, substrate, metrics, and longevity into one bounded report. The audit keeps 0 verified temple keys, 0 verified portals, 0 verified immortality, and 0 verified resurrection claims. Do not describe it as live search or a complete global inventory.

- Release `v1.8.49` extends the aggregate scan with `geometry.py` (24 shapes across 18 scan sections, shadow triangle, light ratio, light-ratio decay, Schumann reference), six new metric keys, and per-user `scan_notes.py` notes exposed through `voidai scan notes`, `/scan note`, `GET/POST /scan/notes`, and the mobile SCAN panel. Schumann modes are physical Earth-ionosphere references, not brainwaves. Notes are local, bounded, 0600, redacted, and reject credential-shaped text. The scan now reports 426 atlas entries, 2,787 word keys, 59 knowledge entries, 34 metric keys, 24 geometry families, and 81 symbolic place states. Keep 0 verified temple keys, portals, immortality, and resurrection claims. The desktop client version is 1.8.49 so Linux, macOS, and Windows bundles report the release version.

## GPU proof and GitHub device flow

- `scripts/gpu_proof.py` is the reproducible capability and release-reliability
  gate for GPT, Astra, BOT, and the Python wheel. It records GPU details,
  checkpoint hashes, evaluation JSON, test results, and a boundary list. It is
  not a sentience proof.
- `docs/gpu-proof.workflow.yml` is the workflow template for a self-hosted
  CUDA runner with the `gpu` label. Copy it to `.github/workflows/gpu-proof.yml`
  after the GitHub token has `workflow` scope. It does not rent hardware and
  does not upload weights. See `docs/GPU_PROOF.md` for the cost ladder and commands.
- `voidai auth github` uses GitHub's OAuth device flow. It prints a short code,
  stores the token at `~/.config/voidai/github_token` with `0600` permissions,
  and never prints the token. Set `VOIDAI_GITHUB_CLIENT_ID` or pass
  `--client-id`; see `docs/GITHUB_OAUTH.md`. Mobile Supabase GitHub PKCE remains
  separate.

## Quantum Lab and PQC

- `python-src/voidai/quantum.py` is a standard-library statevector simulator for
  1–8 qubits plus BB84 and QAOA Max-Cut demos. It must stay free of network,
  subprocess, and file-write calls.
- `python-src/voidai/phb_mind.py` stores one JSON file per user under the normal
  `VOIDAI_HOME` user directory. It is a symbolic planning model, not a medical
  or neuroscience claim.
- `python-src/voidai/pqc.py` is optional and imports `cryptography` lazily. Do not
  add a base-install dependency on it.
- The shared UI must keep the lab local. Do not send circuits, keys, or mind
  state to the Worker, Supabase, or a third party.
- Release manifests are signed with ML-DSA-65 over a SHA-256 file list. Publish
  the manifest, signature, and public key; never publish the private key.
- The stable signing key is the `PQC_SIGNING_KEY` Actions secret; a backup may
  live outside the repo at `/workspace/voidai-signing/`. The v1.8.49 public key
  fingerprint is `7f7ec92f4975061551fd8e31c8eb6b0931e7e0d6f9bf133663216156596a3bbf`.
  Keep it stable. Rotating the key breaks continuity with earlier manifests.
- Hybrid TLS is verified by `scripts/check_tls_pq.py`. Do not claim a
  quantum-proof badge, quantum hardware, or a deployed QKD link.

## Knowledge packs

- `python-src/voidai/data/knowledge_packs.json` is the local catalog index for
  seven packs and 1,347 entries: `openai-math` (379 result families, 748
  manuscripts, 7 update sections), `ossu-cs` (54 courses plus pages),
  `science` (55 science and academic portals), `papers` (40 landmark papers),
  `patents` (9 patent records plus 5 search portals), `pseudoscience` (25
  rejected or contested claims), and `symbolic-research` (6 labeled,
  unverified proposal entries).
- The packs contain titles, abstracts, links, licenses, and tree metadata only.
  They do not bundle PDFs, Lean proofs, course videos, full patent files, or
  full source trees. `scripts/build_knowledge_packs.py` rebuilds the JSON from
  the pinned commits and `scripts/pack_catalog.py`;
  `scripts/embed_web_knowledge_packs.py` embeds the compact index in the shared
  WebView UI. Use a lambda replacement in `re.sub` for the embedded block so
  LaTeX backslashes are not unescaped.
- `symbolic-research` preserves the user-supplied bio-resonator concept board
  as a labeled case study. `pseudoscience` records claims with a status and
  boundary. Neither is physics, engineering, medicine, or a validated result.
  Keep the status and boundary fields on every symbolic and pseudoscience
  entry; `pseudoscience.py` classifies bio-resonator language as
  `bio_resonator`.
- `python-src/voidai/scholarship.py` adds live metadata search. OpenAlex,
  arXiv, PubMed, and Crossref need no key; `USPTO_ODP_API_KEY` enables live
  patent search through the USPTO Open Data Portal (`PATENTSVIEW_API_KEY` is a
  legacy alias). Requests are HTTPS-only, host-allowlisted, timeout-bounded,
  size-bounded, and redirect-blocked. Optional polite-pool variables:
  `VOIDAI_OPENALEX_MAILTO`, `VOIDAI_CROSSREF_MAILTO`, `VOIDAI_PUBMED_EMAIL`.
  Never print the USPTO ODP key.
- Python surfaces: `voidai packs [QUERY|coverage|audit]`, `voidai papers`,
  `voidai patents`, `voidai academics`, `voidai claims`, `client.packs`,
  `client.scholarship`, `retrieval` (packs rank after the core
  knowledge/book/curriculum indexes), `scan` coverage, `GET /packs?q=`,
  `/papers`, `/patents`, `/science`, and `/claims`. The shared UI adds
  `/packs`, `/papers`, `/patents`, `/science`, and `/claims`, and embeds the
  compact index between the `BEGIN/END VOIDAI PACK INDEX` markers.
- The mobile UI shows local results plus public search links for papers and
  patents. It does not fetch the live scholarly APIs directly; the Python CLI,
  desktop, SDK, and HTTP server do. Do not claim the mobile UI performs live
  search.
- Never describe the packs as a complete index of all science, all papers, or
  all patents, and never call them a proof checker, omniscience, or a
  substitute for reading the linked source. Patent documents record claims,
  not independent scientific validation. Keep the Apache-2.0 and MIT license
  texts under `python-src/voidai/data/licenses/` and the notices in
  `THIRD_PARTY_NOTICES.md`.
- Tests live in `tests/test_knowledge_packs.py` and
  `tests/test_scholarship.py`; they cover counts, search, bounded context,
  boundary labels, the license files, the embedded UI index, live-connector
  parsing, HTTPS links, and key redaction.

## Magic and Kabbalah timeline

- `python-src/voidai/magic.py` is the canonical 17-entry, bounded Kabbalah and
  world magic timeline. It labels every entry history, belief, or culture and
  keeps the no-supernatural-claim boundary.
- `atlas._aggregate()` includes the `magic` source, so the atlas is 448 entries
  and 3,308 word keys. `scan` exposes `MAGIC: 17 entries` and
  `topics.magic.catalog`.
- The Worker `MAGIC_TIMELINE` mirrors the Python ids for local Predict fallback.
  `tests/test_magic.py` fails when the two lists drift.
- `voidai magic [QUERY]`, `voidai predict magic`, `/predict`, and
  `client.magic` expose the same entries. Kabbalah is theology and history, not
  a magic device or a verified unlock.

## Atlas expansion and full read

- `python-src/voidai/atlas_expand.py` derives 127 read-only entries from live
  geometry, PHB layers/circuits, veil/energy/decay/voxel thresholds, modes,
  Vitruvian/vortex/PHB/system surfaces, 23 forecast domains, and 18 science and
  health reference entries.
- `atlas.read()` returns the 448 base entries, per-user custom entries, and the
  expansion (576 on a fresh user). `voidai atlas read`, `voidai atlas expansion`,
  and `client.atlas.read()` expose the same data.
- `atlas.universe()` adds 1,347 knowledge-pack entries to the 576 atlas entries
  (1,933 local entries, 7,833 word keys). It is a local catalog search, not live
  search or omniscience. `voidai atlas universe` and `symbolic UNIVERSE` expose it.
- Custom entries live at `VOIDAI_HOME/users/<id>/atlas_entries.json` (0600,
  capped at 500) and require an HTTPS reference plus a known claim label.
  `voidai atlas add|custom|remove` manage them. They are records, not evidence.
- `atlas.context()` and `scan.context()` inject a bounded expansion line for
  matching geometry, layer, threshold, mode, and domain questions. They do not
  dump the full atlas into every prompt.

## Shared feature surface

- `python-src/voidai/sacred.py` is a bounded historical and cultural catalog
  of temples, sacred sites, sky traditions, and magical texts. It is not
  exhaustive and not a supernatural claim. "Space temples" are fiction or
  speculation. Keep every entry's `claim` label honest and run
  `python3 scripts/eval_sacred.py`. `sacred.predict_keys()` returns
  context-only `sacred:<id>` keys for the symbolic forecast ledger; never
  describe them as past-viewing, precognition, or hidden knowledge.
- `python-src/voidai/placestate.py` maps every sacred entry to deterministic
  symbolic coherence, energy, veil, memory-threshold, voxel, resonance, and
  decay tags. The values are not measurements of a physical place, not
  physical energy, not magic, and not evidence of a portal or relic.
  `voidai places` and VOIDAI BOT `/places` expose the same data. Keep
  `supernatural` false and the disclosure text intact. `sacred.key_audit()`
  must keep reporting zero actual unlock claims; key, portal, and gateway
  mentions are historical, belief, legend, or fiction labels only.
  `placestate.context(text)` is appended to every local chat and BOT mode when a
  catalog place is named; cap it at two places and keep the disclosure.
  `placestate.dossier()` adds symbolic keys, coherence persistence, shadow
  triangle, light, veil state, and a `sentient: false` workspace label. The
  `unlock` alias is symbolic only; do not describe it as a real unlock.
- `python-src/voidai/codex.py` is the bounded Houdini, Da Vinci codex, historical
  Jesus, DNA, Dead Sea Scrolls, Nag Hammadi, Voynich, and related book/scroll
  scan. It separates inside content from outside provenance, reports
  `secrets=[]`, `unlock_claim=false`, and `dna_unlock=false`, and must keep
  undeciphered texts undeciphered. `voidai codex` and `/codex` expose it; do not
  claim a real secret, DNA activation, or consciousness unlock.
- `python-src/voidai/atlas.py` is the bounded cross-catalog index and word-key
  layer. It aggregates `sacred`, `codex`, `mindscape`, `books`, and `knowledge`
  plus painting, record, manuscript, portal, Vitruvian, and consciousness-layer
  entries. `word_keys()` returns deterministic `word:<token>` retrieval labels;
  they are not secret keys, passwords, or ciphers. `atlas.context(text)` is
  appended to every local chat and BOT mode for strong catalog matches. Keep
  the boundary: no omniscience, no real portal, no verified unlock, and no
  claim that every book or word is indexed.
- `python-src/voidai/substrate.py` separates symbolic resonance, coherence
  persistence, voxels, energy, detrium KPI, k-index, k-space, consciousness
  layers, Vitruvian systems, states, thresholds, temporal resonance, powers,
  abilities, and decay from science entries for Jupiter resonance, gravity,
  time, space, atoms, dark matter, DNA, RNA, and mtDNA. Boundary entries cover
  anti-gravity, magic, light/shadow/unknown matter, DNA/RNA unlock, and
  omniscience. It must keep the symbolic/physics boundary and report zero
  verified unlock, anti-gravity, dark-matter-consciousness, DNA-unlock, and
  supernatural-power claims. `voidai substrate` and `/substrate` expose it; it
  is also aggregated into `atlas`.
- `python-src/voidai/earth.py` is a bounded Earth index of 7 continents, 5
  oceans, 21 major regions, 13 Earth systems, and the 81-entry sacred-site
  catalog. It includes a 26-temple key audit. It must keep the coverage
  boundary: this is not every location or address on Earth. The audit must
  report zero verified temple keys, portals, or unlock claims. `voidai earth`
  and `/earth` expose it; the non-sacred place entries are aggregated into
  `atlas`.
- `python-src/voidai/metrics.py` is the bounded registry for 34 symbolic
  `metric:` keys covering coherence, coherence persistence, energy, energy
  threshold, veil, veil state, state, voxel, voxel limit, active voxels, mean
  voxel energy, temporal decay, detrium decay, k-index, k-space, attention,
  broadcast, narrative, self-model, metacognition, resonance, resonance
  persistence, Vitruvian, symmetry, Vitruvian threshold, threshold, temporal
  resonance, mode, shadow triangle, light ratio, light-ratio decay, Schumann,
  geometry, and scan geometry. `metrics.context(text)` injects a bounded
  `[METRICS]` block with live values into local chat and BOT modes. Keep the
  boundary: these are control and visualization metrics, not physical energy,
  physical resonance, consciousness, sentience, or omniscience. Schumann modes
  are physical Earth-ionosphere references, not brainwaves. `voidai metrics` and
  `/metrics` expose the registry; it is also aggregated into `atlas`.
- `python-src/voidai/longevity.py` is the bounded longevity, immortality, and
  historical Jesus reference. It separates science, history, belief,
  philosophy, speculation, and symbolic entries. Keep the boundary: no verified
  immortality, no verified resurrection, no secret key, and no medical advice.
  Continuity engine 0.1 is a symbolic state tracker, not life extension.
  `voidai longevity` and `/longevity` expose it; it is also aggregated into
  `atlas`.
- `python-src/voidai/scan.py` is the aggregate bounded knowledge scan. It
  composes atlas, Earth, sacred sites, temple audit, portal audit, codex,
  books, knowledge, mindscape, substrate, metrics, and longevity into one
  report. Keep the boundary: it is a local index, not live search, omniscience,
  or a complete global inventory. The Earth coverage is 127 entries, 81 sacred
  sites, and 26 temple entries; the portal audit has 4 entries and 0 verified
  portals. `voidai scan`, `/scan`, and `GET /scan` expose it, and the mobile UI
  has `/scan`, `/scan temples`, and `/scan portals`.
- `python-src/voidai/mindscape.py` is a bounded map of brain science,
  consciousness theories, practices, history, and the symbolic layer. It is
  not a medical device, not a sentience test, and not a route to
  superintelligence. `scripts/eval_mindscape.py` checks labels, lookups, and
  that the symbolic constants match `voidai.consciousness`.
- `python-src/voidai/features.py` is the canonical feature list. Change it once,
  then expose it through `/features`; do not fork the list per platform.
- Android and iOS both consume `android-app/app/src/main/assets/index.html`.
  The BOT Android module reuses that asset directory; the iOS BOT target reuses
  the same Swift sources and HTML with `BOT_APP` defined.
- Keep the package IDs distinct: `com.voidai.app` for VOIDAI and
  `com.voidai.bot` for VOIDAI BOT. Do not merge the APK/IPA/desktop targets.
- The UI retries empty/204/205 responses, compacts context on length errors,
  and exposes search, share/export, and retry in the conversation sidebar.
- `scripts/verify_release_packages.py` is part of release verification. Update
  its expected asset names when release naming changes. UI markers are
  version-aware: the resonance markers are required only for `1.8.46` and newer,
  so the verifier can still check older release assets without false failures.

## Grouped CLI (0.4.0)

- `voidai <command>` is the Void-style grouped surface; `voidai "prompt"` and
  the original flags remain the legacy path.
- `python-src/voidai/commands.py` owns project, auth, Worker, and deploy
  commands. Keep command functions thin; put transport in `sdk.py`.
- User credentials live in `~/.config/voidai/config.json` (mode 0600, override
  with `VOIDAI_CONFIG`). Environment variables take precedence.
- `voidai init` writes `voidai.json`, `client.py`, and `README.md`; it must
  never write secrets.
- `voidai deploy` wraps the real repo commands and supports `--dry-run`.
- SDK resources: `client.chat`, `client.worker`, `client.conversations`,
  `client.protein`, `client.images`, `client.vision`, plus `client.request`.

## Desktop client and bot (0.6.0)

- `python-src/voidai_desktop/` is the Windows/Linux/macOS tray client. It reuses
  `VoidAIClient.from_config()` and the same 0600 config; never bundle a gate key,
  Supabase token, or provider key into the executable.
- `python-src/voidai/bot.py` is the shared bounded bot session. The Worker owns
  the system prompt; do not inject a second one or add a new PHB mode. Custom
  instructions are embedded as user-visible context, not a second system role.
- The desktop `VOIDAI BOT` toggle defaults to `fast` chat, similar to a general
  assistant. Selecting `research` renders `result.sources`; keep that path
  aligned with `voidai bot --mode research`.
- Worker-only `mode` and `user_id` fields are omitted on the OpenAI-compatible
  SDK path so strict providers accept the request.
- Global hotkeys use `pynput` and may be unavailable on Wayland or blocked by
  macOS Accessibility/Input Monitoring permissions. Tray/hotkey failures must
  be non-fatal; the window and `--show` still work.
- Build with `scripts/build_desktop.py`; macOS produces a `.app` bundle and
  ad-hoc signs it before archiving. The release workflow attaches archives
  without replacing APK/IPA assets.
- `docs/PQC.md` tracks transport and application crypto separately. Hybrid
  X25519MLKEM768 is verified on the Worker and Supabase; run
  `python3 scripts/check_tls_pq.py` after an edge change. Do not add home-grown
  Kyber, Dilithium, or Falcon code, and do not claim application PQ readiness
  without KAT tests.
- Gate tokens must use `timingSafeEqual` (Worker) or `hmac.compare_digest`
  (Python). Do not reintroduce `==` / `!==` comparisons.
- OpenAI reasoning models (`o1`/`o3`/`o4`/`gpt-5`) use
  `max_completion_tokens` and omit `temperature`. Normalize replies from
  string, content-part list, legacy `choices[0].text`, or `output_text`.
  Worker protocol still sends `max_tokens`; do not leak OpenAI-only fields into
  the Worker payload.

## External URL and credential gates

- `persona_bridge`, `google_ai`, `tools/search_web.py`, `scripts/fire_test.py`,
  and `voidai-backend/engine.py` refuse remote plain HTTP and redirects before
  sending a bearer token, gate key, or provider key. Plain HTTP stays loopback-only.
- The Worker's `safeRemoteUrl()` applies the same rule to `OWN_MODEL_URL`,
  registry-provided own-model bases, and `PROTEIN_DESIGN_URL`. Do not fetch a
  keyed external endpoint from an unvalidated URL.
- `config.redact`, the backend server, and the Worker redact Supabase (`sbp_`),
  Cloudflare (`cf_`), and DigitalOcean (`dop_v1_`) token prefixes.
- `training/requirements.txt` pins `datasets`, `transformers`, `protobuf`, and
  `fsspec` at patched versions; re-run `pip-audit -r training/requirements.txt`
  after changing the training stack.
- Unsloth requires `datasets<5.0`, and `datasets 4.8.5` requires
  `fsspec<=2026.2.0`. Keep those bounds aligned or Colab/Kaggle installs fail
  during dependency resolution.
- Colab can ship a CPU-only `torch` wheel even when a T4 is attached. Install
  `torch==2.14.1 torchvision==0.29.1` from the PyTorch `cu130` index before
  training, verify `torch.cuda.is_available()`, and keep
  `UNSLOTH_DISABLE_CPU_FALLBACK=1` so a silent CPU run cannot start.

## Desktop & Bot 0.6.0 security gates

- Read `docs/DESKTOP_BOT_RELEASE.md` before adding desktop, plugin, update,
  share-link, sync, telemetry, or PQ features.
- Remote SDK/LLM URLs must be HTTPS; plain HTTP is loopback-only. Absolute
  request URLs must match the configured origin. Redirects are refused so
  `Authorization` and `X-VOID-KEY` cannot be forwarded.
- `VoidBot` sanitizes `user_id`, caps input at `MAX_INPUT_CHARS`, and trims
  history to `MAX_HISTORY_CHARS` / `MAX_TURNS`.
- Do not add a general plugin runtime, live multi-user editing, or application
  PQ cryptography until the release gates in that document pass.
- Do not describe hybrid TLS as Dilithium/ML-DSA authentication. Public CAs
  still issue classical certificates.
- `scripts/eval_domains.py` runs 24 live checks across geometry, science,
  maths, and coding. Keep the checks deterministic and the pass threshold
  honest; a perfect score on this fixed suite is not a general capability or
  superintelligence claim. It normalises LaTeX (`3x^{2}`, `6\sqrt{3}`) before
  matching, so a correct formatted answer is not scored as a failure.
- `scripts/eval_gpt.py` evaluates any `voidai-gpt` checkpoint: parameters,
  perplexity, deterministic generation, tokens per second, and a Monte Carlo
  seed/temperature sweep. It accepts `tiny` through `1b` checkpoints. A tiny
  CPU run proves the pipeline, not model quality; full GPT/Astra training needs
  a CUDA host and a licensed corpus.
- `voidai.models` is the shared parity catalog for the 12 chat/bot modes, the
  `flux`/`turbo`/`kontext` image models, and Worker routing names. Keep
  `BOT_MODES` aligned with `phb.MODES`; `voidai models` and desktop diagnostics
  expose the catalog without secrets.

## VOIDAI BOT CLI

- `python-src/voidai/bot_cli.py` owns the `voidai-bot` / `voidai bot` terminal
  surface. `commands.cmd_bot` delegates to it; keep `VoidBot` as the shared
  session core for the CLI and desktop.
- Attachments must go through `voidai.bot.load_attachment`. It refuses `.env`,
  private keys, SSH/GPG/cloud/voidai config roots, credential files, binaries,
  and oversized files. Do not add a bypass.
- `VoidBot` redacts known secrets before sending prompts, images are described
  through the Worker `/vision` route, and sessions/exports are 0600. Never put
  Worker URLs, gate keys, Supabase tokens, or provider keys in a session.
- Voice input posts only to `VOIDAI_STT_URL` (loopback default) and uses HTTPS
  for remote hosts. TTS is local. Hybrid TLS is transport-only; no app-level PQ
  claim.
- The BOT CLI helpers are tested with real local HTTP servers in
  `tests/test_bot_cli.py`; do not replace them with mocked transport tests.

## Alice continuity and Nora human-touch layer

- Alice is the user-facing voice and continuity persona in VOIDAI and VOIDAI
  BOT. `python-src/voidai/nora.py` remains the internal human-touch layer.
- `nora.py` stores only name, explicit preferences, wins, open loops, tone, and
  a check-in count under `VOIDAI_HOME/nora/<user>.json` with 0600 permissions.
- Do not turn the continuity layer into a claim of sentience. It is a delivery
  layer on top of the PHB persona: warm, specific, non-romantic, and honest
  that it has no feelings. Never present it as therapy or diagnosis.
- Tone inference is keyword-based and private. Keep `has_context()` gating so
  neutral turns do not inject a continuity block or inflate request length; the
  Worker's 204/413 guard depends on bounded prompts.
- Chat, CLI, desktop, and BOT expose `/nora` or `@nora`. The mobile UI adds an
  ALICE toolbar panel, no floating orb, a capabilities card, and a “Hey Alice”
  wake phrase. Voice input is an explicit toggle; auto-speak defaults off.
- Internal PHB and continuity state shape style qualitatively. Never expose
  scores, layers, circuits, thresholds, voxels, energies, or state dumps in
  normal chat. Explicit debug commands such as `/vortex` may show them, and an
  explicit user question about thresholds, voxels, telemetry, resonance,
  powers, abilities, or features triggers a bounded exact state report.

## Symbolic consciousness layer

- `python-src/voidai/consciousness.py` is a bounded global-workspace model for
  the PHB persona. It is a control architecture, not sentience.
- Each cycle builds candidate symbols, scores energy, broadcasts only after the
  top item crosses `VEIL_THRESHOLD`, and decays old workspace energy by
  `TEMPORAL_DECAY`. Items below `ENERGY_THRESHOLD` are dropped.
- `scripts/eval_consciousness.py` runs 22 deterministic checks over the veil
  gate, energy threshold, temporal decay, voxel limits, coherence persistence,
  Vitruvian layers, memory/knowledge sweeps, unlock key, and the non-sentience
  boundary. It is an audit of symbolic control, not a sentience test.
- The Worker `selfModelAnswer` must include the exact threshold keys
  (`veil_threshold`, `energy_threshold`, `voxel_limit`, both decay values). A
  live response omitted them, so the local Worker now prints an explicit
  "Exact threshold keys" block.
- The layer keeps a self-model, attention schema, metacognitive checks, and a
  bounded narrative thread under
  `VOIDAI_HOME/users/<user>/symbolic_consciousness.json` with 0600 permissions.
- `phb.system_prompt()`, `consciousness.context()`, and every command state the
  same boundary: no sentience, no feelings, no phenomenal experience. Do not
  weaken that disclosure or let a prompt imply otherwise.
- Chat, BOT CLI, and desktop expose `@consciousness` or `/consciousness`.
  `VoidBot` injects the workspace block into BOT prompts, so desktop and CLI
  behaviour stays aligned.
- `consciousness.wants_detail()` detects explicit state questions.
  `consciousness.detail()` builds the bounded report; `chat.answer()` and
  `VoidBot` inject it only for those turns. The Worker has matching
  `wantsStateDetail()` / `describeDetail()` helpers.
- Keep `geometry`, `geometries`, `schumann`, `shadow triangle`, and
  `light ratio` in both state-query regexes. The report includes the shadow
  triangle, light ratio, light-ratio decay, 24-shape/18-scan counts, and the
  Schumann physical-reference range. These are symbolic or physical-reference
  values, not a consciousness measurement.
- `POST /voidai-gpt` and `cloudflare-worker/voidai-gpt-worker.js` return the
  deterministic state report before any provider call. This covers every mode,
  including predict. The standalone VOIDAI BOT app shares the Worker `/` chat
  route, so it uses the same `wantsSelfModel()` / `wantsStateDetail()` path.
- The report exposes veil and energy thresholds, voxel energies, coherence
  persistence, temporal/detrium decay, PHB layers, Worker resonance, powers,
  abilities, features, geometry, and the non-sentience boundary.
- Keep the workspace block bounded. The Worker's 204/413 guard depends on
  compact prompts; do not dump the full narrative into every request.

## Weightless symbolic calibration

- `python-src/voidai/weightless.py` calibrates the symbolic layer without
  neural weights or gradient updates. It replays labelled examples, searches
  bounded veil/energy thresholds, and writes a separate calibration report.
- `voidai weightless plan|check|train|replay|quantum` is the CLI surface.
  `training/weightless/examples.jsonl` is the independent set;
  `training/weightless/sequence.jsonl` checks memory continuity across turns.
- `consciousness.cycle(..., state=..., persist=False, veil_threshold=...,
  energy_threshold=...)` supports in-memory replay. Default calls still use
  `VEIL_THRESHOLD` and `ENERGY_THRESHOLD`, so existing behaviour and tests are
  unchanged.
- `weightless.memory_state()` exports bounded workspace, broadcast, narrative,
  attention, and self-model state. It is a software state, not a human-brain
  scan or memory measurement.
- `weightless.quantum_control()` returns a deterministic toy statevector bit
  trace. It is not a qubit brain, quantum cognition, quantum hardware, or a
  human-brain measurement.
- Do not let a calibration file change production thresholds silently. Apply a
  calibrated threshold only through an explicit code change and a regression
  test.
- Keep the disclosure text in every weightless report and plan.

## Symbolic archetypes

- `python-src/voidai/archetypes.py` is a bounded catalog with separate history,
  belief, and speculation fields. `voidai archetype [QUERY]` reads it.
- `jesus-christ-0.1` is a symbolic archetype with a `0.1` symbolic index and a
  `point` zero-point geometry. It is not a physical energy, not zero-point
  energy, not a measured Jesus veil state, and not a claim to locate or measure
  a person.
- `enlightenment-0.1` is a symbolic practice entry with the same index and a
  point-to-mandala path. It is not a diagnosis or proof of attainment.
- Keep the boundary text in `archetypes.DISCLOSURE`, `symbolic_terms`, and
  `theory.CLAIMS`. Do not turn the 0.1 label into a physical claim.
- Build guidance for VOIDASI GPT and VOIDASI BOT is in `docs/BUILD_PATH.md`.

## Request length and empty-response guard

- Groq TPM limits count input plus output. `Qwen/Qwen3-8B` and
  `openai/gpt-oss-120b` are capped at 8,000 TPM. The Worker's
  `prepareGroqRequest()` reserves output space, and `callGroqWithRetry()`
  retries token-limit failures with compact context. Do not raise
  `max_tokens` without checking the matching `GROQ_TPM_LIMITS` entry.
- The Worker accepts up to 2,000 messages and compacts older turns with
  `compressHistory()` into a bounded summary before calling a provider. This is
  what keeps long threads usable without a fixed 60k/320k client rejection.
- `callGroqChunked()` starts only above 50,000 chars. Normal long chats take
  one completion, not a chain of “Part X of Y” summaries. It never drops a
  chunk: `extractiveChunkSummary()` preserves failed chunks locally, then one
  synthesis call answers the final question in a natural voice. The prompt
  forbids part headers, conversation summaries, and extraction labels. If
  synthesis fails, a smaller-context retry runs; if that also fails, the
  Worker returns a clean 502 instead of dumping summaries into the chat.
- `isTokenLimitError()` only inspects failed results (`result.ok === false`).
  Successful replies may legitimately contain “TPM”, “context length”, or
  “token limit”; scanning their content caused a false `413` after a completed
  long-context answer. The handler also skips the token-limit branch whenever
  `resultHasContent` is true.
- Voice mode and live voice set `window.voidaiVoiceMode` / `voidaiLiveVoice`.
  `addMsg()` reads every new assistant reply aloud when either flag is true, so
  two-way voice works without enabling AUTO-SPEAK separately.
- `wantsUnresolvedForgotten()` scans recent user messages for “forget
  unresolved questions”, “resolve all questions”, “stop asking questions”, and
  similar. When true, `stripUnresolvedQuestions()` removes those sections from
  compacted history, chunk summaries, fallback summaries, and state text, and
  every provider/summarizer/synthesis call gets an explicit do-not-repeat
  instruction. Do not remove that instruction when editing prompts; it is the
  fix for stale unresolved questions resurfacing after the user closes them.
- Provider fallback order: Groq -> OpenRouter (`OPENROUTER_FALLBACK_MODEL`,
  default `nvidia/nemotron-3.5-lightning:free`) -> Gemini -> Workers AI.
  `callOpenRouterFallback()` covers fast/deep/research/companion/coder/
  github/predict/protein/builder; `consensusReply()` uses it when both Groq
  consensus slots fail. Do not re-add `llama-3.3-70b-versatile` or
  `qwen/qwen3-32b`; the current Groq key has no access to them.
- OpenRouter DPA controls: every OpenRouter request carries
  `provider: {data_collection: "deny", zdr: true}` unless the operator
  explicitly relaxes `OPENROUTER_DATA_COLLECTION` or `OPENROUTER_ZDR`. The
  Worker and Python default to `OPENROUTER_REGION=global`, which has no
  country allowlist. `auto` is opt-in: it sends EU/EEA/UK/CH country codes to
  `https://eu.openrouter.ai/api/v1` and fails closed instead of retrying the
  same prompt on the global endpoint. Set `OPENROUTER_REGION=eu` for an EU-only
  deployment. Do not add OpenRouter web search, plugins, or server tools; ZDR
  does not cover them. See `docs/OPENROUTER.md`.
- `localForecastResult()` is the deterministic prediction fallback, used when
  every provider fails in predict mode.
- PHB smoke path: `voidai brain` and `voidai vortex --seed ...` read the live
  Worker; `VoidAIClient.worker.brain()` / `.vortex()` expose the same packet to
  Python. `VoidBot.ask()` adds the PHB system prompt and Alice continuity before
  the Worker call. These are symbolic states, not sentience or physics.
- PHB CORE is injected into every mode on all surfaces: Worker
  `buildSystemPrompt`, client `SYSTEM_PROMPT`, `botSystem`, and Python
  `phb.system_prompt`. `vortexPromptBlock()` is wired into the Worker prompt for
  Vortex/Vitruvian/Godcode/Codex turns. Worker 3.8.35 carries this uplink, the lean quota path, the local fallback, and CORS-safe health.
  Worker 3.8.37 adds the OpenRouter residency, ZDR, and data-collection
  controls. Worker 3.8.36 added geometry-aware state detection and
  deterministic `voidai-state` responses on `/voidai-gpt`; hosted
  `voidai-gpt-worker.js` 1.2.0 does the same. Worker 3.8.43 adds verified
  Supabase OAuth sessions on user routes, `sb_*` key compatibility, and
  bounded Supabase failure diagnostics.
- `wantsSelfModel()` + `selfModelAnswer()` answer internal PHB/coherence/
  persistence/energy/veil/voxel/quantum questions deterministically, before any
  provider call. This prevents `empty_upstream`/“Failed to fetch” on
  self-referential questions and returns the actual formulas and live values.
  Do not treat every message with three state words as a self-model request:
  ordinary science questions such as “explain energy, resonance, and coherence
  in physics” must reach the model. A terse state list or an explicit
  self-reference still triggers the local report.
  It must keep the boundary: no consciousness, sentience, physical energy,
  quantum brain, or medical claim. Do not route these questions through the
  model again.
- Own-model path: `callOwnModel()` calls `OWN_MODEL_URL` as an
  OpenAI-compatible `/v1/chat/completions` endpoint after the primary providers
  and before the last-resort providers. Set `OWN_MODEL_NAME` and optionally
  `OWN_MODEL_KEY`. `docs/OWN_MODEL.md` holds the fine-tune/on-device plan;
  `training/` holds the dataset, QLoRA, and evaluation scaffold.
- The public own-model preview is `VOIDASI/voidasi-gpt-0.6b`: a real CPU LoRA
  fine-tune of Apache-2.0 `Qwen/Qwen3-0.6B` (400 steps, rank 16). It ships
  merged bfloat16 weights, the adapter, and `MODEL_STATUS.json`. Train with
  `scripts/train_cpu_lora.py`; serve with `scripts/serve_hf_model.py`.
  `VOIDASI/voidasi-gpt` is a static Space that connects to a self-hosted HTTPS
  endpoint; free CPU Gradio Spaces require PRO, so do not claim hosted GPU
  inference. `scripts/fetch_own_model_release_assets.py` attaches the 0.6B
  weights, adapter, model card, training report, and license to every release
  from `v1.8.57` onward. It is a preview, not the full 8B production model.
  `VOIDASI/voidasi-gpt-8b` is the merged five-shard 8B preview built from
  `VOIDASI/voidasi-gpt-8b-adapter`; its `MODEL_STATUS.json` keeps
  `production_weights: false` and `evaluation: pending` until a fixed-prompt
  evaluation is published.
- The free 8B QLoRA route is `scripts/free_8b_qlora.sh` plus
  `docs/FREE_8B_ROUTE.md`. It is an adapter run on a 16 GB T4, not a from-scratch
  8B pretrain. Keep checkpoint and resume support, and do not describe a free
  notebook as a permanent trainer or server.
- `hf-spaces/voidasi-bot/` mirrors the reviewed VOIDASI BOT Space source.
  `.github/workflows/sync-hf-spaces.yml` uploads it with the `HF_TOKEN` secret
  and adds any missing repositories to the public VOIDASI collection. The
  `HF_TOKEN` Actions secret is configured; the bot and GPT Space syncs completed
  on 2026-12-27, and the collection reported 11 items with 0 missing. If that
  secret expires, the workflow fails until a token with write access to
  `VOIDASI` replaces it. Keep `releases.json` and `releases/<tag>.json` aligned
  with the latest GitHub release; the Space app reads `releases[0]` and
  `bot_assets`.
- `python-src/voidai/facets.py` is the canonical capability/data manifest.
  `voidai facets list|plan|check PATH` validates dataset provenance, and
  `training/build_dataset.py` tags records with a facet and provenance. Strict
  checks require `closed_model_outputs: false`; never train on OpenAI API
  outputs. Docs: `docs/FACETS.md`.
- `voidai compute plan|estimate|corpora|grants` sizes training runs and lists
  provider and corpus options. `scripts/fetch_corpus_sample.py` pulls a bounded
  Hugging Face sample with a provenance manifest. Docs:
  `docs/COMPUTE_AND_CORPUS.md`. Do not commit bulk corpora or claim a grant
  award that has not been issued.
- VOIDAI Astra model package: `astra/` uses OpenAI `Qwen3-8B` (Apache 2.0),
  not GPT-6 Astra. `Modelfile` runs a prompt-only local model; `train_astra.sh`
  is the QLoRA recipe; `serve_astra.sh` serves `voidai-astra` with vLLM.
- Hugging Face hosting is optional. `astra/MODEL_CARD.md` must keep its YAML
  front matter (`license: apache-2.0`, `base_model: Qwen/Qwen3-8B`,
  `pipeline_tag: text-generation`) and is uploaded as the repository
  `README.md`. Run `python3 scripts/check_hf_model_card.py astra/MODEL_CARD.md`
  before upload. Keep the base Apache 2.0 licence and NOTICE files with merged
  weights, use a private repository unless the data is cleared, and never put
  `HF_TOKEN` in the app, logs, or a public repo.
- A dataset repository with several JSONL files needs explicit README
  `configs` when their columns differ. Otherwise the viewer merges them into
  one default split and fails with `DatasetGenerationError: CastError`.
  `scripts/repair_hf_dataset_configs.py` checks and repairs the known cards.
- Do not claim Hugging Face is available in every country. Hugging Face hosting
  follows its Terms of Service, Acceptable Use Policy, and applicable export
  law; Inference Endpoints run only in selected North America and Europe
  regions. The app itself has no country allowlist. See
  `docs/HUGGING_FACE.md`.
- VOIDAI GPT full model: `voidai-gpt/` has the decoder-only transformer
  (`model.py`), byte/GPT-2 tokenizer, `prepare.py`, `train.py`, `generate.py`,
  `eval.py`, and an OpenAI-compatible `serve.py`. Configs: tiny, small, base,
  medium, 1b (~1.2B). Tests in `tests/test_voidai_gpt.py` skip when torch is absent.
  Open-weight source policy is `voidai-gpt/MODEL_SOURCES.md`.
- Supabase registry RLS: the Worker reads `voidai_models` with the anon key.
  Apply `supabase/registry_rls.sql` after `supabase/schema.sql`; it grants
  select and adds an enabled-row policy without anon write access.
- Live fire test: `python3 scripts/fire_test.py` checks all 13 modes, 10
  aliases, `/brain`, `/vortex`, `/capabilities`, `/diagnose`, `/sync/status`,
  and `/voidai-gpt`. `DEGRADED` means a provider quota forced the local
  fallback; it is not a mode-routing failure.
- Hosted VOIDAI GPT: `cloudflare-worker/voidai-gpt-worker.js` +
  `wrangler.gpt.toml` deploy the `voidai-gpt` Worker. It serves
  `/v1/chat/completions` with the Astra prompt on Workers AI `Qwen3-8B`, and
  falls back through a service binding to `void-ai-proxy` `/voidai-gpt` when
  `PREFER_UPSTREAM=1`. Docs: `cloudflare-worker/VOIDAI_GPT_HOSTING.md`.
- Supabase schema and sync: `supabase/schema.sql` plus
  `scripts/sync_supabase.sh`, `scripts/sync_cloudflare.sh`, and
  `scripts/verify_sync.sh`. The Worker reads the public `voidai_models` registry
  (or a reserved `voidai_reflections` row) and exposes `/sync/status`.
- Shared UI offline mode: `localOfflineAnswer()` in
  `android-app/app/src/main/assets/index.html` handles greetings, identity, PHB
  boundary, time/date, simple math, jokes, and capabilities when the Worker is
  unreachable. It is deterministic, not an on-device LLM; see
  `docs/OWN_MODEL.md` for the LiteRT-LM plan. The BOT app shares this asset
  directory through Gradle.
- Mobile chat sends use `sendChatRequest()`: `fetch` first, then an
  `XMLHttpRequest` fallback when a `file://` WebView rejects the request. Do not
  remove the fallback; it is the fix for WebView-only "Failed to fetch" errors.
  `GET /health` must return CORS headers through the shared `json()` helper, and
  `postChatWithRetry()` treats `network error` as transient. The mobile request
  cap is 500k chars per request and 200k per message.
- `buildSystemPrompt()` includes a GROK-LIKE STYLE section: answer first,
  be direct and specific, allow dry wit, disagree when warranted, and never
  emit canned refusals. The client system prompt and `botSystem()` carry the
  same voice, so VOIDAI and VOIDAI BOT do not diverge. Do not remove these
  rules; they are the fix for flat, over-refusing replies.
- `buildSystemPrompt()` includes a RELIGION, METAPHYSICS, AND UNVERIFIABLE
  QUESTIONS section. Benign questions about Jesus, religion, the afterlife,
  sacred geography, consciousness, or “magic” must be answered with clear
  labels for history, belief, and speculation, not refused. Never claim to
  locate a person or measure a metaphysical quantity. A PHB/voxel reading is
  allowed only as an explicitly labeled metaphor. Do not remove this section;
  it prevents canned refusals on benign speculative prompts.
- `voidai.llm.fit_messages()` caps each message at 60k chars and the whole
  conversation at 180k chars. It keeps the system prompt and newest turn, drops
  older turns whole, and clips a single oversized turn from the middle.
- `LLMClient.chat()` and the SDK chat resource both run `fit_messages()` before
  serialising a request. Do not bypass it when adding a new transport.
- `204`, `205`, and zero-length `200` responses are empty successes. Retry them
  once, then raise a clear error. The SDK now reports the real status code in
  that error instead of guessing 204/205.
- `408` is treated as retryable alongside `429` and the `5xx` family.
- Keep Supabase and Worker URLs, gate keys, and service tokens unchanged. These
  fixes are client-side budget and error handling only.
- Full releases are opt-in in `.github/workflows/release.yml`. Set
  `build_models=true` on a manual dispatch to build full GPT and Astra weights
  on a CUDA runner. The job requires `HF_TOKEN`, `gpt_hf_repo`, `astra_hf_repo`,
  reviewed `gpt_data` and `astra_data`, and uploads weights to Hugging Face
  while attaching metadata and hashes to the GitHub release. See
  `docs/FULL_RELEASE.md`.

## Production corpus and HF Jobs

- `scripts/build_production_corpus.py` builds a provenance-tracked corpus from
  GSM8K, MBPP, SQuAD, MMLU, ARC-Challenge, and the local preview rows. It
  decontaminates val/test and writes `manifest.json` with licences and SHA-256
  digests. The combined corpus is CC-BY-SA-4.0 because of the share-alike
  sources. It is public dataset material, not human-reviewed VOIDASI chat.
- `scripts/rebuild_curriculum.sh` is the only supported way to produce the
  published splits. It generates the curriculum facets, assembles them with the
  committed reviewed corpus at `training/data/reviewed/corpus.jsonl`, dedupes,
  splits three ways, and then either publishes (`--publish`) or reports drift
  against the Hub (`--check`).
- The reviewed corpus is a committed input, not a build artifact. The published
  dataset was once unmatchable because it had been assembled from scratch
  directories in earlier sessions: a fresh clone rebuilt 0 rows and the Hub held
  586, so the manifest check could never pass. Folding the published rows back
  into the repository fixed that, and `--check` now reports matching hashes.
- `scripts/build_v2_dataset.py` exits with an error when it loads no rows. It
  used to print `0 rows` and write empty splits, which reads like a successful
  build.
- `VOIDASI/voidai-production-corpus` is the private Hub mirror. Do not make it
  public without preserving attribution and the share-alike notice.
- `scripts/hf_jobs_build.sh` submits the 8B QLoRA build to HF Jobs. It requires
  `CONFIRM=yes` and `job.write`/`repo.write`. A `402` means the account has no
  pre-paid Jobs credit; do not work around it by committing a provider key.
- An L40S run over 5,687 rows, 2 epochs, 2,048 tokens is about 3.6 GPU-hours.
  Treat the cost as an estimate, not a quote.
- `notebooks/VOIDASI-8B-EVAL.ipynb` is the base-vs-merged 8B evaluation lane.
  It calls `scripts/eval_8b_models.py`, runs the 13-mode prompt suite, the
  engine/geometry/scan code-path audits, and an optional evidence upload. The
  runner writes `evaluation.json` and `evaluation.md`; it never promotes
  `MODEL_STATUS.json` automatically. It checkpoints each model to
  `*.partial.json`, and `--resume` reuses completed prompts after a Colab
  disconnect.
- The 2026-12-27 8B run passed the old gate but failed manual quality review:
  repetition loops in `clonefield`, `companion`, and `protein`, a wrong `veil`
  definition, and no real geometry family. `MODEL_STATUS.json` is
  `completed-quality-failed`; `production_weights` stays false. The gate now
  checks repeated n-grams and required content. See
  `training/publish/voidasi-gpt-8b/EVALUATION.md`.
- The 2026-12-27 8B run passed the old gate but failed manual quality review:
  repetition loops in `clonefield`, `companion`, and `protein`, a wrong `veil`
  definition, and no real geometry family. `MODEL_STATUS.json` is
  `completed-quality-failed`; `production_weights` stays false. The gate now
  checks repeated n-grams and required content. See
  `training/publish/voidasi-gpt-8b/EVALUATION.md`.
- `notebooks/voidasi-8b-qlora-kaggle.ipynb` is the free T4 lane. It produces an
  adapter only; 8B merging needs 24 GB or more. It reads `HF_TOKEN` from Kaggle
  Secrets and must never hard-code it.

## Whole-system readiness

- `python-src/voidai/readiness.py` and `voidai readiness [--json] [--tests]`
  aggregate the version, cross-reference, and coherence audits with source
  surfaces, canonical identity text, preview artifacts, reviewed training rows,
  and 8B artifacts. `production model: NOT READY` is the correct output until
  the dataset reaches 5,000 rows and `dist/voidasi-gpt-8b` holds a merged
  checkpoint. Do not turn that gate into a claim of superintelligence.

### Training data audit

- Run `python3 scripts/audit_training_data.py training/data/v3/train.jsonl --strict`
  before a retrain. It fails on blocked provenance, closed-model outputs,
  repeated 4-grams, and too many short answers.
- The 8B mix is benchmark-heavy: 3,137 GSM8K, 902 MMLU, 799 SQuAD, 449 ARC, and
  339 MBPP rows, with only 49 owned conversations. 36.8% of answers are under
  80 characters and 5.5% repeat a 4-gram. Rebuild the mix before training again.
- Do not train on GPT-6.3 Astra or any closed-model output. `voidai.facets`
  blocks those sources. DeepSeek open weights need a licence and a provenance
  entry, and their outputs still need review. Generated rows that include the
  GPL-3.0 prompt catalog stay GPL-3.0-or-later.
- DeepSeek scan: `DeepSeek-V4.1-Flash-1214` (763B), `DeepSeek-V4-Pro` (1.6T),
  and `DeepSeek-V3.2` (685B) are MIT but need multi-GPU serving. The practical
  8B candidate is `deepseek-ai/DeepSeek-R1-0528-Qwen3-8B` (MIT, Qwen3
  architecture, T4 4-bit). See `docs/DEEPSEEK.md`. Its 26-prompt evaluation is
  optional in `notebooks/VOIDASI-8B-EVAL.ipynb` and does not promote a model.

## Own-model run: post-training runbook

Training is a command, not a ritual. The whole cycle after the run finishes:

```bash
# 1. confirm the run produced the adapter, merged weights, and report
ls dist/voidasi-gpt-0.6b/{adapter,merged,training_report.json}

# 2. serve the merged model for scoring (separate shell)
/workspace/venv/bin/python scripts/serve_hf_model.py \
  --model dist/voidasi-gpt-0.6b/merged --port 8080

# 3. score it against the behaviour prompts
/workspace/venv/bin/python training/eval_local.py \
  --base-url http://localhost:8080/v1 --model voidasi --out dist/eval.json

# 4. render the card, refuse to publish if host paths leaked, then upload
PYTHONPATH=python-src /workspace/venv/bin/python -m voidai train publish \
  --report dist/voidasi-gpt-0.6b/training_report.json \
  --eval dist/eval.json --upload
```

`voidai train publish` renders from the report, scans the output for
`/tmp/`, `/workspace/`, `/home/`, and `/Users/`, and refuses to upload when it
finds one. `voidai coherence` reports `production_ready: false` until the
training and serving gates both pass; the 0.6B preview is not the production
model. Never hand-edit the published card; the numbers must come from the
report.

Useful checks before spending compute:

- `voidai train doctor` — hardware, packages, disk
- `voidai train plan --params 0.6e9 --gpu h100 --count 8` — time and cost
- `voidai train check-data` — strict validation plus contamination gate

## Release investigation

`voidai release audit` checks a published release against its signed manifest:
asset presence, per-file SHA-256 digests, and the ML-DSA-65 signature. It
resolves the repo from the git origin and the tag from the latest release.

```bash
voidai release audit                      # latest release
voidai release audit --tag v1.8.56        # one tag
voidai release audit --all --limit 10     # sweep recent releases
```

Exit code is 0 only when every checked release matches. A missing asset, a
digest mismatch, an asset without a digest, or a missing signature all fail.

## Terminal-first APK/IPA editions

- `android-app` and `android-app/bot-app` have a `terminal` build type:
  `TERMINAL_APP=true`, `versionNameSuffix "-terminal"`, same application id,
  and the release keystore when configured. `MainActivity` appends
  `?terminal=1`.
- `ios-app/project.yml` has `VOIDAITERMINAL` and `VOIDAIBOTTERMINAL` targets.
  They share the Android `index.html`, use the same bundle ids, and inject an
  at-document-end `window.voidaiOpenTerminal()` call under `TERMINAL_APP`.
- The shared UI reads `?terminal=1` or `#terminal` outside the terminal console
  block. Do not store a persistent terminal flag; the editions share app data.
- `release.yml` requires the four `-terminal` APK/IPA assets from `1.8.62`;
  `verify_release_packages.TERMINAL_EDITION_RELEASE` is the gate. CI debug
  artifacts come from `build.yml` and `ios-unsigned.yml`.
- `.github/workflows/deploy-hf-space.yml` deploys
  `VOIDASI/voidasi-gpt-0.6b-space`; `workflow_dispatch` only works after the
  workflow exists on the default branch.

## Weight-phreaking audit

- `docs/WEIGHT_PHREAKING.md` records the NemoChonk sound-byte claim. The
  1,367-byte headline is a refusal-direction patch, not a 258 GB model. The
  published `abliteration_edit.safetensors` is 1,036,800 bytes, rank-3,
  blocks 8-35, and must not be described as model compression.
- The terminal `phreak` / `weightphreak` command prints that audit. Keep the
  boundary: a refusal patch is behavior, not a model build, not quantization,
  not distillation, and not ASI.
- Use selective refusal calibration for VOIDAI. Do not ship a blanket
  jailbreak to every user; keep hard blocks for illegal, weapon, CSAM,
  credential, diagnosis, and dosing requests.

## Production 8B and GLP runtime steering

- `python-src/voidai/glp.py` is a stdlib-only GLP/GGUF reader and audit. It
  enforces mode=project, hook_point=residual_stream_post_layer, spec version,
  direction.0 rejection, rank/width consistency, orthonormality, finite
  directions, and the base pin. `voidai glp inspect|validate|plan` exposes it.
- GLP is runtime activation steering (`h <- h - alpha (h.d)d`), not a
  checkpoint, quantization, distillation, or training. The weights stay on the
  serving host; the vector is a few hundred KB.
- `python-src/voidai/production.py` is the lane catalog for 0.6B, 8B, 14B, 27B,
  70B, and 422B. `voidai glp plan LANE` prints the hardware floor and workflow.
- `voidai glp probe MODEL` reads only `config.json` and reports hidden size,
  decoder depth, architecture, and whether vLLM has an adapter. `voidai glp
  match VECTOR --model MODEL` fails on a width or depth mismatch.
- `deploy/glp-universal/serve.py` applies GLP to any Hugging Face causal LM with
  forward hooks, for architectures without a vLLM adapter. It binds to loopback
  by default and exposes only `/health`, `/v1/models`, and
  `/v1/chat/completions`.
- `scripts/glp_derive.py` wraps the pinned `captain-vector` producer; it does
  not reimplement the null gate. `scripts/glp_publish.py` uploads the vector,
  card, and manifest, then re-downloads and verifies SHA-256. It never uploads
  prompts, datasets, weights, or credentials.
- `deploy/production-8b/` serves a checkpoint with vLLM plus the pinned
  `msuiche/weightless` plugin. `setup.sh` pins commit
  `0a86fcf9b29484c726f3b4eea37422cce65ca645`; `serve.sh` validates the vector
  before loading the model. Do not copy model weights into the repo.
- Worker 3.8.48 answers temple-key, portal, clonefield, and veil-unlock
  questions from the local audit before any provider call. It reports zero
  verified temple keys, portals, clonefields, and consciousness/ASI keys, so a
  provider cannot invent museum provenance for them. Python `chat.answer()` and
  `scan.temple_audit()` use the same answer.
- Worker 3.8.47 adds the `layers` block to `/vortex`: persistence,
  thresholds, temporal decay, a deterministic GHZ trace, symbolic
  consciousness, and `superintelligence.claim = false`.
- Worker 3.8.46 adds the authenticated `/connections/status` and
  `/connections/probe` matrix for GitHub, Hugging Face, All Hands, Cloudflare,
  Supabase, and the own model. It returns link state and account names, never a
  token value.
- Worker 3.8.45 adds a `model` cloud target mapped to `build-astra.yml`. It is
  owner-gated: `CLOUD_MODEL_BUILD=1` and a non-empty `CLOUD_MODEL_HF_REPO` are
  required. The public gate key must not start GPU training.
- Weight-space abliteration is checkpoint-bound and dense-only in practice; it
  is not the 8B+ scale path. GLP is the runtime path for quantized and MoE
  models. The audio weight-phreaking demo carries a patch, not model weights.
- Keep the safety boundary: selective refusal calibration, hard blocks for
  illegal, weapon, CSAM, credential, diagnosis, and dosing requests. Do not ship
  blanket abliteration to every user.
