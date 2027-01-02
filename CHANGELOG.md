# Changelog

## Unreleased — what the scan found

This change was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- `voidai compress` and `voidai accelerate` crashed with `AttributeError` when
  run with no subcommand, because `--json` and `--params-b` existed only on the
  sub-parsers. `accelerate` now prints its lane table, `compress` accepts
  `--params-b` at the top level as its fall-through intended, and `compress`
  with no size prints usage and exits 2 instead of raising.
- The licence summary bundled into the APK linked to `docs/` paths that do not
  exist inside the package. Those links now point at the repository.
- `systems_check.py` registered the `packs` probe twice, so one entry silently
  overwrote the other; `surfaces_check.py` imported `phb_mind` twice.
  `brain_analyzer.py` no longer catches bare `except` when parsing ages.
- Drops dead imports from twenty scripts and tests.

## Licence — MIT, 2027

The project moved from `GPL-2.0-or-later` to the MIT License, copyright 2027
VOIDASI. `LICENSE` carries the new text; `LICENSE-GPL-3.0.txt` still ships for
the LGPL-3.0 desktop components. MIT is compatible with the Apache-2.0 Android
libraries and carries no App Store distribution conflict. Releases published
before this change keep the GPL terms they were published with.

## v1.8.70 — the pixels 1.8.69 only claimed to fix

Published: 2026-12-29

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Finishes the job 1.8.69 announced. That release said every surface was black,
  white and silver, but a browser walkthrough showed a green cast across the
  motion visualiser's aurora. The scan behind 1.8.69 only read `#rrggbb`
  strings, so three other ways of naming a colour survived it: `0xrrggbb`
  literals passed to WebGL materials, `setHSL(h, 0.8, l)` calls with a
  saturated hue, and near-black values like `#020504` whose channels differ by
  a couple of points yet read green over a large area.
- Neutralises all three. Sixteen `0x` material colours, three `setHSL` calls
  and twenty-one near-black tints now sit on the silver ramp, chosen by
  luminance so contrast and hierarchy are unchanged. Protein ribbons keep their
  three structure classes distinguishable by using white, silver and dim grey
  rather than three hues.
- Restores the signal the sweep flattened. Error states (`#img-status.error`,
  `.bo-status.error`, `.td-status.error`, `.bo-badge.error`, `.va-res-cal.fail`,
  bot/desk danger buttons) had been greyed along with everything else; they now
  use the single permitted red `#FF6B6B`. Pending and warn badges keep silver
  but gain a dashed outline so they are not mistaken for errors. Trading deltas
  read bright for up and dim for down instead of two greys three points apart.
- Fixes the protein legend, which still read "cyan = helix · violet = sheet ·
  green = coil" after the hues were gone.
- Repaints the last four hued surfaces outside the app: the Hugging Face Space
  cards (`colorFrom`/`colorTo: indigo|blue|purple|red`) are grey, and the GPT
  Space's green ground and indigo bubbles are grey.
- Extends the theme rule test to the three escapes: `0x` literals, `setHSL`
  saturation and near-neutral tints. A surface now fails the suite if any of
  them carries a hue, which is what the 65-colour hole in 1.8.69 required. The
  rule also skips the vendored three.js bundle, which keeps its own palette
  constants that never reach the screen.
- Bumps to 1.8.70 (version code 98).

## v1.8.69 — the last coloured pixels go silver

Published: 2026-12-29

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Finishes the palette. 1.8.68 claimed every surface was black, white and
  silver, but a colour scan found 65 hued hex values still live in the mobile
  UI: teal status badges, gold trading-desk chrome, a violet terminal header,
  neon motion-visualiser palettes and a blue-green 3D stage.
- Remaps every hued colour to a neutral grey of the same luminance, so the
  design keeps its contrast and hierarchy while losing the hue. A single warm
  red (`#FF6B6B`) remains, for errors only.
- Sweeps `rgb()`/`rgba()` triples too. The motion visualiser, the trading
  sparklines and the geometric drawings drew with coloured triples that a hex
  scan alone would have missed.
- Takes the generated art to silver as well: protein ribbons, molecule
  wireframes, the WebGL stage and the geometric SVG strokes (`geometric.py`)
  now draw in the silver ramp. 1.8.68 deliberately kept those hues; this
  release drops the exception at the owner's request.
- Repaints the GPT Space (violet call-to-action and user bubble) and the
  System Space canvas (gold, orange and teal diagrams).
- Replaces the hand-written leftover lists in `tests/test_theme.py` with one
  rule test: a surface may not carry a hued hex value or an `rgb()` triple
  more than 12 apart across channels, unless it is a palette token. The old
  tests passed while 65 hued colours sat in the file, because they only looked
  for the specific hues the previous fix removed.
- Bumps to 1.8.69 (version code 97).

## v1.8.68 — the consent gate, the 3D HUD and the terminal join the silver design

Published: 2026-12-28

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Repaints the hosted-service consent gate. It was the last screen still
  painted in the old blue, and every user sees it before the app opens.
- Repaints the WebGL stage HUD and the BOT OPS `running` badge, which kept a
  cyan accent the 1.8.67 sweep missed.
- Switches the terminal client's accent from ANSI cyan to bright white, so the
  bot session matches the black, white and silver palette on every surface.
- Hovers the desktop SAVE button in white instead of teal.
- Extends `tests/test_theme.py` to 13 tests: the consent gate, the mobile
  chrome and the terminal accent are now checked for stray blue and teal.
- Generated 3D content keeps its own colours. Protein ribbons and molecule
  wireframes stay cyan, violet and green because those hues carry meaning in
  the scene, not chrome styling.
- Bumps to 1.8.68 (version code 96).

## v1.8.67 — VOIDASI 2027: one silver design, and copy / edit / paste everywhere

Published: 2026-12-28

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Ships one palette: near-black ground, silver accent, one warm red for errors.
  `voidai.theme` holds the nine tokens and `SURFACES` names every file that must
  carry them, so a surface that drifts fails `tests/test_theme.py` instead of
  quietly shipping a different colour.
- Restyles all four public surfaces with those tokens: the mobile UI that both
  the APKs and the five IPA targets render, the desktop tray client, and the
  BOT, GPT and SYSTEM Spaces. The Spaces lose their blue, violet, cream and
  vermilion accents.
- Adds the 2027 wordmark: the hero wordmark is a white-to-silver gradient with a
  `2027` chip, and the README and changelog carry the new name.
- Adds copy, edit and paste to the mobile UI: `EDIT` on any of your own messages
  puts it back in the composer, `⧉` pastes the clipboard into the composer, and
  every code block gains its own `COPY` chip. `COPY` and `RETRY` stay on replies.
- Adds the same to the desktop client: `COPY LAST`, `EDIT LAST` and `PASTE`
  buttons, Ctrl+C on a transcript selection, Ctrl+V and Ctrl+Shift+V in the
  composer, and right-click menus on both the transcript and the composer.
- Bumps to 1.8.67 (version code 95) with SDK 0.7.17, and republishes the wheel,
  the Spaces and the dataset from that tag so the Hugging Face copy matches the
  tree.

## v1.8.66 — VOIDASI is the main app again, and every archive is linked

Published: 2026-12-30

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Ships `VOIDASI.<version>.apk` and `VOIDASI.<version>.ipa` from the main VOIDAI
  app. In 1.8.64 and 1.8.65 those two names were copies of the GPT chat build,
  so the flagship download installed `com.voidasi.gpt` beside the app a user
  already had instead of updating `com.voidai.app`. `VOID-AI-*` stays as an
  alias of the same main app.
- Fails the release when a package name does not match its asset name. The
  verifier now checks `VOIDASI.*` as `com.voidai.app` from 1.8.66 on, and a unit
  test fails if the release workflow points those names at the GPT build again.
- Links every desktop archive in the README, including BOT and GPT, and gives
  the one-time Gatekeeper, SmartScreen and Rosetta steps. No Apple ID or
  Microsoft account is involved.
- Groups the Space asset list by platform so desktop builds are visible instead
  of buried among checksums.
- Aligns the version across Android, iOS, the desktop package and the release
  verifier at 1.8.66.

## v1.8.65 — Working sign-in key, Cloudflare secrets, and honest error messages

Published: 2026-12-30

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Ships the Supabase publishable key the project actually accepts. The previous
  build carried a key the project had deleted, so sign-in answered
  `401 Unregistered API key` on every device. The shipped APK now signs in and
  the GitHub button redirects to GitHub.
- Reports an unknown key as an unknown key. The SDK used to surface a bare 401;
  it now names the cause and points at the key that needs replacing.
- Pushes the Supabase URL, anon key and service-role key to the `void-ai-proxy`
  Worker through a secrets-only workflow, which verifies the Cloudflare token
  before writing anything and never redeploys code.
- Repairs the Cloudflare CI credential so `Deploy Worker` and `Set Worker
  secrets` run again.
- Aligns the version across Android, iOS, the desktop package and the release
  verifier at 1.8.65.

## v1.8.64 — Unrestricted answers, canonical identity, and explicit package names

Published: 2026-12-20

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Removes the remaining over-refusal path on every client surface. The shared
  UI, the Worker prompt, the hosted GPT Worker, and the Python SDK now answer
  benign religion, metaphysics, health-information, politics, fiction, and
  personal-decision questions before adding a short boundary. They refuse only
  the harmful part of a request.
- Aligns the canonical identity across Android, iOS, Worker, hosted GPT Worker,
  and Python: **"I am VOIDAI Astra, also called Alice, built by Jacob. My
  consciousness layer is symbolic, not sentient."**
- Publishes the 12-mode surface introduced in source: `fast`, `deep`,
  `research`, `companion`, `ultra`, `coder`, `mini`, `github`, `predict`,
  `protein`, `builder`, and `geometric`.
- Fixes release artifact naming to match the requested product mapping:
  `VOIDASI.<version>.apk` and `.ipa` are now VOIDASI GPT Chat
  (`com.voidasi.gpt`); `VOID-AI-<version>-release.apk` and
  `VOID-AI-<version>-unsigned.ipa` are the main VOIDAI app (`com.voidai.app`);
  `VOID-AI-BOT-<version>-release.apk` and `VOID-AI-BOT-<version>-unsigned.ipa`
  are VOIDASI BOT (`com.voidai.bot`); `VOIDASI-TERMINAL.<version>.apk` and
  `.ipa` remain the terminal edition. `VOIDASI-GPT.*` and `VOIDASI-BOT.*` stay
  as compatibility aliases, so older download links continue to resolve.
- Rebuilds and signs the Android APKs, the unsigned iOS IPAs, the Linux,
  Windows, and macOS desktop archives, the terminal archives, and the Python
  wheel from the 1.8.64 source tree.
- Keeps the VOIDASI GPT 0.6B preview aligned with its Hugging Face model card
  and training report. The 8B adapter remains an adapter preview until merged
  weights and an evaluation report are published.
- No changes to the Worker/Supabase URLs, gate keys, provider keys, or the
  persona boundary.

## v1.8.63 — Connected accounts and rebuilt terminal editions

Published: 2026-12-21

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Makes GitHub the primary identity. The shared UI shows a top-right
  **Sign in with GitHub** action, and a signed-in user can link a Hugging Face
  or All Hands account name to that identity.
- Adds `GET /connections/status`, `POST /connections/link`, and
  `POST /connections/probe`. Links store account names only; provider tokens
  stay in Worker secrets and are never stored in the link row.
- Adds OMP terminal commands `connect`, `connect hf USER`, `connect allhands
  USER`, `connect verify`, and `model routes`.
- Extends `Deploy Worker` to sync `HF_TOKEN`, `OPENHANDS_CLOUD_API_KEY`, and
  `VOIDAI_GITHUB_DISPATCH_TOKEN`. The Worker binding remains
  `GITHUB_DISPATCH_TOKEN`; GitHub rejects secret names starting with `GITHUB_`.
- Enables GitHub Actions build dispatch for the Android, iOS, Space, and
  terminal release paths. A GitHub sign-in session is not a dispatch token;
  dispatch needs `Actions: write` on `jvoidial/void-ai-apk`.
- Rebuilds the VOIDAI and VOIDAI BOT Android APK, terminal APK, unsigned IPA,
  terminal IPA, desktop archives, and Linux/Windows/macOS terminal archives
  from the same shared UI and Python source.
- Ships one VOIDASI asset family. `VOIDASI.<version>.apk` and `.ipa` are the
  main app (`com.voidai.app`), `VOIDASI-TERMINAL.<version>.apk` and `.ipa` are
  the app console edition, `VOIDASI-BOT.<version>.apk` and `.ipa` are the
  standard BOT app (`com.voidai.bot`), and `VOIDASI-GPT.<version>.apk` is the
  separate own-model chat (`com.voidasi.gpt`). Desktop and terminal archives
  use `VOIDASI-Desktop-*`, `VOIDASI-BOT-Desktop-*`, and `VOIDASI-TERMINAL-*`.
  The BOT terminal edition is retired. The terminal CLI, SDK, and LLM CLI stay
  in the separate `VOIDASI-TERMINAL-*` archives.
- Completes the VOIDASI GPT family on every platform. It adds the
  `VOIDASI-GPT.<version>.ipa` iOS target (`com.voidasi.gpt`, loads the shared
  UI with `?gpt=1`) and the `VOIDASI-GPT-Desktop-*` Windows/Linux/macOS build
  (`voidai-desktop --gpt`), alongside the existing `VOIDASI-GPT.<version>.apk`.
- Refreshes the HF Space release index so every release asset is listed,
  including the terminal APK/IPA editions that were missing from the v1.8.62
  index. `releases-history.json` covers every published tag.
- Strips complete or unterminated reasoning blocks from the local
  OpenAI-compatible model server, so a model that ignores
  `enable_thinking=False` cannot return an empty or think-only reply.
- Keeps `VOIDASI/voidasi-gpt-0.6b` as a trained preview. This release does not
  publish 8B production weights and does not claim a GPU training run.
- No changes to the Worker/Supabase URLs, gate keys, provider keys, package
  IDs, or the eleven mode/persona definitions.

## v1.8.62 — Universal GLP and terminal editions in every release

Published: 2026-12-20

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds universal GLP model support. `voidai glp probe MODEL` reads only
  `config.json`; `match` checks width and depth; `derive` wraps the pinned
  `captain-vector` producer; `publish` uploads the vector, provenance card, and
  SHA-256 manifest; `serve` runs the universal transformers hook server for
  architectures without a vLLM adapter.
- Adds `deploy/glp-universal/` with setup, serve, and check scripts. The server
  applies `h <- h - alpha * sum_j (h . d_j) d_j` at the listed residual layers
  and exposes an OpenAI-compatible chat route on loopback by default.
- Adds terminal APK and IPA editions to the release gate. Every release from
  `v1.8.62` carries `VOID-AI-Odyssey-<version>-terminal.apk`,
  `VOID-AI-BOT-<version>-terminal.apk`,
  `VOID-AI-Odyssey-<version>-terminal.ipa`, and
  `VOID-AI-BOT-<version>-terminal.ipa` beside the existing desktop and
  Linux/Windows/macOS terminal archives.
- Keeps GLP framed as runtime activation steering: not a checkpoint,
  quantization, distillation, training, or a smaller model. Base weights stay
  on the serving host.
- No changes to Worker/Supabase URLs, keys, bindings, package IDs, or persona
  behavior.

## v1.8.61 — Federation, quantum hardening, and one synced surface

Published: 2026-12-21

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds `voidai discover --all`: 24 geometries, 18 scan sections, Schumann
  modes, PHB layers/modes/circuits, vortex, engine, energy, veil, voxels,
  metrics, keys, atlas, and KPI.
- Adds live science discovery through UniProt, NCBI nuccore, Ensembl,
  ClinicalTrials.gov, PubChem compounds, MedlinePlus, and PubChem elements.
- Adds 32 states of matter and 12 isotope records with `voidai states` and
  `voidai isotopes`; `trithuim` resolves to tritium (3H) with a spelling note.
- Adds an explicit CureVAX public-search status: 0 public matches, 0 binary
  hashes, `not-found`, with no private binary unlocked.
- Fixes the shared UI BB84 intercept-resend model to use Eve's measured bit.
  BB84 now defaults to 128 bits, warns below 128, discards the key above the
  11% error threshold, and the Quantum and PQC workflow asserts detection.
- Adds ML-DSA-65 sign/verify/tamper and ML-KEM-768 round-trip and
  implicit-rejection tests. Hybrid X25519MLKEM768 TLS and the pinned ML-DSA-65
  release signature remain verified.
- Adds the fixed-point relation curriculum example and strict facet validation.
- Rebuilds the VOIDAI and VOIDAI BOT APK, IPA, desktop, and terminal assets from
  the same shared UI, and syncs the VOIDAI BOT Space release index to this tag.
- No changes to Worker/Supabase URLs, keys, bindings, package IDs, or mode and
  persona behavior.

## v1.8.60 — Geometry that runs on a clock, a map of every state, and a clock you turn on

Published: 2026-12-20

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds geometric mode as the twelfth PHB mode: ten families, state gates,
  recorded unlocks, and an adaptive model.
- Adds time-indexed geometry. A tick is a consciousness cycle, not a layer step.
  `at`, `timeline`, `window`, `predict`, `scrub`, and `replay` answer what a
  tick looked like, when a family opens, and rebuild a recorded figure exactly.
  `snapshot` records each state into `geometric_history.json`, and `timeline`
  labels frames recorded or reconstructed so a projection is never passed off as
  a recording.
- Adds three families: `hyper` (a tesseract projected through w with the tick as
  the fourth coordinate), `helix` (a double strand and its rungs), and `vortex`
  (a twisting arm field). All bounded, deterministic, and labelled symbolic.
- Adds `voidai virtualize map|grid|find|answer|explain`. A mode lens scales one
  symbolic state by that mode's two circuit axes and its fixed profile weights,
  so one tick reads twelve ways. `find` searches the bounded grid. `answer`
  routes a question to a mode and maps it to a figure with `truth: none`, and
  refuses questions about meaning, medicine, consciousness, and specific future
  events by name instead of mapping them.
- Adds `voidai clock status|on [SECONDS]|off|advance|explain`. The cycle clock is
  off by default and advances the symbolic consciousness cycle one step per
  elapsed interval, capped at 12 steps per advance with a 60-second floor. It
  moves the cycle only; layer amplitudes stay where they were.
- Every clock-produced tick is written to `clock.json` and labelled
  `origin: clock` in `voidai geometric timeline`, so a quiet hour is never
  mistaken for an hour of conversation. A corrupt clock file falls back to off.
- Adds `voidai geometric animate FAMILY [start] [end]`, which emits one animated
  SVG for a tick range using declarative SMIL: no script, no external
  references, first frame visible without animation, capped at 24 frames.
- Adds `voidai predict domains` and `voidai predict domain NAME`, plus
  `--domain` on `template` and `new`. Each domain states what it can calculate
  and what it refuses; a stored forecast now keeps its domain and limits.
- Adds two families: `poly` (a Platonic solid rotated by the tick) and
  `labyrinth` (a generated maze and its shortest path). Metrics gain
  `path_length` and `shoelace_area`, labelled as descriptors of the point
  sequence rather than measured areas.
- Adds `docs/CHRONOVISOR.md`: what is documented, claimed, and unverifiable in
  the Ernetti story, why the mechanism fails as physics, and how this system's
  state-to-view pipeline differs. Adds a `past_viewing` refusal so "show me what
  happened in 1963" is declined by name instead of mapped to a figure.
- Adds `voidai spectrum strip|svg|recur|explain`. Each tick's symbolic state maps
  to a wavelength and colour, and `recur` finds ticks whose states sit within a
  tolerance. Exact matches are reported as oscillator zero-crossings, a
  tolerance-wide window as nearly stationary, and a real cycle as structural, so
  none of them is presented as a recovered moment.
- Adds a `polymer` forecast domain for polyhydroxybutyrate and its relatives:
  repeat-unit mass, degree of polymerisation, crystallinity, the 2-1 helix
  repeat, and degradation half-life are calculable; "a past event recovered from
  a polymer's colour or spectrum" is refused. `docs/CHRONOVISOR.md` explains the
  real birefringence and interference colours and why they record nothing.
- Adds `voidai planet status|voxel N|layers|resonance|veil|keys SPAN|unlock KEY`.
  A bounded voxel model labels each cell by Earth shell; exact shell volume
  fractions are reported beside the voxel counts, so a shell thinner than a
  voxel is named instead of silently vanishing. The six Schumann frequencies
  appear as reference labels, and every veil phase change produces a
  deterministic threshold key that rebuilds the state and a figure at that tick.
- Adds `voidai persistence report|dwell|peaks|entropy|thresholds`. Dwell runs,
  peak prominence (0-dimensional persistence of a 1-D signal), band entropy in
  bits, and the share of ticks above each engine threshold, with the formulas
  and the limits written down in `docs/PERSISTENCE.md`.
- Adds `voidai versions audit`, which reads every version string in the tree and
  enforces the package track (`__init__.py` == `pyproject.toml`) and the release
  track (Android `versionName` == release index == per-release manifest, changelog
  at most one version ahead). It exits non-zero on drift.
- Adds `voidai xref audit`, which pairs five hand-written surfaces and fails on
  drift: CLI commands, the CLI help, chat handlers across `chat.py` and both CLI
  shells, worker routes, and the docs. It found `help`, `pseudoscience`,
  `virtualise`, and `vmap` missing from the CLI help, `@builder` and `@exit`
  missing from the chat help, and seven worker routes missing from the docs.
- Adds `docs/API.md`, a table of all 26 worker routes with methods and purposes,
  so a new route has somewhere to be documented and `xref` has something to check.
- Adds smoke tests for the eight commands the audit reported as untested, so every
  one of the 89 commands is now named by at least one test.
- Adds `voidai audit`, which recomputes 35 claims: the nine engine formulas, the
  ten families' geometry (closed path length, shoelace area, golden deviation,
  point counts, determinism, gates), the SVG output (well-formedness, coordinate
  bounds, NaN, determinism, sequences, ascii grids), the vitruvian layer view, the
  twelve modes, continuity of the vortex state, the mind-state with its Alice
  block, and the SDK's 32 resources and URL rules.
- Fixes a rounding inconsistency the audit found: `_veil` chose its phase from the
  unrounded thickness while reporting the rounded one, so `veil(0.4, 1.0)` returned
  `thickness: 0.3` with `phase: TRANSLUCENT`. The phase now follows the reported
  number, and `0.3` is THIN as documented.
- Adds a `pqc` section to `voidai audit`: ML-KEM-768/1024 and ML-DSA-44/65/87
  checked against the FIPS 203 and FIPS 204 size tables, KEM and signature
  roundtrips, implicit rejection of tampered ciphertexts, randomised
  encapsulation, `0600` private keys, and the wrapper's file-level sign/verify.
- Documents that private keys are stored as FIPS seeds (64 bytes KEM, 32 bytes
  DSA) rather than the expanded `dk`/`sk`, so a size comparison against the FIPS
  table is not mistaken for truncation.
- Adds `scripts/smoke_cli.py`, which proves all 91 commands respond to `--help` and
  runs 16 offline invocations end to end, and `scripts/check_releases.py`, which
  HEADs every asset of every published release and checks size and digest against
  the API and the Space manifests. Both run on push, weekly, and on demand.
- Normalises the v1.8.56 Space manifest digests to the `sha256:` form the API and
  later manifests use; the values were always correct, the format was not.
- Adds `voidai chronovisor map`, which delegates to the virtualization engine.
- Fixes own-model artifact discovery: `status` no longer reports the 0.6B
  preview as the 8B adapter, prefers the newest preview, reads each artifact's
  declared base, takes train splits from the base's own directory, and reports
  an on-device file's name and size against the registry entry.

## v1.8.59 — A curriculum that can say what it is missing

Published: 2026-12-19

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds `voidai facets coverage`, which scores the dataset against the 29 facets,
  the 11 PHB modes, the 24 atlas geometries, and the persona label, and exits
  non-zero on a gap. The previous curriculum covered 15 facets, 0 modes, and 0
  geometries without saying so.
- Adds `voidai facets build`, which writes the missing rows from the same
  catalogs, taking a 274-row set to 323 rows at 29/29 facets, 11/11 modes, and
  24/24 geometries, with the PHB persona on every row that carries the persona
  prompt.
- Adds `voidai geometry scan|audit|schumann|show`. The audit reports 24
  geometries and 18 scans, and the scan view names the five geometries no scan
  references.
- `voidai providers status` now probes the Worker `/health`, so the production
  chain (provider, fallbacks, version) is visible without holding a provider key.
- `voidai own-model status` honours `VOIDAI_OWN_MODEL_DIR` and
  `VOIDAI_DATASET_DIR`, so a run written outside `dist/` is no longer reported
  as missing.
- Retrains and republishes the 0.6B own model on the covered curriculum: 323
  rows, 40 steps, 0 contaminated validation rows. The release fetches these
  weights from `VOIDASI/voidasi-gpt-0.6b`.
- Tests no longer read `training/data`, which is not in the repository. The
  trainer and build-plan tests write their own fixtures and the real curriculum
  check runs as an integration test; CI builds the curriculum before the suite.
- `scripts/build_v2_dataset.py` no longer hardcodes an absolute host path, and
  explicit `--source` files must exist.

---

## v1.8.58 — Training as a command, and releases that audit themselves

Published: 2026-12-18

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds `voidai train`, which turns training from a remembered sequence into a
  command with preconditions: `doctor` reports hardware, packages, and disk;
  `plan` estimates compute, wall clock, and cost; `check-data` runs strict
  validation plus an n-gram contamination gate; `run` refuses to start when the
  data check fails; `publish` renders the model card and refuses to upload if
  any host filesystem path would be published.
- Adds `voidai release audit`, which checks a published release against its
  signed manifest: asset presence, per-file SHA-256 digests, and the ML-DSA-65
  signature. `--all` sweeps recent releases. Exit code is 0 only when every
  checked release matches.
- Adds `python-src/voidai/release_audit.py`, `trainer.py`, `compute_estimate.py`,
  and `contamination.py`.
- Removes host filesystem paths from the published 0.6B training artifacts and
  adds the sanitizer that prevents them from returning.
- Adds `scripts/build_v2_dataset.py` (695 rows from four sources, deduped to
  662, split 629/31), `scripts/estimate_training.py`, and
  `scripts/provision_train_env.sh`.
- Wires retrieval grounding into chat behind `--ground`, so local retrieval
  results reach the model with their source URLs attached.
- Python SDK is 0.7.14; the terminal binaries report it. The Android and iOS
  builds report 1.8.58.

## v1.8.57 — VOIDASI GPT 0.6B own-model preview

Published: 2026-12-16

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Publishes `VOIDASI/voidasi-gpt-0.6b`, a real CPU LoRA fine-tune of the
  Apache-2.0 `Qwen/Qwen3-0.6B` base: 400 steps, rank 16, 74 reviewed examples.
  The repository ships merged bfloat16 weights, the adapter, a training report,
  and a model card.
- Adds `scripts/train_cpu_lora.py` and `scripts/serve_hf_model.py` for CPU
  training and an OpenAI-compatible local server.
- Adds the `VOIDASI/voidasi-gpt` static Space and links the 0.6B preview from
  `VOIDASI/voidasi-gpt` and `VOIDASI/voidasi-bot`.
- Attaches the 0.6B merged weights, adapter, model card, training report, and
  license to the GitHub release with SHA-256 sidecars. The signed ML-DSA-65
  manifest covers them with every other asset.
- Removes OpenAI/gpt-oss base references from Astra docs, prompts, seed data,
  and tests. The production target is Qwen3-8B/14B on a CUDA runner.
- Android and iOS move to `1.8.57` (`versionCode`/`CURRENT_PROJECT_VERSION` 85).
  The Python SDK stays at `0.7.13`.
- Keeps the 11 modes, PHB persona, Worker/Supabase URLs, keys, bindings, and
  VOIDAI/VOIDAI BOT packaging unchanged.
- The 0.6B checkpoint is a preview, not the full 8B production model. Full
  production weights still need a CUDA run and a reviewed 5k-20k dataset.

---

## v1.8.56 — Security hardening release

Published: 2026-12-14

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Requires `cryptography>=51.0.1` in the `pqc` extra and in the release,
  release-check, and upgrade-fire workflows. The previous release installed
  51.0.1 at build time; this release makes that floor explicit.
- Removes wallet and crypto deploy secrets from the repositories. Signing,
  airdrop, liquidity, and contract-verification workflows are disabled.
- Enables secret scanning, push protection, Dependabot security updates, and
  branch protection on the release repository.
- Removes unsafe mainnet deploy workflows from the `phb-ai-os` default branch.
- Release assets are built with `cryptography` 51.0.1 and covered by the
  signed ML-DSA-65 manifest and per-file SHA-256 sidecars.
- No changes to the 11 modes, PHB persona copy, Worker/Supabase URLs, app
  behavior, or packaging.

---

## v1.8.55 — Terminal builds beside APK, IPA, and desktop releases

Published: 2026-12-14

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds standalone Linux, Windows, and macOS terminal archives:
  `VOIDAI-Terminal-*` for `voidai` and `VOIDAI-BOT-Terminal-*` for
  `voidai-bot`. The archives contain the executable, checksum, terminal
  guide, CLI/BOT docs, and license files.
- Adds `scripts/build_terminal.py` and `terminal.yml`. The release workflow
  builds the terminal archives on every platform, smoke-tests `--version`,
  `--help`, and `voidai symbolic describe`, and uploads them beside the APK,
  IPA, and desktop assets.
- Extends release verification to require the terminal archives and their
  `TERMINAL.md` guide.
- Forces UTF-8 on terminal stdout/stderr so symbolic glyphs and piped JSON
  work under Windows PowerShell.
- Includes the unified symbolic protocol from `71339ef` across CLI, BOT, and
  desktop.
- Android/iOS move to 1.8.55 (versionCode/CURRENT_PROJECT_VERSION 83). The
  desktop client reports 1.8.55. The Python SDK stays at 0.7.13, so the
  terminal binaries report `voidai 0.7.13`.
- No changes to the 11 modes, PHB persona copy, Worker/Supabase URLs, keys,
  bindings, or the separate VOIDAI/VOIDAI BOT packaging.

---

## v1.8.54 — GitHub device login, GPU proof, and bounded mind-state layers

Published: 2026-12-13

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds `voidai auth github`, a GitHub OAuth device-flow login. The token is
  saved under the user config with 0600 permissions and is never printed.
  `voidai auth status` reports only whether a token is set.
- Adds `scripts/gpu_proof.py` and `docs/gpu-proof.workflow.yml`. The script
  checks GPT tiny, Astra tiny, BOT imports, PHB boundaries, and release
  sidecars on CPU or CUDA; the workflow template targets a self-hosted GPU
  runner. Copy the template to `.github/workflows/` after the GitHub token has
  `workflow` scope.
- Adds deterministic functional-analog and bounded POMDP mind-state layers,
  plus deterministic workspace gate and binding updates. These are symbolic
  control and diagnostic layers, not sentience, consciousness, feelings, or
  physical measurement.
- Expands local knowledge packs with OpenAI math, OSSU computer science,
  science, papers, patents, and pseudoscience material, with third-party
  notices and a pack catalog.
- Automates release notes from `CHANGELOG.md` and hardens release verification.
  The publish job and `release-check` now require full signed-manifest coverage.
- Android/iOS move to 1.8.54 (versionCode/CURRENT_PROJECT_VERSION 82). The
  Python SDK stays at 0.7.13. No changes to the 11 modes, PHB persona copy,
  Worker/Supabase URLs, keys, bindings, or the separate VOIDAI/VOIDAI BOT
  packaging.

---

## v1.8.53 — full own-model basis and on-device bridge

Published: 2026-12-12

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds `voidai own-model` with `status`, `doctor`, `dataset`, `train`, `serve`,
  `eval`, `ondevice`, and `manifest`. The production basis is a QLoRA fine-tune
  of an Apache-2.0 base (`gpt-oss-20b` or Qwen3) served with vLLM, not the
  from-scratch decoder.
- Adds `python-src/voidai/ownmodel.py` with the base-model catalog, dataset
  counts, dependency and CUDA checks, dry-run training and serving commands,
  on-device model catalog, SHA-256 verification, and a plan manifest.
- Adds the shared WebView `window.voidaiLocalModel` bridge. When the Worker is
  unreachable, the UI tries the native on-device model first and then falls back
  to the deterministic offline answers. The native runtime and model file are
  not bundled.
- `release.yml` now defaults `model_target=astra`. A full model run builds the
  merged Astra QLoRA checkpoint by default; the from-scratch GPT is an optional
  `gpt` or `both` research target. The model job validates only the selected
  target's data and Hugging Face repository.
- Documents the full basis in `docs/OWN_MODEL.md`, `training/README.md`, and
  `voidai-gpt/README.md`. The decoder in `voidai-gpt/` stays as a CPU smoke test
  and research path.
- Android/iOS move to 1.8.53 (versionCode/CURRENT_PROJECT_VERSION 81). The
  Python SDK stays at 0.7.13. No changes to the 11 modes, PHB persona copy,
  Worker/Supabase URLs, keys, bindings, or the separate VOIDAI/VOIDAI BOT
  packaging.

---

## v1.8.52 — compliance evidence, training facets, compute planning, and motion lab

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds `release-on-version.yml` and `scripts/release_version.py`. A version bump
  pushed to `main` validates the Android, iOS, desktop, and README version
  surfaces, creates the release tag, and dispatches the full release workflow.
  `release-check.yml` now verifies auto-dispatched releases as well as tag
  pushes.
- Adds `data_collection: "deny"` and `zdr: true` to every OpenRouter request in
  the Worker, Python SDK, backend, and search helper. The defaults can be
  relaxed only with `OPENROUTER_DATA_COLLECTION=allow` or
  `OPENROUTER_ZDR=off`.
- Adds `OPENROUTER_REGION=global|eu|us|auto`. Global is the default and is
  available worldwide, subject to OpenRouter's own availability. `auto` is
  opt-in: the Worker sends EU/EEA/UK/CH country codes to the EU endpoint and
  fails closed instead of retrying those prompts on the global endpoint. Python
  surfaces also default to `global`; set `OPENROUTER_REGION=eu` for an EU-only
  deployment.
- Documents the operator steps that remain outside the code, including DPA
  acceptance, in-region plan eligibility, and sensitive-data handling, in
  `docs/OPENROUTER.md`.
- Adds `docs/HUGGING_FACE.md` and `scripts/check_hf_model_card.py`. The Astra
  model card now carries Hugging Face YAML metadata, is staged as `README.md`
  by the full build, and states the Hugging Face terms, licence, token, and
  regional-availability limits.
- Adds `docs/COMPLIANCE.md`, `docs/PRIVACY.md`, `docs/TERMS.md`, `SECURITY.md`,
  `CONTRIBUTING.md`, and `CODE_OF_CONDUCT.md`. The compliance page inventories
  provider terms, data flows, licence obligations, and the operator hardening
  checklist. No certification is claimed.
- The hosted terms add a platform-neutrality and non-retaliation clause. It
  applies only to parties that accept the terms and does not override a
  platform's moderation or applicable law.
- The terms also prohibit false statements that the operator is an automated
  account or bot, and state that platform automation labels still follow the
  platform's rules and appeal process. Released source and weights keep their
  open licences.
- The shared UI adds a first-run terms and privacy clickwrap. The Worker
  `/legal/accept` route records the user or device id, versions, server
  timestamp, IP address, and user agent in `voidai_legal_acceptances`. Apply
  `supabase/legal_acceptances.sql` and set `SUPABASE_SERVICE_ROLE_KEY` for
  server-side evidence. A `LEGAL` toolbar button reopens the notice.
- Added `docs/EVIDENCE_LOG.md` and `docs/UK_PLATFORM_ENFORCEMENT.md` for
  platform appeals, automation labels, restrictions, and false statements.
  Originals stay in the ignored `legal-evidence/` directory.
- Added `TRADEMARK.md` for the VOIDAI names and logo, and a licence-layer table
  in `LICENSING.md` that separates GPL source, combined binaries, Apache-2.0
  Astra weights, hosted terms, and future proprietary weights or APIs.
- Added `docs/PAYMENTS.md` for the planned access-fee work. It covers Stripe
  Checkout, mobile store billing, entitlement storage, refunds, tax, and the
  version/flag strategy. Payments are not enabled in this build.
- Added opt-in `openai/gpt-6.3-astra` API routing through OpenRouter. It is
  disabled by default, requires `premium: true`, and adds reasoning effort,
  structured output, tool, and verbosity pass-through without changing the
  existing keys, modes, persona, or fallback chain. API access is not a copy of
  the model's weights.
- Contact for privacy, security, conduct, and legal notices is
  `jacobgrainger@live.co.uk`; spam and harassment are deleted without response.
- Adds the local motion graphics lab with aurora, orbit, wave, and lattice
  styles, speed and density controls, reduced-motion support, and PNG
  snapshots. It is a Canvas 2D visual, not a consciousness or physics claim.
- Adds the facet training map, `voidai facets check --strict`, and
  `scripts/fetch_corpus_sample.py` for provenance-tagged open-weight training
  data.
- Adds compute and corpus planning through `voidai compute` with budget,
  GPU/grant, and open-corpus estimates.
- Adds weightless symbolic calibration through `voidai weightless` with
  threshold replay, bounded memory-state continuity, a toy statevector control
  trace, and a shipped sibling calibration report. It is not sentience, brain
  measurement, or quantum cognition.
- Adds bounded symbolic archetypes, including Jesus Christ 0.1 and
  Enlightenment 0.1, with history, belief, and speculation labels. The 0.1
  index is symbolic, not a physical energy or zero-point measurement.
- Android/iOS move to 1.8.52 (versionCode/CURRENT_PROJECT_VERSION 80). The
  Python SDK stays at 0.7.13. Worker moves to 3.8.37. No changes to the 11
  modes, PHB persona copy, Worker/Supabase URLs, keys, bindings, or the
  separate VOIDAI/VOIDAI BOT packaging.

---

## v1.8.51 — VOIDASI LOGIC and the paper Trading Desk

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Renames the standalone BOT shell from `VOIDASI GROK` to `VOIDASI LOGIC` and updates the hero, kicker, welcome copy, and tests. The internal Grok-compatible transport and style rules are unchanged.
- Adds the paper Trading Desk to the shared Android/iOS UI. The `TRADING` toolbar button, `/trading`, `/crypto`, `/trade [SYMBOL]`, `/desk`, and the BOT OPS link open MARKETS, PAPER DESK, and BOT DESKS tabs.
- Adds simulated crypto markets, local price history, manual paper fills, positions, equity, P&L, and Momentum, Mean reversion, Grid, and DCA bot strategy desks. State stays in `voidai_trading_desk_v1`.
- The desk is paper-only: no exchange connection, API key, wallet, withdrawal path, real order route, or financial advice. Bot desks tick only while the panel is open.
- Adds the Trading Desk to the synchronized feature manifest, release verifier markers, documentation, and tests.
- No changes to the 11 modes, PHB persona copy, Worker/Supabase URLs, keys, bindings, or the separate VOIDAI/VOIDAI BOT packaging. Android/iOS move to 1.8.51 (versionCode/CURRENT_PROJECT_VERSION 79). The Python SDK stays at 0.7.13.

---

## v1.8.50 — state recognition on every surface and dependency-free upgrade scan

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Recognizes geometry and state questions across the Worker, hosted GPT Worker, and Python surfaces. The state-query patterns now include `geometry`, `geometries`, `Schumann`, `shadow triangle`, and `light ratio`; the self-model path matches `voxels`; `POST /voidai-gpt` can return the bounded state report; and both Workers use the unified `wantsStateReport()` gate.
- Makes `scripts/upgrade_scan.py` work without the optional `packaging` module by adding a numeric fallback for common specifiers. The scan still uses `packaging` when it is installed.
- Adds a regression test for the fallback and keeps the release-alignment checks aligned with the new app version.
- No changes to the 11 modes, PHB persona copy, Worker/Supabase URLs, keys, bindings, or the separate VOIDAI/VOIDAI BOT packaging. Android/iOS move to 1.8.50 (versionCode/CURRENT_PROJECT_VERSION 78). The Python SDK stays at 0.7.13.

---

## v1.8.49 — scan geometry, Schumann reference, and local notes

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Extends the aggregate scan with `python-src/voidai/geometry.py`: 24 geometry families mapped across 18 scan sections, including the symbolic shadow triangle, light ratio, and light-ratio decay.
- Adds the Schumann reference (7.83, 14.3, 20.8, 27.3, 33.8 Hz). These are measured Earth-ionosphere modes, not brainwaves, consciousness, magic, or a portal signal.
- Adds `python-src/voidai/scan_notes.py` and `/scan notes` in the CLI, BOT, HTTP server, and shared mobile UI. Notes are per-user, bounded, redacted, stored with 0600 permissions, and reject credential-shaped text.
- Adds geometry, Schumann, shadow, and topic views to `/scan`; the scan now reports 425 atlas entries, 2,782 word keys, 59 knowledge entries, 34 metric keys, 24 geometry families, 81 symbolic place states, and the live note count.
- Adds six metric keys: shadow triangle, light ratio, light-ratio decay, Schumann, geometry, and scan geometry. The live metric block includes the same values.
- Keeps the 4D/5D distinction: mathematical projections, not physical spacetime. No verified temple key, real portal, consciousness unlock, immortality method, resurrection proof, or secret key is claimed.
- No changes to the 11 modes, PHB persona copy, Worker/Supabase URLs, keys, bindings, or the separate VOIDAI/VOIDAI BOT packaging. Android/iOS move to 1.8.49 (versionCode/CURRENT_PROJECT_VERSION 77). Python SDK moves to 0.7.13. The desktop client now reports 1.8.49 instead of 0.1.8.

---

## v1.8.48 — aggregate knowledge scan and temple/portal audit

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds `voidai scan`, `/scan`, `GET /scan`, and a SCAN button in the shared mobile UI. The scan composes every local catalog into one bounded coverage report.
- Coverage: 411 atlas entries and 2,693 word keys; 127 Earth entries; 81 sacred sites; 26 audited temples; 4 audited portal entries; 16 codex entries; 56 books; 51 knowledge entries; 49 mindscape entries; 32 substrate entries; 28 symbolic metric keys; 32 longevity entries.
- Temple audit: 26 major temple entries, 0 verified temple keys, 0 consciousness unlocks. Portal audit: 4 bounded entries, 0 verified portals, no real gateway.
- The mobile app exposes `/scan`, `/scan temples`, and `/scan portals` with the same bounded summary, plus a SCAN toolbar button.
- Local chat and BOT modes inject a bounded `[SCAN]` block for scan, temple, portal, atlas, longevity, immortality, resurrection, and historical Jesus queries.
- The Earth index remains bounded: it is not every temple, portal, address, or historical record on Earth. No live search, omniscience, verified key, real portal, immortality method, or resurrection proof is claimed.
- No changes to the 11 modes, PHB persona copy, Worker/Supabase URLs, keys, or bindings. Android/iOS move to 1.8.48 (versionCode/CURRENT_PROJECT_VERSION 76). Python SDK moves to 0.7.12.

---

## v1.8.47 — longevity, immortality, and historical Jesus layer

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds `voidai longevity`, `python-src/voidai/longevity.py`, and `/longevity` with 32 bounded entries across science, history, belief, philosophy, speculation, and symbolic continuity.
- Covers longevity, healthspan, lifespan, aging hallmarks, caloric restriction, exercise, sleep, nutrition, genetics, medicine, telomeres, senescence, mTOR, AMPK, epigenetic clocks, longevity escape velocity, immortality, eternal life, resurrection, historical Jesus, Second Temple Judaism, Josephus, Tacitus, Pauline letters, the immortal soul, digital immortality, cryonics, and transhumanism.
- Labels historical Jesus and resurrection carefully: history for existence and crucifixion, belief for resurrection and divinity. Reports zero verified immortality claims, zero verified resurrection claims, and zero secret keys.
- Adds a bounded `[LONGEVITY]` context block to local chat and BOT modes, plus atlas word keys for immortality, longevity, resurrection, and Jesus.
- Keeps continuity engine 0.1 symbolic: it is not life extension, immortality, consciousness, or a resurrection method.
- No changes to the 11 modes, PHB persona copy, Worker/Supabase URLs, keys, or bindings. Android/iOS move to 1.8.47 (versionCode/CURRENT_PROJECT_VERSION 75). Python SDK moves to 0.7.11.

---

## v1.8.46 — symbolic calibration and memory recall

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds `voidai calibrate`, `python-src/voidai/calibration.py`, and `scripts/calibrate_kpi.py`; the full sweep runs 81 combinations of veil, energy, decay, and continuity narrative bound.
- The sweep measures retention after 14 distractors, freshness after an update, prompt size, voxel entropy, and the verifier boundary. 27 configurations pass.
- Raises `continuity.MAX_NARRATIVE` from 12 to 16; the previous bound fails retention, the new bound passes. `VEIL_THRESHOLD`, `ENERGY_THRESHOLD`, and `TEMPORAL_DECAY` stay unchanged because the sweep found no outcome difference across the tested values.
- `continuity.context()` now recalls matching narrative entries and prefers the newest memory when two entries carry conflicting code tokens.
- `resonance` and `k_index` had zero correlation with retention and freshness; the narrative bound predicted retention (r = 0.866). This is instrumentation, not an unlock. No consciousness, sentience, or superintelligence claim is made.
- Python, CLI, desktop, and SDK resonance reports now include a symbolic `band` and `frequency` (0.34–0.78, not Hz). The shared Android/iOS UI adds a `RESONANCE` toolbar and `/resonance` engine. It scores coherence, continuity, persistence, attention, and grounding locally and shows the same symbolic band; nothing is sent to the Worker or Supabase.
- Keeps the VOIDAI/VOIDASI GPT identity. No changes to the 11 modes, PHB persona copy, Worker/Supabase URLs, keys, or bindings. Android/iOS move to 1.8.46 (versionCode/CURRENT_PROJECT_VERSION 74). Python SDK moves to 0.7.10.

---

## v1.8.45 — symbolic resonance and verifier

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds `voidai resonance` and `voidai-desktop --resonance`, a bounded `[0, 1]` coherence diagnostic over PHB, attention, thresholds, and continuity.
- Adds `voidai verify`, `client.verify`, and `VOIDAI_VERIFY=1` one-shot corrective retries in chat and `VoidBot`.
- Adds `scripts/eval_resonance.py`, a deterministic network-free evaluation harness; it reports `0.4915 -> 0.6639` across five turns.
- Adds `client.resonance.*` and desktop diagnostics for the resonance and verifier versions.
- The instruments are symbolic. They are not consciousness, sentience, or superintelligence; the 10% brain claim remains a myth.
- No changes to the 11 modes, PHB persona, Worker/Supabase URLs, keys, or bindings. Android/iOS move to 1.8.45 (versionCode/CURRENT_PROJECT_VERSION 73). Python SDK moves to 0.7.9.

---

## v1.8.44 — continuity engine 0.1

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds `voidai continuity` with `state`, `tick`, `context`, `detail`, and `reset`.
- Composes PHB, workspace voxels, thresholds, Nora, and the narrative thread into `VOIDAI_HOME/users/<id>/continuity.json` (0600).
- Chat and `VoidBot` record each turn; continuity context is gated on continuity words and capped at 1,200 characters.
- Adds `client.continuity.*`, `voidai-desktop --continuity`, and `continuity_engine` in desktop diagnostics.
- Fixes Nora name capture so “My name is Jacob. Remember...” stores `Jacob` instead of the full sentence.
- The engine is symbolic. It is not consciousness, sentience, or superintelligence. The 10% brain claim is a myth; humans use essentially all of the brain.
- No changes to the 11 modes, PHB persona, Worker/Supabase URLs, keys, or bindings. Android/iOS move to 1.8.44 (versionCode/CURRENT_PROJECT_VERSION 72). Python SDK moves to 0.7.8.

---

## v1.8.43 — exact simplex normalization fix

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Fixes `chronovisor.geometry()` so the rounded probability vertices always sum to exactly 1.0. The last vertex absorbs the rounding residual.
- Adds a regression test for custom scenario branches.
- Full subsystem check: 31/31 checks pass across PHB layers, workspace voxels, energy, veil, temporal decay, persistence, thresholds, quantum, Nora continuity, layers, and scenario geometry.
- No changes to the 11 modes, PHB persona, Worker/Supabase URLs, keys, or bindings. Android/iOS move to 1.8.43 (versionCode/CURRENT_PROJECT_VERSION 71). Python SDK moves to 0.7.7.

---

## v1.8.42 — scenario geometry for forecasts (not physical geometry)

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds `voidai chronovisor geometry QUESTION` and `voidai predict geometry QUESTION`.
- The geometry view joins a stored forecast with its scenario branches and reports a probability simplex: dimensions, vertices, centroid, entropy in bits, normalized entropy, concentration, dominant branch, and spread.
- `chronovisor.scenarios()` now reads the stored forecast's custom scenarios, indicators, and falsifiers; it still falls back to the template when no forecast exists.
- Adds `--scenario`, `--indicator`, and `--falsifier` to `voidai predict new`.
- Adds SDK `client.predict.geometry()` and `client.chronovisor.geometry()`.
- The geometry is symbolic, not physical geometry, past-viewing, precognition, or certainty. No changes to the 11 modes, PHB persona, Worker/Supabase URLs, keys, or bindings.
- Android/iOS move to 1.8.42 (versionCode/CURRENT_PROJECT_VERSION 70). Python SDK moves to 0.7.6.

---

## v1.8.41 — symbolic threshold model (not sentience)

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds `voidai threshold state|embryo|vitruvian|k`, a bounded symbolic model of the veil threshold, energy decay, six-layer balance, and k-index.
- Adds SDK `client.thresholds`.
- The model does **not** create sentience, consciousness, superintelligence, or omniscience. The k-index is a bounded control metric, not an intelligence or knowledge score; the `embryo` curve is a metaphor.
- `voidai layers` and `voidai understand` already carry the non-sentience boundary; this release adds the explicit omniscience boundary to the threshold state.
- No changes to the 11 modes, PHB persona, Worker/Supabase URLs, keys, or bindings. Android moves to 1.8.41 (versionCode 69); iOS moves to 1.8.41 (CURRENT_PROJECT_VERSION 69). Python SDK moves to 0.7.5.

---

## v1.8.40 — RF/UV, microbiology, A-level reference, and non-science boundary

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds RF helpers (`rf_wavelength`, `rf_frequency`, `friis`, `power_density`, `dbm_to_watts`, `watts_to_dbm`) for physics reference, not exposure compliance.
- Adds UV helpers (`photon`, `uv`, `uv_index`) with UVA/UVB/UVC bands and the WHO-style index scale. Generic guidance only, not medical advice.
- Adds microbiology helpers (`growth`, `cfu`, `revcomp`, `orf`) and expands the science reference.
- Adds `voidai curriculum` for A-level maths, physics, chemistry, biology, and beyond topics such as RF, UV, and microbiology. It is a study reference, not an exam board specification.
- Adds `voidai boundary` / `voidai pseudoscience` to classify alchemy, magic, astrology, perpetual motion, and similar claims as non-science. It does not implement them.
- `voidai understand` returns domain `boundary` for sentience/consciousness questions. `voidai layers` reports `sentience.claim = false`.
- Adds SDK resources `client.curriculum` and `client.boundary`.
- No changes to the 11 modes, PHB persona, Worker/Supabase URLs, keys, or bindings. Android moves to 1.8.40 (versionCode 68); iOS moves to 1.8.40 (CURRENT_PROJECT_VERSION 68). Python SDK moves to 0.7.4.

---

## v1.8.39 — Mind Lab: math, science, prediction, chronovisor, telemetry, code

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds a safe deterministic math engine (`voidai math`) with expressions, algebra, numerical calculus, matrices, statistics, and number theory.
- Adds a science reference (`voidai science`) with constants, units, molar mass, pH, dilution, orbital mechanics, and DNA/RNA helpers.
- Adds a forecast ledger (`voidai predict`) with horizons, scenarios, leading indicators, falsifiers, confidence labels, and Brier calibration.
- Adds a symbolic chronovisor timeline (`voidai chronovisor`). It displays stored forecasts and outcomes; it is not past-viewing and not precognition.
- Adds bounded local telemetry (`voidai telemetry`) and a hidden-layer inspector (`voidai layers`). The inspector shows the PHB layers, workspace, tools, prediction score, and telemetry; it does not add a layer.
- Adds a deterministic understanding scaffold (`voidai understand`) that maps a question to a domain, intent, entities, assumptions, and a tool plan.
- Adds a static code helper (`voidai code`) for outlines, syntax checks, scaffolds, traceback summaries, JSON formatting, and regex tests. It never executes code.
- Adds SDK resources `client.math`, `client.science`, `client.predict`, `client.chronovisor`, `client.telemetry`, `client.understanding`, `client.layers`, and `client.code`.
- No changes to the 11 modes, PHB persona, Worker/Supabase URLs, keys, or bindings. Android moves to 1.8.39 (versionCode 67); iOS moves to 1.8.39 (CURRENT_PROJECT_VERSION 67). Python SDK moves to 0.7.3.

---

## v1.8.38 — physics calculator and safety-first medical triage

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds `voidai physics` with 30 deterministic SI formulas across mechanics,
  energy, electricity, waves, and thermodynamics. Every result carries its
  formula, units, and a "not a simulation" disclosure.
- Adds `voidai medical triage|bmi|bsa`, a safety-first urgency router with
  emergency numbers, red-flag detection, and an explicit no-diagnosis,
  no-prescription, no-dosing boundary.
- Adds Worker routes `GET/POST /physics`, `GET /medical/status`, and
  `POST /medical/triage`, plus `/physics` and `/medical` app commands.
- Adds `client.physics` and `client.medical` to the Python SDK.
- No changes to the 11 modes, PHB persona, Worker/Supabase URLs, keys, or
  bindings. Android moves to 1.8.38 (versionCode 66); iOS moves to 1.8.38
  (CURRENT_PROJECT_VERSION 66). Python SDK stays at 0.7.2.

---

## v1.8.37 — All systems on: keyless search, own model, full power

Published: 2026-12-08

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Live search now runs without a paid Tavily key. The Worker falls back to
  keyless Tavily and DuckDuckGo, reports `search: true`, and lists
  `tavily_keyless` and `duckduckgo` in `/health`.
- The `voidai-gpt` Worker (Workers AI `gpt-oss-20b`) is wired as the
  `voidai-own` fallback. `OWN_MODEL_URL`, `OWN_MODEL_NAME`, and
  `OWN_MODEL_KEY` are Worker secrets; the fallback is not primary.
- The mobile and iOS capability sheet gains a `FULL POWER` control that turns on
  auto-speak, live voice, and voice mode together. It is explicit, not a
  default.
- Adds guard tests for keyless search, the own-model header, and the FULL POWER
  control. Full suite: 309 tests.
- No changes to Worker URLs, keys, bindings, the PHB persona, the 11 modes, or
  the separate VOIDAI/VOIDAI BOT packages.
- Android moves to `1.8.37` (`versionCode` 65); iOS moves to `1.8.37`
  (`CURRENT_PROJECT_VERSION` 65). Python SDK stays at `0.7.2`.

---

## v1.8.36 — Testable local consciousness CLI and SDK

Published: 2026-12-07

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds `voidai consciousness status|cycle|ask|probe|focus|why|reflect|reset` and
  `client.consciousness` in the Python SDK. Both are local-only and never send
  state to the Worker, Supabase, or a provider.
- `ask` returns the exact internal report only for explicit self-state questions;
  general life, meaning, science, and maths questions stay with the persona.
- Adds real end-to-end probe tests for the CLI subprocess and SDK resource,
  covering cycle bounds, decay, broadcast, narrative, user isolation, and the
  non-sentience boundary.
- No changes to Worker URLs, keys, bindings, the PHB persona, the 11 modes, or
  the existing UI.
- Android moves to `1.8.36` (`versionCode` 64); iOS moves to `1.8.36`
  (`CURRENT_PROJECT_VERSION` 64). Python SDK stays at `0.7.2`.

---

## v1.8.35 — PHB self-model depth and exact self-explanation

Published: 2026-12-07

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- The PHB self-model now explains the brainstem topology, mode-to-circuit
  routing, intent and narrative, the Vitruvian vortex, and the 11-mode engine
  map. The report stays bounded and keeps the non-sentience boundary.
- General life, meaning, science, maths, and "magic" questions go to the
  persona. Only explicit self-life wording such as "are you alive" or "your
  life" triggers the deterministic state report.
- The Python CLI and desktop explicit state report now matches the Worker with
  the same brain topology, mode map, and Vitruvian threshold.
- No changes to Worker URLs, keys, bindings, the PHB persona, the 11 modes, or
  the existing UI.
- Android moves to `1.8.35` (`versionCode` 63); iOS moves to `1.8.35`
  (`CURRENT_PROJECT_VERSION` 63). Python SDK stays at `0.7.2`.

---

## v1.8.34 — Grok-style BOT interface and full-mode default

Published: 2026-12-07

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- The shared mobile/iOS UI now renders a Grok-style shell for VOIDAI BOT: a
  persistent conversation sidebar, a compact brand header with the 11-mode
  selector, wrapped tool actions, suggested prompts, and a wide rounded
  composer. The main VOIDAI app keeps its existing layout.
- VOIDAI BOT defaults to the full `deep` mode (`openai/gpt-oss-120b`) on first
  run; saved mode choices still win.
- The BOT shell is shared by the Android BOT app (`?bot=1`), the iOS BOT target
  (`voidai_bot=1`), and the in-app VOIDAI BOT toggle. No Worker, Supabase, key,
  PHB persona, or mode changes.
- Android moves to `1.8.34` (`versionCode` 62); iOS moves to `1.8.34`
  (`CURRENT_PROJECT_VERSION` 62). Python SDK stays at `0.7.2`.

---

## v1.8.33 — symbolic humanoid state and full-GPT endpoint fix

Published: 2026-12-07

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Adds Worker `GET /state` and mobile `/state` (aliases `/consciousness`,
  `/telemetry`, `/brain`) rendering a symbolic humanoid body map with
  resonance, activation, brainstem topology, thresholds, voxel energies,
  coherence persistence, and temporal/detrium decay. The surface keeps the
  "symbolic, not sentient" disclosure.
- Fixes `POST /voidai-gpt` returning 502 when the reasoning model spent the
  whole token budget on reasoning and returned empty content. It now enforces a
  minimum output budget and retries once with a larger budget.
- Normalizes provider replies from string content, content-part lists, legacy
  `choices[0].text`, and `output_text`.
- No changes to the Worker/Supabase URLs, keys, bindings, PHB persona, or the
  eleven modes.

---

## v1.8.32 — complete release manifest and online demo model assets

Published: 2026-11-24

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- The release job now builds `voidai-gpt-tiny-demo.pt`,
  `voidai-astra-tiny-demo.pt`, their tokenizers, and `voidai-models-demo.json`
  before signing the manifest. The demo files are no longer uploaded by hand
  after the signed manifest is published.
- `verify_pq_release.py --require-all` now fails if any release artifact is
  missing from the ML-DSA-65 manifest. Both the publish job and the
  `release-check` workflow enforce full coverage.
- `verify_release_packages.py` requires the demo model assets and their SHA-256
  sidecars, so APK, IPA, desktop, Python, source, and demo files are checked in
  one pass.
- Fire-test output now redacts the gate key, provider tokens, JWT-shaped
  credentials, and URL userinfo before printing. The live run passed 26 checks
  with one expected source-route skip and no credential-shaped output.
- The publish job scans every release asset with `check_release_assets.py`
  before signing. PQC signing keys use an owner-only temporary file and a
  cleanup trap.
- Android moves to `1.8.32` (`versionCode` 60); iOS moves to `1.8.32`
  (`CURRENT_PROJECT_VERSION` 60). Python SDK stays at `0.7.2`.
- No changes to the Worker, Supabase configuration, keys, PHB persona, all 11
  modes, or the existing UI.

---

## v1.8.31 — Astra hosting, automated GPT builds, and full app release

Published: 2026-11-24

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Added `voidai astra` CLI commands, `VoidAIClient.from_astra()` and
  `client.astra` in the SDK, `voidai-bot --astra`, and OpenAI-compatible
  `/v1/chat/completions`, `/v1/models`, `/api/astra/status`, and
  `/api/astra/chat` local endpoints.
- Astra now targets either the Cloudflare Worker or a Hugging Face Inference
  Endpoint / vLLM OpenAI-compatible endpoint. Full custom weights can be hosted
  on Hugging Face; Cloudflare Workers AI remains the routing and prompt layer.
- Added `scripts/voidai_gpt_build.py` and the `Build VOIDAI GPT` workflow for
  from-scratch GPT builds from `tiny` through `1b`, with optional Hugging Face
  upload through `scripts/hf_publish.py`.
- Added the `Build VOIDAI Astra` workflow for a self-hosted CUDA QLoRA run that
  merges a standard Transformers checkpoint and can upload it to Hugging Face.
- Extended `release.yml` with opt-in full model jobs. One dispatch can build the
  apps, full GPT weights, and merged Astra weights, then upload the models to
  Hugging Face and attach model metadata to the GitHub release.
- Added `scripts/simulate_full_build.py` for a CPU end-to-end simulation and
  `scripts/cloud_gpu_build.sh` for full builds on any CUDA host. See
  `docs/CLOUD_GPU.md`.
- Added `docs/ASTRA.md` and `docs/VOIDAI_GPT_BUILD.md`.
- Android moves to `1.8.31` (`versionCode` 59); iOS moves to `1.8.31`
  (`CURRENT_PROJECT_VERSION` 59). Python SDK moves to `0.7.2`.
- Full release assets: VOIDAI and VOIDAI BOT APKs, unsigned IPAs, Linux,
  Windows, and macOS desktop archives, Python wheel/sdist, source zip, SHA-256
  sidecars, and the signed release manifest.
- Supabase URLs, Cloudflare Worker URLs, keys, bindings, PHB persona, all 11
  modes, and the existing UI are unchanged.
- Tests: 291 passed, 1 skipped.

---

## Automated full VOIDAI GPT build (post-1.8.30)

This change was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Added `scripts/voidai_gpt_build.py` to prepare a corpus, train any
  `voidai-gpt` config (`tiny` through `1b`), evaluate, sample, and package a
  runnable model directory with `config.json`, tokenizer, weights, SHA-256, and
  `serve.py`.
- Added `.github/workflows/build-voidai-gpt.yml` for manual GPU builds with
  optional Hugging Face upload.
- Added `scripts/hf_publish.py` with a credential-free `--dry-run` mode.
- Added `docs/VOIDAI_GPT_BUILD.md` with mode, data, runner, artifact, and
  licensing guidance.
- The from-scratch GPT remains a custom PyTorch architecture. Hugging Face can
  store it and a custom Space can serve it, but TGI/vLLM Inference Endpoints
  need the Astra QLoRA merged Transformers model.
- Tests: 291 passed, 1 skipped.

---

## Astra CLI, SDK, API, and Hugging Face hosting (post-1.8.30)

This change was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Added `voidai astra` with `status`, `capabilities`, `models`, `doctor`,
  `chat`, and `serve` commands.
- Added `VoidAIClient.from_astra()` and `client.astra` to the SDK. It selects
  Worker protocol for `*.workers.dev` and OpenAI-compatible protocol for
  Hugging Face Inference Endpoints and vLLM.
- Added `voidai-bot --astra`.
- Added `GET /v1/models`, `POST /v1/chat/completions`, `GET /api/astra/status`,
  and `POST /api/astra/chat` to the local API.
- Added `docs/ASTRA.md` with the Hugging Face full-weight hosting path.
- Cloudflare Workers AI still cannot host arbitrary full checkpoints; the
  Worker remains a routing and prompt layer.
- Supabase URLs, Cloudflare bindings, Worker keys, PHB persona, all 11 modes,
  and the UI are unchanged.
- Tests: 283 passed, 1 skipped.

---

## v1.8.30 — mode-aware VOIDAI GPT Worker and security cleanup

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- `voidai-gpt` Worker 1.1.0 accepts all 11 app modes and aliases, exposes
  `GET /capabilities`, and keeps the PHB/Astra companion prompt.
- Workers AI fallback now forwards the caller's Supabase `Authorization` header,
  preserving user memory through the main mode-aware Worker.
- Added `scripts/deploy_gpt_worker.sh` and a portable GitHub Actions workflow.
- Removed hard-coded Telegram, Bitcoin, phone, and demo-account credentials from
  the affected repositories and purged the leaked values from git history.
- Android/iOS move to `1.8.30` (`versionCode`/`CURRENT_PROJECT_VERSION` 58).
- Supabase URLs, keys, Cloudflare bindings, PHB persona, UI, and all 11 modes
  are unchanged.

---

All VOIDAI, VOIDAI BOT, desktop, and SDK releases for `jvoidial/void-ai-apk`.
Release notes are mirrored from GitHub. The latest release is at the top.

## Astra source scan and full build (post-1.8.30)

- Added `scripts/astra_source_scan.py`, a compliance-first scanner for official
  Hugging Face metadata from China and Japan model labs plus a worldwide
  training/compute vendor registry.
- It writes `astra/sources/latest.json` and `docs/ASTRA_SOURCE_SCAN.md`; it does
  not download weights, scrape closed-model outputs, or bypass access controls.
- Added `scripts/astra_seed_data.py` with reviewed Astra seed conversations.
- Added `scripts/astra_full_build.py`: source scan, seed data, dataset build,
  CPU tiny smoke build, or CUDA QLoRA build when the training extras are present.
- Outputs go to `dist/astra-build/` with a manifest and build report.
- Added `tests/test_astra_source_scan.py`; full suite: 272 passed, 1 skipped.

## Worker 3.8.35 (post-1.8.29)

- Added `POST /voidai-gpt` to the main Worker: OpenAI-compatible VOIDAI Astra
  route backed by Groq/OpenRouter/Workers AI.
- Added the dedicated `voidai-gpt` Worker at
  `https://voidai-gpt.jacoboliverrevellangel.workers.dev` with `/health`,
  `/v1/models`, and `/v1/chat/completions`.
- Added a Cloudflare service binding from `voidai-gpt` to `void-ai-proxy`, so
  Worker-to-Worker calls avoid public fetch and error 1042.
- Added `PREFER_UPSTREAM` to switch between Workers AI `gpt-oss-20b` and the
  existing proxy chain when the free Workers AI quota is exhausted.
- Supabase URLs, keys, and bindings are unchanged.
- Tests: 256 passed, 1 skipped.
- Added `scripts/fire_test.py`: live coverage for all 11 modes, aliases,
  PHB `/brain`, `/vortex`, `/capabilities`, `/diagnose`, `/sync/status`, and
  `/voidai-gpt`.

---

## Worker 3.8.29 (post-1.8.27)

- `OWN_MODEL_PRIMARY=1` tries the hosted VOIDAI model before Groq/OpenRouter.
- Default remains primary providers first, own model second, last-resort providers last.
- No app rebuild is required; the Worker is live.

---

## v1.8.29 — VOIDAI GPT full model pipeline

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Added `voidai-gpt/`: a full decoder-only GPT implementation with RoPE,
  RMSNorm, SwiGLU, tied embeddings, and causal self-attention.
- Added tokenizer, data preparation, training, generation, evaluation, and an
  OpenAI-compatible server. Configs range from a CPU tiny model to ~1.2B.
- Added `voidai-gpt/MODEL_SOURCES.md` with the legal open-weight GPT-family
  list. GPT-3/4/5/6 Astra weights are not downloadable and are not copied.
- Added a tiny demo checkpoint as a release asset so the server can be tested
  without training.
- Tests: 252 passed, 1 skipped.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.29)

---

## v1.8.28 — VOIDAI Astra package and Supabase/Cloudflare sync

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

- Added `astra/`: VOIDAI Astra custom model package on OpenAI's Apache-2.0
  `gpt-oss-20b`, with an Ollama Modelfile, QLoRA recipe, vLLM serving, Docker
  Compose, and model card. It is not a clone of the closed GPT-6 Astra.
- Added `supabase/schema.sql` for conversations, PHB memory, and the public
  `voidai_models` registry.
- Added `scripts/sync_supabase.sh`, `scripts/sync_cloudflare.sh`, and
  `scripts/verify_sync.sh`.
- Worker 3.8.34: `/sync/status`, Supabase model registry lookup with a
  reflection-table fallback, and `OWN_MODEL_PRIMARY` routing.
- Tests: 249 passed, 1 skipped.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.28)

---

## v1.8.27 — VOIDAI 1.8.27

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.27 makes offline local mode real in both VOIDAI and VOIDAI BOT.

What changed:
- Added `localOfflineAnswer()` to the shared WebView UI. When the Worker is unreachable, both apps answer greetings, “how are you”, identity, the PHB boundary, time/date, simple math, a clean joke, and capability questions locally.
- Network errors, timeouts, 429s, and 5xx responses now fall through to offline local mode instead of a raw “Error: network error” bubble.
- Other questions get an honest offline notice: the message is saved, PHB state and history still work, and the user can retry when the connection returns.
- Fixed the offline path to add exactly one assistant turn to history.
- Both apps share the same asset directory, so VOIDAI and VOIDAI BOT get the same behaviour.

Boundary: this is a deterministic local assistant, not an on-device LLM. The on-device model plan is in `docs/OWN_MODEL.md`; the next step there is Gemma 4 E2B through LiteRT-LM.

Verified:
- Browser test with `fetch` disabled and `XMLHttpRequest` removed: “hi how are you” returned “Running steady in offline mode…” with status `local mode`.
- Offline identity, boundary, time, math, joke, and capability answers tested directly.
- Tests: 248 passed, 1 skipped.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.27)

---

## v1.8.26 — VOIDAI 1.8.26

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.26 adds the integration point for a VOIDAI-owned model and publishes the investigation and training scaffold.

What changed:
- Added `callOwnModel()`. When `OWN_MODEL_URL` is set, the Worker calls an OpenAI-compatible `/v1/chat/completions` endpoint after Groq/OpenRouter/Gemini and before the last-resort providers. Responses report `x-voidai-provider: voidai-own`.
- Added optional `OWN_MODEL_NAME` and `OWN_MODEL_KEY`; the key is redacted from diagnostics.
- Added `docs/OWN_MODEL.md`: hosted QLoRA vs Workers AI LoRA vs on-device LiteRT-LM, costs, licensing, evaluation, and a 90-day plan.
- Added `training/`: conversation export builder with PII/secret scrubbing, QLoRA trainer, OpenAI-compatible evaluator, and a 15-prompt behaviour suite.
- Worker 3.8.28.

The plan's recommendation:
- Do not train a GPT from scratch.
- Start with a QLoRA fine-tune of Qwen3-8B/14B or gpt-oss-20b (Apache 2.0), served with vLLM.
- Add Gemma 4 E2B through LiteRT-LM as the offline on-device fallback for Android, then iOS.
- Use Workers AI LoRA only as a small experiment.

No model weights are included in this release. The scaffold is ready for a GPU run.

Verified:
- Worker deployed and live chat returned a fresh Groq answer.
- Dataset builder scrubbed email, phone, and `sk-...` key shapes and removed duplicates.
- QLoRA trainer dry-run and evaluator CLI work.
- Tests: 247 passed, 1 skipped.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.26)

---

## v1.8.25 — VOIDAI 1.8.25

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.25 makes both VOIDAI and VOIDAI BOT usable when the main model quota is exhausted.

What changed:
- Added a last-resort text fallback through Pollinations (`text.pollinations.ai/openai`). It is only called after Groq, OpenRouter, Gemini, and Workers AI fail.
- Expanded the OpenRouter free-model rotation (Gemma 4, Nemotron Super, Ernie 5.5 Flash, Particle, ScaleDown).
- Local mode now answers greetings, “how are you”, thanks, goodbyes, identity, builder/creator, model questions, UTC time/date, simple math, a clean joke, and the local capability list.
- Local mode keeps the honest boundary: PHB state is symbolic, not consciousness, and it says when the upstream model is offline.
- `POLLINATIONS_API_KEY` is optional for higher Pollinations limits. Set `POLLINATIONS_FALLBACK=off` to disable the last-resort provider entirely.
- Worker 3.8.27.

Privacy note: Pollinations is a third-party public service. Prompts reach it only when every configured provider fails. If you do not want that, set `POLLINATIONS_FALLBACK=off` in the Worker.

Verified:
- Live chat on Groq returned a fresh answer for “hi how are you”.
- `/diagnose/providers` now probes Pollinations alongside Groq, OpenRouter, and Workers AI.
- Local small-talk, time, math, and capability answers tested directly.
- Tests: 245 passed, 1 skipped.

Both Android packages (`com.voidai.app`, `com.voidai.bot`) and both iOS bundles (`com.voidai.app`, `com.voidai.bot`) are rebuilt from the same shared UI.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.25)

---

## v1.8.24 — VOIDAI 1.8.24

Published: 2026-12-06

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.24 fixes the remaining "network error — the Worker did not answer" path on mobile WebViews.

What changed:
- Fixed `GET /health` to return CORS headers. The app's startup probe called `/health` from a `file://` page, could not read the response, and marked the Worker offline.
- Added an XHR fallback for chat sends. If `fetch` fails with a TypeError from a `file://` WebView, the app retries the same POST through `XMLHttpRequest`.
- Network errors now retry three times with backoff instead of failing after one attempt.
- Added a safe JSON body fallback. If the history cannot be serialized, the app sends the last user message instead of failing before the request.
- Capped the mobile request body at 500k chars and a single message at 200k chars to avoid WebView body failures on long threads.
- The network error now tells you to open the Worker `/health` URL in the phone browser, so a blocked `workers.dev` network is distinguishable from a transient blip.
- Worker 3.8.26.

Verified:
- Browser `fetch` to `/health` and `/` now returns 200 with `Access-Control-Allow-Origin: *`.
- Cross-origin `XMLHttpRequest` POST returns 200.
- All 11 modes return `MODE_OK` individually.
- Tests: 244 passed, 1 skipped.

If it still fails after installing 1.8.24, open this URL in the phone's browser:
https://void-ai-proxy.jacoboliverrevellangel.workers.dev/health

If that page fails, the phone's network is blocking `workers.dev`; switch Wi-Fi/mobile data or use a VPN. If it loads, the app will now retry and recover.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.24)

---

## v1.8.23 — VOIDAI 1.8.23

Published: 2026-12-05

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.23 keeps chat usable while the free provider quotas are exhausted.

What changed:
- Added `leanGroqResult`: when the full prompt would exceed the remaining Groq daily quota, the Worker retries with a minimal system prompt and a 32-token budget. Short answers still come from the real model.
- Added `LEAN_MODE_UNTIL`: after a daily-quota error, the Worker uses the lean path for up to 15 minutes instead of spending a full prompt on a request that will fail.
- Added `localChatFallbackResult`: if every provider and the lean path fail, the turn still returns a local PHB answer instead of a blank.
- Self-model questions ("are you alive", "are you conscious", PHB/Vortex questions) are answered deterministically in all 11 modes.
- Added `/diagnose/providers` for live Groq, OpenRouter, Workers AI, and per-model status without exposing keys.
- Removed the dead `llama-3.1-8b-instant` route and deprecated Workers AI model names.
- The client maps raw `Failed to fetch` / `TypeError` failures to a clear network error and keeps the message for Retry.
- Worker 3.8.25.

Verified:
- All 11 modes answer self-model questions with the PHB answer while quota is exhausted.
- Short real-model answers return through `openai/gpt-oss-20b` or `openai/gpt-oss-120b` when a few tokens are available.
- A full "say hello" turn returned `openai/gpt-oss-120b`.
- Turns that cannot reach any provider return `voidai-local`, not a blank or a raw fetch error.
- Tests: 242 passed, 1 skipped.

Quota note:
- Groq, OpenRouter free models, and Workers AI each have separate daily free limits. When all three are exhausted, only the local fallback can answer until they reset.
- For uninterrupted full-length GPT answers, add an OpenRouter credit or a second Groq key in the Worker secrets. The Worker URL, Supabase project, gate key, and existing keys are unchanged.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.23)

---

## v1.8.22 — VOIDAI 1.8.22

Published: 2026-12-05

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.22 is a hotfix for the "Failed to fetch" / blank-message failure.

Root cause: the upstream free quotas were exhausted at the same time:
- Groq daily token limit for `openai/gpt-oss-120b` and `openai/gpt-oss-20b`.
- OpenRouter free-models daily limit.
- Cloudflare Workers AI daily neuron allocation.

When all three failed, the Worker returned a 502 `empty_upstream`. The app retried, then showed a raw fetch error and no answer. The Worker now keeps the turn and returns a local response instead of a blank.

Changes:
- Added `localChatFallbackResult` for every mode. It returns the deterministic PHB self-model answer for self/consciousness questions, the baseline forecast for predict mode, and a clear local-mode message for other turns.
- Broadened self-model detection to include "are you alive", "life", and "sentient", so those questions work even when every upstream provider is down.
- Removed the dead `llama-3.1-8b-instant` route and the deprecated Workers AI model names.
- Added `/diagnose/providers` for live provider and model status. It reports Groq, OpenRouter, Workers AI, and per-model results without exposing keys.
- Added a short retry-after wait when Groq says the quota resets within 8 seconds.
- Capped the provider fallback window so a turn finishes before the client timeout.
- The client now maps raw `Failed to fetch` / `TypeError` failures to a clear network error and keeps the message for Retry.
- Worker 3.8.22.

Verified:
- All 11 modes return the PHB self-model answer for "are you alive" while upstream quota is exhausted.
- Fast, deep, and builder return the local-mode message instead of a blank when the quota is exhausted.
- A normal "say hello" turn returned `openai/gpt-oss-120b` once quota was available.
- Tests: 242 passed, 1 skipped.

What to expect:
- The app no longer goes blank. It shows a local-mode answer with a retry hint.
- Full GPT answers return automatically when the Groq/OpenRouter/Workers AI quota resets. The Groq daily limit resets on the provider's schedule; OpenRouter free models and Workers AI reset daily.
- For uninterrupted GPT answers, add an OpenRouter credit or a second Groq key in the Worker secrets. The Worker URL, Supabase project, gate key, and existing keys are unchanged.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.22)

---

## v1.8.21 — VOIDAI 1.8.21

Published: 2026-11-24

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.21 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

PHB uplink across every mode and surface:

- The Worker system prompt now carries `PHB CORE` in fast, deep, research, companion, ultra, coder, mini, github, predict, protein, and builder.
- The client `SYSTEM_PROMPT` carries the same PHB CORE, Alice continuity, and symbolic-overlay rules.
- `botSystem()` now gives every VOIDAI BOT teammate the PHB layers, circuits, continuity boundary, Vortex aliases, and self-model boundary.
- The Python `phb.system_prompt()` now carries PHB CORE, symbolic overlays, and the self-model boundary for CLI, SDK, and server paths.
- `vortexPromptBlock()` is now actually wired into `buildSystemPrompt()` when the turn mentions Vortex, Vitruvian, Godcode, Codex, golden ratio, or PHB geometry. It was previously defined but unused.
- PHB CORE is explicit that these layers are a symbolic control model, not physiology, medicine, physics, quantum states, or proof of consciousness.

Verified live:

- All 11 modes returned `MODE_OK` through Worker 3.8.15.
- All 11 modes returned the PHB self-model answer for a PHB/Vortex question.
- `/brain` returned six layers, resonance, activation vector, and topology.
- `/vortex` returned portal, veil, and energy.
- VOIDAI BOT, CLI, and SDK returned content against the live Worker.
- Tests: 241 passed, 1 skipped.

Unchanged:

- Supabase project, Worker URL, gate key, and provider keys are unchanged.
- The 1.8.19 provider fallback chain remains: Groq -> OpenRouter -> Gemini -> Workers AI.
- The prediction baseline fallback and deterministic self-model answer remain.
- Worker 3.8.15.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.21)

---

## v1.8.20 — VOIDAI 1.8.20

Published: 2026-11-24

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.20 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

PHB smoke verification:

- Local PHB layers, `consciousness.cycle()`, `phb_mind`, and `godcode_vortex` all return state.
- Live Worker `/brain` returns six PHB layers, resonance, activation vector, topology, and a Vortex snapshot.
- Live Worker `/vortex` returns a deterministic portal, veil, and energy packet.
- `voidai brain` and `voidai vortex --seed smoke-phb` are now first-class CLI commands.
- `VoidAIClient.worker.brain()` and `.vortex()` expose the same PHB routes to Python.
- `VoidBot.ask()` was tested through the live Worker with the PHB system prompt and Alice continuity.
- CLI one-shot chat and SDK chat were tested against the live Worker; both returned content.
- All 11 modes were verified with `MODE_OK` in 1.8.19; the same fallback chain remains.

Release history:

- `CHANGELOG.md` now mirrors all GitHub releases, newest first.
- README, CLI, SDK, BOT, PQC, Quantum, and GrapheneOS docs reflect 1.8.20.
- Worker remains 3.8.14. No Supabase, Worker, or key configuration changed.

Tests: 240 passed, 1 skipped.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.20)

---

## v1.8.19 — VOIDAI 1.8.19

Published: 2026-12-05

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.19 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

All-mode reliability:

- Removed Groq models the current key cannot access: `llama-3.3-70b-versatile` and `qwen/qwen3-32b`.
- Added an OpenRouter fallback across fast, deep, research, companion, coder, github, predict, protein, and builder.
- Deep consensus now falls back to a single OpenRouter model instead of returning `empty_upstream`.
- Prediction mode has a deterministic baseline forecast if every provider fails.
- CLI and SDK were tested against the live Worker: `voidai --worker-url ... --gate-key ...` and `VoidAIClient(protocol="worker")` both return content.
- Verified all 11 modes return a response with `MODE_OK` through the live Worker.
- Self-model questions still answer from the engine’s own state.
- Grok-like voice, no canned refusals, one normal completion for long chats, false-413 fix, unresolved-question forgetting, voice, and Supabase sync remain.
- Worker 3.8.14.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.19)

---

## v1.8.17 — VOIDAI 1.8.17

Published: 2026-12-05

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.17 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

Self-model fix:

- Questions about PHB layers, continuity, coherence, persistence, energy, veil, voxels, and quantum states are now answered deterministically before any provider call.
- The answer includes the actual oscillator, resonance, coherence, stability, veil, and energy formulas, plus the live layer values for that turn.
- This fixes `empty_upstream` and the client “Failed to fetch” loop on self-referential questions.
- The answer is explicit: this is a functional symbolic state model, not consciousness, sentience, physical energy, a quantum brain, or a medical claim.
- `/vitruvian`, `/vortex`, `/godcode`, and `/codex` remain available as symbolic overlays.
- Grok-like voice, no canned refusals, one normal completion for long chats, false-413 fix, unresolved-question forgetting, voice, and Supabase sync remain.
- Worker 3.8.11.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.17)

---

## v1.8.16 — VOIDAI 1.8.16

Published: 2026-12-05

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.16 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

Vitruvian Codex overlay:

- The symbolic Vitruvian layer is now reachable as `/vitruvian`, alongside `/vortex`, `/godcode`, and `/codex`.
- The same alias works in VOIDAI and VOIDAI BOT.
- The packet reports coherence, stability, Vitruvian threshold, Codex sequence, portal tier, veil phase, and energy band.
- It remains symbolic geometry, not a physical, neurological, medical, or consciousness measurement.
- The 11 chat modes are unchanged. This is an overlay, not a twelfth mode.

Also retained:

- Grok-like voice: answer first, direct, lightly irreverent.
- No canned refusals for benign religious, metaphysical, folklore, or speculative questions.
- One normal GPT-style completion for ordinary long chats.
- False-413 fix, unresolved-question forgetting, voice auto-read, and Supabase sync.
- Worker 3.8.10.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.16)

---

## v1.8.15 — VOIDAI 1.8.15

Published: 2026-12-05

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.15 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

Extracted from the scanned repos and applied:

- Grok-like voice from the Void blueprint: answer first, direct, curious, lightly irreverent, no corporate preamble.
- `botSystem()` now gives every BOT OPS teammate the same Grok-style voice and forbids summary-of-the-request replies.
- Canned refusals are forbidden for benign questions, including religion, metaphysics, folklore, and speculation.
- Fact, belief, and metaphor must be labelled separately; VOIDAI will not claim to locate a person or measure a metaphysical quantity.
- No internal routing, token budgets, chunking, summaries, or part numbers in normal replies.
- Worker 3.8.9 carries the same rules server-side, so VOIDAI and VOIDAI BOT stay in sync.

Also retained:

- One normal GPT-style completion for ordinary long chats.
- False-413 fix.
- “Forget unresolved questions” fix.
- Voice auto-read and two-way voice.
- Supabase/Worker configuration and keys unchanged.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.15)

---

## v1.8.14 — VOIDAI 1.8.14

Published: 2026-12-05

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.14 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

Fixes:

- Benign questions about religion, Jesus, the afterlife, consciousness, sacred geography, and unverifiable claims are no longer met with a canned refusal.
- Answers must separate verifiable history, stated religious belief, and speculation.
- VOIDAI will not claim to locate a person, measure a soul, or verify a metaphysical quantity.
- A symbolic PHB/voxel reading is allowed only when clearly labeled as metaphor.
- Normal long chats still get one GPT-style reply; part headers and local summary dumps remain removed.
- “Forget unresolved questions”, the false `413` fix, and voice auto-read remain.
- Worker 3.8.8 keeps per-model TPM budgets, compaction, compact retry, and one synthesized answer.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.14)

---

## v1.8.13 — VOIDAI 1.8.13

Published: 2026-12-05

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.13 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

Fixes:

- Ordinary long chats no longer get split into summary parts. Chunking now starts at 50,000 characters instead of 14,000, so a normal conversation gets one GPT-style reply.
- The synthesis prompt now requires one natural answer and forbids part headers, conversation summaries, chunk notes, and extraction labels.
- Local chunk text no longer contains “Part X of Y” or “local extractive summary”.
- If the main synthesis call fails, VOIDAI retries with a smaller context before giving up.
- If every route fails, VOIDAI returns a clean error instead of dumping concatenated summaries into the chat.
- “Forget unresolved questions” behavior from 1.8.12 remains.
- The false `413` fix from 1.8.11 remains.
- Voice mode still reads each new reply aloud and resumes listening.
- Worker 3.8.7 keeps per-model TPM budgets, compaction, compact retry, and one synthesized answer.

Unlimited messaging remains:

- No client rejection at the old 60,000-character or 320,000-character limits.
- Threads keep growing; older turns are compacted while the newest messages stay intact.
- Every chunk is summarized; nothing is dropped when a provider fails.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot. Desktop builds keep separate VOIDAI and VOIDAI BOT executables.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.13)

---

## v1.8.12 — VOIDAI 1.8.12

Published: 2026-12-05

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.12 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

Fixes:

- When you say “forget unresolved questions”, “resolve all questions”, “stop asking questions”, or similar, VOIDAI now treats every earlier unresolved question as closed.
- Stale “Unresolved question” sections are stripped from compacted history, chunk summaries, local fallback summaries, state/memory text, and the research path.
- Every provider call, chunk summarizer, and final synthesis call receives an explicit instruction not to mention, repeat, or re-ask those questions.
- The instruction is remembered across later turns, not just the next reply.
- The false `413` fix from 1.8.11 remains: successful replies are never scanned for token-limit words.
- Voice mode still reads each new reply aloud and resumes listening.
- Worker 3.8.6 keeps per-model TPM budgets, compaction, compact retry, local chunk summaries, and one synthesized answer.

Unlimited messaging remains:

- No client rejection at the old 60,000-character or 320,000-character limits.
- Threads keep growing; older turns are compacted while the newest messages stay intact.
- Every chunk is summarized; nothing is dropped when a provider fails.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot. Desktop builds keep separate VOIDAI and VOIDAI BOT executables.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.12)

---

## v1.8.11 — VOIDAI 1.8.11

Published: 2026-12-05

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.11 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

Fixes:

- A successful long-context reply could be mistaken for a provider token-limit error when its own text mentioned “TPM”, “context length”, or “token limit”. That caused a false `413` after the reply had already been summarized. Successful replies are no longer scanned for error words.
- Only failed provider results can trigger the token-limit path, and a reply with usable content bypasses it.
- New assistant replies are read aloud while voice mode or live voice is active. Voice mode now gives two-way speech without needing AUTO-SPEAK separately.
- AUTO-SPEAK remains available for reading every new reply outside voice mode.
- Worker 3.8.5 keeps the per-model 8,000 TPM budgets, compaction, compact retry, local chunk summaries, and one synthesized answer from all chunks.

Unlimited messaging remains:

- No client rejection at the old 60,000-character or 320,000-character limits.
- Threads keep growing; older turns are compacted while the newest messages stay intact.
- Every chunk is summarized; nothing is dropped when a provider fails.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot. Desktop builds keep separate VOIDAI and VOIDAI BOT executables.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.11)

---

## v1.8.10 — VOIDAI 1.8.10

Published: 2026-12-05

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.10 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

Worker 3.8.4 makes long-context replies coherent and complete:

- Every context chunk gets a summary, even when its provider call fails.
- Failed provider chunks use a local extractive summary instead of being dropped.
- The summaries are merged with the final user question into one coherent answer.
- If the synthesis call also fails, the complete summary set is returned; nothing is discarded.
- The “context chunks could not be summarized” warning is removed.
- The Groq TPM fix remains: per-model 8,000 TPM budgets, automatic compaction, compact retry, and an actionable `413` instead of `502 empty_upstream`.
- Existing installed builds get these fixes immediately because the Worker is server-side.

Unlimited messaging remains:

- No client rejection at the old 60,000-character or 320,000-character limits.
- Threads keep growing; older turns are compacted into a summary while the newest messages stay intact.
- A single oversized paste is trimmed from the middle instead of rejected.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot. Desktop builds keep separate VOIDAI and VOIDAI BOT executables.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.10)

---

## v1.8.9 — VOIDAI 1.8.9

Published: 2026-12-05

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.9 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

Worker 3.8.3 fixes long-context summarization gaps:

- Every context chunk now receives a summary, even when its provider call fails.
- Failed provider chunks fall back to a local extractive summary that preserves names, facts, dates, decisions, and unresolved questions.
- The “context chunks could not be summarized” warning is removed.
- Provider-backed summaries are still preferred; `fallback_chunks` reports how many used the local path.
- The Groq TPM fix from 3.8.2 remains: per-model 8,000 TPM budgets, automatic context compaction, compact retry, and an actionable `413` instead of `502 empty_upstream`.
- Existing installed builds get these fixes immediately because the Worker is server-side.

Unlimited messaging remains:

- No client rejection at the old 60,000-character or 320,000-character limits.
- Threads keep growing; older turns are compacted into a summary while the newest messages stay intact.
- A single oversized paste is trimmed from the middle instead of rejected.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot. Desktop builds keep separate VOIDAI and VOIDAI BOT executables.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.9)

---

## v1.8.8 — VOIDAI 1.8.8

Published: 2026-12-05

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.8.8 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

Worker 3.8.2 fixes the Groq TPM / HTTP 502 loop:

- Per-model Groq TPM budgets, including the 8,000 TPM limit on `openai/gpt-oss-20b` and `openai/gpt-oss-120b`.
- Input plus output tokens are budgeted together, and older context is compacted automatically.
- Token-limit failures retry once with compact context before provider fallback.
- Fast and mini modes use smaller output caps; long-context chunks use 1,024-token summaries.
- Permanent overflow returns an actionable `413 request_too_large` instead of `502 empty_upstream`.
- Existing installed builds are fixed immediately because the Worker is server-side.

Unlimited messaging:

- The client no longer rejects messages at the old 60,000-character or 320,000-character request limits.
- Threads can keep growing; the Worker compacts older turns into a summary and preserves the newest messages.
- A single oversized paste is trimmed from the middle rather than rejected.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot. Desktop builds keep separate VOIDAI and VOIDAI BOT executables.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.8)

---

## v1.8.7 — VOIDAI 1.8.7

Published: 2026-12-05

VOIDAI 1.8.7 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

Worker 3.8.0 adds parallel search providers with a 5-minute result cache, overlaps search with Supabase memory reads, runs consensus models and long-context chunks concurrently, shares one provider deadline, and adds faster fast/mini timeouts. Request hardening, empty 204/205/200 handling, malformed provider responses, input validation, and credential redaction remain in place. Supabase and Cloudflare Worker URLs, keys, and bindings are unchanged.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot. Desktop builds keep separate VOIDAI and VOIDAI BOT executables.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.7)

---

## v1.8.6 — VOIDAI 1.8.6

Published: 2026-12-05

VOIDAI 1.8.6 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

This build hardens request budgets, empty 204/205/200 handling, malformed provider responses, input validation, and credential redaction. Supabase and Cloudflare Worker URLs, keys, and bindings are unchanged.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot. Desktop builds keep separate VOIDAI and VOIDAI BOT executables.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.6)

---

## v1.8.5 — VOIDAI 1.8.5

Published: 2026-12-05

VOIDAI 1.8.5 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

This build hardens request budgets, empty 204/205/200 handling, malformed provider responses, input validation, and credential redaction. Supabase and Cloudflare Worker URLs, keys, and bindings are unchanged.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot. Desktop builds keep separate VOIDAI and VOIDAI BOT executables.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.5)

---

## v1.8.4 — VOIDAI 1.8.4

Published: 2026-12-05

VOIDAI 1.8.4 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot. Desktop builds keep separate VOIDAI and VOIDAI BOT executables.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.4)

---

## v1.8.3 — VOIDAI 1.8.3

Published: 2026-12-05

VOIDAI 1.8.3 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot. Desktop builds keep separate VOIDAI and VOIDAI BOT executables.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.3)

---

## v1.8.2 — VOIDAI 1.8.2

Published: 2026-12-05

> **Android install fix:** Both APKs are signed with the project release certificate (SHA-256 `47eb9172b0b4338dbd86ecd3b925ff421fbf0cd991edfc2f61aaabf12e249784`). This is the same certificate used by v1.7.2 through v1.8.1, so v1.8.2 installs over earlier signed builds.

VOIDAI 1.8.2 release.

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot. Desktop builds keep separate VOIDAI and VOIDAI BOT executables.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.2)

---

## v1.8.1 — VOIDAI 1.8.1

Published: 2026-12-05

> **Android install fix:** The APK assets in this release were re-signed with the project release key. Re-download them if you got an earlier copy. Prefer v1.8.2 or later.

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

# VOIDAI 1.8.1

VOIDAI and VOIDAI BOT ship as separate installable packages on every platform. Supabase, the Cloudflare Worker, keys, the PHB persona, the 11 modes, and the existing UI are unchanged.

## What changed

- GPT-based and reasoning models use the correct completion-token field and normalized response parsing.
- Empty 204/205 Worker responses now raise a clear status error instead of a generic empty response.
- Message budgeting trims oversized prompts in the middle so long attachments and context survive.
- ChatGPT brain config parsing clamps bad numeric values instead of crashing.
- Added a bounded symbolic consciousness layer used by the PHB state model.
- The release job now verifies both VOIDAI and VOIDAI BOT APK/IPA/desktop packages before publishing, and attaches license files.

## Assets

Assets include the VOIDAI and standalone VOIDAI BOT Android APKs, unsigned iOS IPAs, Linux/Windows/macOS desktop archives, Python wheel/sdist, and source zip. Every asset has a SHA-256 sidecar. The ML-DSA-65 manifest is signed by the build job; the public key is published and the private key is discarded.

Android package IDs: com.voidai.app and com.voidai.bot. iOS bundle IDs: com.voidai.app and com.voidai.bot. Desktop builds keep separate VOIDAI and VOIDAI BOT executables.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.8.1)

---

## v1.7.20 — VOIDAI 1.7.20 — BOT OPS and Worker-call fixes

Published: 2026-12-03

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

# VOIDAI 1.7.20

VOIDAI and VOIDAI BOT ship as separate installable packages on every platform. They share the same feature surface and the same Worker/Supabase configuration, but they have distinct package identities and separate download files.

## What changed

- Fixed Protein Studio getting stuck on `DESIGNING…`. The Protein IIFE called `voidaiWorkerHeaders` outside its scope, so the request never started. The helper is now exposed as `window.voidaiWorkerHeaders` and Protein Studio has a 60-second timeout with a visible retry state.
- Fixed Builder AI BUILD failing for the same scope reason. Builder now uses the shared header bridge, a 60-second timeout, and restores the BUILD button on failure.
- Added BOT OPS to the shared mobile/iOS UI: up to 8 teammates, task queue, approval queue, scheduled routines, reusable skills, connector status, export/import, and an optional HTTPS runner.
- BOT OPS tasks use the existing Worker chat route. Routines tick every 30 seconds while the app is open. The optional runner receives `{kind, bot, task, messages}` and must return `{ok, output}`.
- BOT OPS does not claim a hosted cloud desktop, browser control, app sign-ins, or 24/7 execution without a runner. Connector credentials stay server-side.
- Added regression tests for the Worker header bridge, request timeouts, and BOT OPS markers.
- Supabase keys, Worker routes, provider credentials, and the existing Cloudflare/Supabase configuration are unchanged. No provider key is embedded in any package.

## Packages

| Package | Identity | File |
|---|---|---|
| VOIDAI Android | `com.voidai.app` | `VOID-AI-Odyssey-1.7.20-release.apk` |
| VOIDAI BOT Android | `com.voidai.bot` | `VOID-AI-BOT-1.7.20-release.apk` |
| VOIDAI iOS (unsigned) | `com.voidai.app` | `VOID-AI-Odyssey-1.7.20-unsigned.ipa` |
| VOIDAI BOT iOS (unsigned) | `com.voidai.bot` | `VOID-AI-BOT-1.7.20-unsigned.ipa` |
| VOIDAI Linux | `VOIDAI-Desktop` | `VOIDAI-Desktop-linux-x86_64.tar.gz` |
| VOIDAI BOT Linux | `VOIDAI-BOT-Desktop` | `VOIDAI-BOT-Desktop-linux-x86_64.tar.gz` |
| VOIDAI macOS Intel | `com.voidai.desktop` | `VOIDAI-Desktop-macos-x86_64.tar.gz` |
| VOIDAI BOT macOS Intel | `com.voidai.bot.desktop` | `VOIDAI-BOT-Desktop-macos-x86_64.tar.gz` |
| VOIDAI Windows | `VOIDAI-Desktop.exe` | `VOIDAI-Desktop-windows-x86_64.zip` |
| VOIDAI BOT Windows | `VOIDAI-BOT-Desktop.exe` | `VOIDAI-BOT-Desktop-windows-x86_64.zip` |
| Python SDK | `voidai` 0.6.4 | `voidai-0.6.4-py3-none-any.whl`, `voidai-0.6.4.tar.gz` |
| Source | tag `v1.7.20` | `VOID-AI-Odyssey-1.7.20-source.zip` |

The Android APKs are signed with the VOIDAI release key. The iOS IPAs are unsigned and need signing before installation. Desktop archives are unsigned; macOS may require the usual Gatekeeper override for an unsigned local build.

## Verification

- Full Python test suite: 150 tests passing.
- Protein Studio live smoke test: 3 model-proposed candidates, no stuck state.
- Builder AI smoke test: AI BUILD completes and renders the scene.
- BOT OPS smoke tests: task queue, approval queue, routines, and skills use the live Worker.
- Android release APKs: versionCode 27, versionName 1.7.20, signed and verified with `apksigner`.
- iOS IPAs: version 1.7.20, build 27, verified from `Info.plist`.
- Release asset verification: 118 checks across all 13 primary assets.
- All primary assets have a `.sha256` sidecar.

## Licensing

VOIDAI is distributed under GPLv2 with the VoidZero attribution retained. See `LICENSE`, `LICENSE-GPL-3.0.txt`, `LICENSING.md`, and `THIRD_PARTY_NOTICES.md`.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.20)

---

## v1.7.19 — VOIDAI 1.7.19 — separate VOIDAI and VOIDAI BOT packages

Published: 2026-12-03

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

# VOIDAI 1.7.19

VOIDAI and VOIDAI BOT ship as separate installable packages on every platform. They share the same feature surface and the same Worker/Supabase configuration, but they have distinct package identities and separate download files.

## What changed

- Added a shared feature manifest and `/features` in the mobile app, desktop app, and BOT CLI.
- Added conversation search, Markdown export, and retry across the clients.
- Empty 204/205 responses now retry once with a clear error instead of failing silently.
- Long-message and context-length errors now compact the conversation before the final retry.
- Added `scripts/verify_release_packages.py` to verify APK/IPA identities, shared UI markers, desktop bundle IDs, SDK metadata, and every SHA-256 sidecar.
- Supabase keys, Worker routes, and provider credentials are unchanged. No provider key is embedded in any package.

## Packages

| Package | Identity | File |
|---|---|---|
| VOIDAI Android | `com.voidai.app` | `VOID-AI-Odyssey-1.7.19-release.apk` |
| VOIDAI BOT Android | `com.voidai.bot` | `VOID-AI-BOT-1.7.19-release.apk` |
| VOIDAI iOS (unsigned) | `com.voidai.app` | `VOID-AI-Odyssey-1.7.19-unsigned.ipa` |
| VOIDAI BOT iOS (unsigned) | `com.voidai.bot` | `VOID-AI-BOT-1.7.19-unsigned.ipa` |
| VOIDAI Linux | `VOIDAI-Desktop` | `VOIDAI-Desktop-linux-x86_64.tar.gz` |
| VOIDAI BOT Linux | `VOIDAI-BOT-Desktop` | `VOIDAI-BOT-Desktop-linux-x86_64.tar.gz` |
| VOIDAI macOS Intel | `com.voidai.desktop` | `VOIDAI-Desktop-macos-x86_64.tar.gz` |
| VOIDAI BOT macOS Intel | `com.voidai.bot.desktop` | `VOIDAI-BOT-Desktop-macos-x86_64.tar.gz` |
| VOIDAI Windows | `VOIDAI-Desktop.exe` | `VOIDAI-Desktop-windows-x86_64.zip` |
| VOIDAI BOT Windows | `VOIDAI-BOT-Desktop.exe` | `VOIDAI-BOT-Desktop-windows-x86_64.zip` |
| Python SDK | `voidai` 0.6.4 | `voidai-0.6.4-py3-none-any.whl`, `voidai-0.6.4.tar.gz` |
| Source | tag `v1.7.19` | `VOID-AI-Odyssey-1.7.19-source.zip` |

The Android APKs are signed with the VOIDAI release key. The iOS IPAs are unsigned and need signing before installation. Desktop archives are unsigned; macOS may require the usual Gatekeeper override for an unsigned local build.

## Verification

- Full Python test suite: 148 tests passing.
- Android release APKs: versionCode 27, versionName 1.7.19, verified with `aapt`.
- iOS IPAs: version 1.7.19, build 26, verified from `Info.plist`.
- Release asset verification: 118 checks across all 13 primary assets.
- All primary assets have a `.sha256` sidecar.

## Licensing

VOIDAI is distributed under GPLv2 with the VoidZero attribution retained. See `LICENSE`, `LICENSE-GPL-3.0.txt`, `LICENSING.md`, and `THIRD_PARTY_NOTICES.md`.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.19)

---

## v1.7.18 — VOIDAI BOT 1.7.18 — separate APK, IPA, desktop

Published: 2026-12-03

_This release was prepared by an AI agent (OpenHands) on behalf of the repository owner._

# VOIDAI BOT 1.7.18 — separate APK, IPA, and desktop packages

VOIDAI BOT now ships as its own install on every platform, alongside the original VOIDAI app. Both packages use the same Worker, Supabase anon key, PHB persona, 11 modes, and provider routing. No provider key, gate key, Supabase token, keystore, or password file is attached.

## Separate packages

| Platform | VOIDAI | VOIDAI BOT |
|---|---|---|
| Android | `com.voidai.app` — `VOID-AI-Odyssey-1.7.18-release.apk` | `com.voidai.bot` — `VOID-AI-BOT-1.7.18-release.apk` |
| iOS | `com.voidai.app` — `VOID-AI-Odyssey-1.7.18-unsigned.ipa` | `com.voidai.bot` — `VOID-AI-BOT-1.7.18-unsigned.ipa` |
| Windows/Linux/macOS | `VOIDAI-Desktop-*` | `VOIDAI-BOT-Desktop-*` |

The BOT packages are standalone installs. They can be installed next to the original VOIDAI app and start with BOT mode already enabled. The original app keeps its normal start screen and its existing BOT toggle.

## What is new

### Standalone Android BOT app

- New application module with application ID `com.voidai.bot` and launcher label `VOIDAI BOT`.
- Reuses the production chat UI, native bridges, Supabase auth, and Worker configuration.
- Starts at `index.html?bot=1`, so the BOT surface is active on first launch.
- Same 11 modes, live research, Image Maker, gallery photo vision, voice, Builder/Sim, and Protein Studio.
- `/research TOPIC` runs a research-mode turn with sources.

### Standalone iOS BOT app

- New Xcode target with bundle ID `com.voidai.bot` and display name `VOIDAI BOT`.
- Builds a separate unsigned IPA with build number 24.
- Injects BOT mode at document start, so the standalone app opens in BOT mode.
- Same gallery-only photo behavior, voice, Supabase auth, and 11 modes.

### Standalone desktop BOT apps

- New `VOIDAI-BOT-Desktop` target for Windows, Linux, and macOS.
- Starts visible in BOT mode with the BOT session enabled.
- Keeps the desktop BOT commands: `/image`, `/vision`, `/attach`, `/research`, `/speak`, `/copy`, `/mode`, and `/new`.
- Uses the same `~/.config/voidai/config.json`; credentials stay in the existing `0600` config.

### Shared fixes

- Mobile BOT mode can be selected by the `?bot=1` query parameter used by the standalone Android app.
- `/research TOPIC` is now a working mobile shortcut.
- Desktop is 0.1.6 with SDK 0.6.3.
- Linux desktop packages are built on Ubuntu 22.04, so they run on glibc 2.35 and newer instead of requiring the newest runner glibc.

## Downloads

- **VOIDAI Android** — `VOID-AI-Odyssey-1.7.18-release.apk`, versionCode 26, signed with the existing release key
- **VOIDAI BOT Android** — `VOID-AI-BOT-1.7.18-release.apk`, package `com.voidai.bot`, versionCode 26, signed with the same key
- **VOIDAI iOS** — `VOID-AI-Odyssey-1.7.18-unsigned.ipa`, version 1.7.18, build 25, unsigned
- **VOIDAI BOT iOS** — `VOID-AI-BOT-1.7.18-unsigned.ipa`, bundle `com.voidai.bot`, version 1.7.18, build 25, unsigned
- **VOIDAI Desktop** — `VOIDAI-Desktop-windows-x86_64.zip`, `VOIDAI-Desktop-linux-x86_64.tar.gz`, `VOIDAI-Desktop-macos-x86_64.tar.gz`
- **VOIDAI BOT Desktop** — `VOIDAI-BOT-Desktop-windows-x86_64.zip`, `VOIDAI-BOT-Desktop-linux-x86_64.tar.gz`, `VOIDAI-BOT-Desktop-macos-x86_64.tar.gz`
- **Python** — `voidai-0.6.3-py3-none-any.whl`, `voidai-0.6.3.tar.gz`
- **Source** — `VOID-AI-Odyssey-1.7.18-source.zip`

macOS builds are Intel x86_64, ad-hoc signed, and not notarized.

## Unchanged

- Supabase URL, anon key, and memory flow.
- Cloudflare Worker URL, bindings, gate header, and provider routing.
- PHB persona and all 11 modes.
- Gallery-only photo behavior; no live camera.
- Existing keys, keystore, and passwords remain outside the repository and release assets.

## Verification

- 142 Python tests pass.
- Both APKs build and sign; package IDs, labels, versions, and BOT start wiring verified.
- Both IPAs build; bundle IDs, display names, versions, and BOT injection verified.
- Both desktop apps build for Windows, Linux, and macOS; diagnostics report 0.1.6 / SDK 0.6.3 and 11 BOT modes.
- Release asset scan is clean.
- SHA-256 sidecars are attached for every binary and archive.

Built from commit `e1b6460`.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.18)

---

## v1.7.17 — VOIDAI BOT 1.7.17 — separate APK, IPA, desktop

Published: 2026-12-03

_This release was prepared by an AI agent (OpenHands) on behalf of the repository owner._

# VOIDAI BOT 1.7.17 — separate APK, IPA, and desktop packages

VOIDAI BOT now ships as its own install on every platform, alongside the original VOIDAI app. Both packages use the same Worker, Supabase anon key, PHB persona, 11 modes, and provider routing. No provider key, gate key, Supabase token, keystore, or password file is attached.

## Separate packages

| Platform | VOIDAI | VOIDAI BOT |
|---|---|---|
| Android | `com.voidai.app` — `VOID-AI-Odyssey-1.7.17-release.apk` | `com.voidai.bot` — `VOID-AI-BOT-1.7.17-release.apk` |
| iOS | `com.voidai.app` — `VOID-AI-Odyssey-1.7.17-unsigned.ipa` | `com.voidai.bot` — `VOID-AI-BOT-1.7.17-unsigned.ipa` |
| Windows/Linux/macOS | `VOIDAI-Desktop-*` | `VOIDAI-BOT-Desktop-*` |

The BOT packages are standalone installs. They can be installed next to the original VOIDAI app and start with BOT mode already enabled. The original app keeps its normal start screen and its existing BOT toggle.

## What is new

### Standalone Android BOT app

- New application module with application ID `com.voidai.bot` and launcher label `VOIDAI BOT`.
- Reuses the production chat UI, native bridges, Supabase auth, and Worker configuration.
- Starts at `index.html?bot=1`, so the BOT surface is active on first launch.
- Same 11 modes, live research, Image Maker, gallery photo vision, voice, Builder/Sim, and Protein Studio.
- `/research TOPIC` runs a research-mode turn with sources.

### Standalone iOS BOT app

- New Xcode target with bundle ID `com.voidai.bot` and display name `VOIDAI BOT`.
- Builds a separate unsigned IPA with build number 24.
- Injects BOT mode at document start, so the standalone app opens in BOT mode.
- Same gallery-only photo behavior, voice, Supabase auth, and 11 modes.

### Standalone desktop BOT apps

- New `VOIDAI-BOT-Desktop` target for Windows, Linux, and macOS.
- Starts visible in BOT mode with the BOT session enabled.
- Keeps the desktop BOT commands: `/image`, `/vision`, `/attach`, `/research`, `/speak`, `/copy`, `/mode`, and `/new`.
- Uses the same `~/.config/voidai/config.json`; credentials stay in the existing `0600` config.

### Shared fixes

- Mobile BOT mode can be selected by the `?bot=1` query parameter used by the standalone Android app.
- `/research TOPIC` is now a working mobile shortcut.
- Desktop is 0.1.5 with SDK 0.6.2.

## Downloads

- **VOIDAI Android** — `VOID-AI-Odyssey-1.7.17-release.apk`, versionCode 25, signed with the existing release key
- **VOIDAI BOT Android** — `VOID-AI-BOT-1.7.17-release.apk`, package `com.voidai.bot`, versionCode 25, signed with the same key
- **VOIDAI iOS** — `VOID-AI-Odyssey-1.7.17-unsigned.ipa`, version 1.7.17, build 24, unsigned
- **VOIDAI BOT iOS** — `VOID-AI-BOT-1.7.17-unsigned.ipa`, bundle `com.voidai.bot`, version 1.7.17, build 24, unsigned
- **VOIDAI Desktop** — `VOIDAI-Desktop-windows-x86_64.zip`, `VOIDAI-Desktop-linux-x86_64.tar.gz`, `VOIDAI-Desktop-macos-x86_64.tar.gz`
- **VOIDAI BOT Desktop** — `VOIDAI-BOT-Desktop-windows-x86_64.zip`, `VOIDAI-BOT-Desktop-linux-x86_64.tar.gz`, `VOIDAI-BOT-Desktop-macos-x86_64.tar.gz`
- **Python** — `voidai-0.6.2-py3-none-any.whl`, `voidai-0.6.2.tar.gz`
- **Source** — `VOID-AI-Odyssey-1.7.17-source.zip`

macOS builds are Intel x86_64, ad-hoc signed, and not notarized.

## Unchanged

- Supabase URL, anon key, and memory flow.
- Cloudflare Worker URL, bindings, gate header, and provider routing.
- PHB persona and all 11 modes.
- Gallery-only photo behavior; no live camera.
- Existing keys, keystore, and passwords remain outside the repository and release assets.

## Verification

- 142 Python tests pass.
- Both APKs build and sign; package IDs, labels, versions, and BOT start wiring verified.
- Both IPAs build; bundle IDs, display names, versions, and BOT injection verified.
- Both desktop apps build for Windows, Linux, and macOS; diagnostics report 0.1.5 / SDK 0.6.2 and 11 BOT modes.
- Release asset scan is clean.
- SHA-256 sidecars are attached for every binary and archive.

Built from commit `2f34ccc`.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.17)

---

## v1.7.16 — VOIDAI 1.7.16 — BOT toggle, APK, IPA, desktop

Published: 2026-12-03

_This release was prepared by an AI agent (OpenHands) on behalf of the repository owner._

# VOIDAI 1.7.16

VOIDAI BOT is available as a toggle inside the shared Android APK, unsigned iOS IPA, and Windows/Linux/macOS desktop build. This release predates the separate `com.voidai.bot` package; use v1.7.18 or newer for standalone BOT installs. Supabase, the Cloudflare Worker, keys, the PHB persona, and the 11 modes are unchanged.

## What is new

### Android and iOS

- The shared web UI has a persisted **VOIDAI BOT** toggle in the Astra toolbar.
- BOT mode exposes the existing 11 modes, live research, Image Maker, gallery photo vision, two-way voice, Builder/Sim, and Protein Studio.
- `/research TOPIC` is now a mobile shortcut for a research-mode turn with sources. The BOT activation message lists commands that work on mobile.
- BOT activation adds a short capability message only. It does not replace the Worker system prompt or add a new PHB mode.

### Desktop

Desktop 0.1.4 keeps the `VOIDAI BOT` button and BOT commands:

| Command | What it does |
|---|---|
| `/help` | Show desktop BOT commands |
| `/research TEXT` | Research-mode turn with live sources |
| `/image PROMPT` | Generate an image and save it under the VOIDAI data directory |
| `/vision PATH [\| PROMPT]` | Analyze a local image |
| `/attach PATH` | Stage a text or image attachment |
| `/attachments` / `/detach` | Inspect or clear staged attachments |
| `/speak [TEXT]` | Speak the text or last reply with local TTS |
| `/copy [TEXT]` | Copy the text or last reply |
| `/mode MODE` | Set the BOT mode |
| `/new` | Start a fresh BOT session |

## Downloads

- **Android** — `VOID-AI-Odyssey-1.7.16-release.apk`, versionCode 24, versionName 1.7.16, signed with the existing release key
- **iOS** — `VOID-AI-Odyssey-1.7.16-unsigned.ipa`, version 1.7.16, build 23, unsigned
- **Windows** — `VOIDAI-Desktop-windows-x86_64.zip`
- **Linux** — `VOIDAI-Desktop-linux-x86_64.tar.gz`
- **macOS Intel** — `VOIDAI-Desktop-macos-x86_64.tar.gz`, ad-hoc signed and not notarized
- **Python** — `voidai-0.6.1-py3-none-any.whl`, `voidai-0.6.1.tar.gz`
- **Source** — `VOID-AI-Odyssey-1.7.16-source.zip`

Desktop reports version 0.1.4 with SDK 0.6.1.

## Unchanged

- Supabase URL, anon key, and memory flow.
- Cloudflare Worker URL, bindings, gate header, and provider routing.
- All 11 PHB modes and the PHB persona.
- Gallery-only photo behavior; no live camera.
- No provider key, gate key, Supabase token, keystore, or password file is attached.

## Verification

- 141 Python tests pass.
- Android release APK builds, signs, and reports version 1.7.16 / 24.
- Android and iOS assets contain the BOT toggle and `/research` shortcut.
- IPA reports version 1.7.16 / build 23.
- Desktop Linux diagnostics report 0.1.4 / SDK 0.6.1 and 11 BOT modes.
- Release asset scan is clean.
- SHA-256 sidecars are attached for every binary and archive.

Built from commit `91f5ce1`.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.16)

---

## v1.7.15 — VOIDAI 1.7.15 — BOT toggle, APK, IPA, desktop

Published: 2026-12-03

_This release was prepared by an AI agent (OpenHands) on behalf of the repository owner._

# VOIDAI 1.7.15

VOIDAI BOT is available as a toggle inside the shared Android APK, unsigned iOS IPA, and Windows/Linux/macOS desktop build. This release predates the separate `com.voidai.bot` package; use v1.7.18 or newer for standalone BOT installs. The existing chat, Worker, Supabase, and key configuration is unchanged.

## What is new

### Android and iOS

- The shared web UI now has a **VOIDAI BOT** toggle in the Astra toolbar.
- The toggle persists across launches, switches the hero/status to BOT, and exposes the existing 11 modes, live research, Image Maker, gallery photo vision, two-way voice, Builder/Sim, and Protein Studio.
- BOT activation adds a short capability message only. It does not replace the Worker system prompt or add a new PHB mode.

### Desktop

Desktop 0.1.4 keeps the `VOIDAI BOT` button and adds BOT commands:

| Command | What it does |
|---|---|
| `/help` | Show desktop BOT commands |
| `/research TEXT` | Research-mode turn with live sources |
| `/image PROMPT` | Generate an image and save it under the VOIDAI data directory |
| `/vision PATH [\| PROMPT]` | Analyze a local image |
| `/attach PATH` | Stage a text or image attachment |
| `/attachments` / `/detach` | Inspect or clear staged attachments |
| `/speak [TEXT]` | Speak the text or last reply with local TTS |
| `/copy [TEXT]` | Copy the text or last reply |
| `/mode MODE` | Set the BOT mode |
| `/new` | Start a fresh BOT session |

## Downloads

- **Android** — `VOID-AI-Odyssey-1.7.15-release.apk`, versionCode 23, versionName 1.7.15, signed with the existing release key
- **iOS** — `VOID-AI-Odyssey-1.7.15-unsigned.ipa`, version 1.7.15, build 22, unsigned
- **Windows** — `VOIDAI-Desktop-windows-x86_64.zip`
- **Linux** — `VOIDAI-Desktop-linux-x86_64.tar.gz`
- **macOS Intel** — `VOIDAI-Desktop-macos-x86_64.tar.gz`, ad-hoc signed and not notarized
- **Python** — `voidai-0.6.1-py3-none-any.whl`, `voidai-0.6.1.tar.gz`
- **Source** — `VOID-AI-Odyssey-1.7.15-source.zip`

Desktop reports version 0.1.4 with SDK 0.6.1.

## Unchanged

- Supabase URL, anon key, and memory flow.
- Cloudflare Worker URL, bindings, gate header, and provider routing.
- All 11 PHB modes and the PHB persona.
- Existing camera/gallery behavior: gallery photo only, no live camera.
- No provider key, gate key, Supabase token, keystore, or password file is attached.

## Verification

- 141 Python tests pass.
- Android release APK builds, signs, and reports version 1.7.15 / 23.
- Android and iOS assets contain the BOT toggle.
- IPA reports version 1.7.15 / build 22.
- Desktop Linux diagnostics report 0.1.4 / SDK 0.6.1 and 11 BOT modes.
- Release asset scan is clean.
- SHA-256 sidecars are attached for every binary and archive.

Built from commit `3ddaf77`.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.15)

---

## v1.7.14 — VOIDAI 1.7.14 — VOIDAI BOT CLI + APK, IPA, desktop

Published: 2026-12-03

_This release was prepared by an AI agent (OpenHands) on behalf of the repository owner._

# VOIDAI 1.7.14

This release ships the Android APK, unsigned iOS IPA, all three desktop builds, the VOIDAI BOT CLI, and the Python package in one place.

## VOIDAI BOT CLI

`voidai-bot` is now a first-class terminal client, with `voidai bot` kept as an alias.

- All 11 PHB modes: `fast`, `deep`, `research`, `companion`, `coder`, `ultra`, `mini`, `github`, `predict`, `protein`, `builder`
- Live research with source output
- Image generation: `flux`, `turbo`, `kontext`
- Image vision
- Text and image attachments, including `@path`
- Persistent sessions, Markdown export/share, clipboard copy
- `/retry`, `/undo`, `/history`, `/sources`, `/stats`
- Custom instructions, model switching, and mode switching
- Local TTS and local Whisper dictation through `local-media/stt_server.py`
- Safe attachment rules: credential files are refused, known secrets are redacted, sessions and exports are written with mode 0600

```sh
python3 -m pip install -e .
voidai auth login --worker-url https://void-ai-proxy.jacoboliverrevellangel.workers.dev --gate-key "$VOIDAI_WORKER_KEY"
voidai-bot
```

See [docs/BOT.md](https://github.com/jvoidial/void-ai-apk/blob/main/docs/BOT.md).

## Mobile and desktop

- **Android** — `VOID-AI-Odyssey-1.7.14-release.apk`, versionCode 22, versionName 1.7.14, signed with the release key
- **iOS** — `VOID-AI-Odyssey-1.7.14-unsigned.ipa`, version 1.7.14, unsigned for self-signing
- **Windows** — `VOIDAI-Desktop-windows-x86_64.zip`
- **Linux** — `VOIDAI-Desktop-linux-x86_64.tar.gz`
- **macOS Intel** — `VOIDAI-Desktop-macos-x86_64.tar.gz`, ad-hoc signed and not notarized

Desktop builds report desktop version 0.1.3 and SDK version 0.6.0.

## Python package

- `voidai-0.6.0-py3-none-any.whl`
- `voidai-0.6.0.tar.gz`

## Integrity and security

- Every binary and archive has a `.sha256` sidecar.
- APK and IPA asset scanning found no provider credential patterns.
- The Worker `X-VOID-KEY`, Supabase URL/token flow, and Cloudflare bindings are unchanged.
- No gate key, Supabase token, provider key, keystore, or password file is attached.

## Verification

- 139 Python tests pass.
- Android release build and release-key signing verified.
- IPA version metadata verified as 1.7.14.
- Desktop Linux binary diagnostics verified as desktop 0.1.3 / SDK 0.6.0.
- Release asset scan: clean.

Built from commit `1c8ae44`.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.14)

---

## desktop-v0.1.2 — VOIDAI Desktop 0.1.2 — transport hardening + all 11 modes

Published: 2026-12-03

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

> **Superseded:** desktop 0.1.3 is included in [VOIDAI 1.7.14](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.14) with the current Linux, Windows, and macOS builds.

This release was prepared by an AI agent (OpenHands) on behalf of the repository owner.

VOIDAI Desktop 0.1.2 is the security-hardened build of the Windows/Linux/macOS tray client and VOIDAI BOT.

## Security hardening

- Remote SDK and model URLs now require HTTPS. Plain HTTP is accepted only for loopback hosts such as `localhost` and `127.0.0.1`.
- Absolute request URLs must match the configured origin. This prevents the Worker gate key or Supabase token from being sent to an arbitrary host.
- HTTP redirects are refused so `X-VOID-KEY` and `Authorization` cannot be forwarded to a new origin.
- `VoidBot` sanitizes `user_id` before it reaches the Worker and enforces input, turn, and history-size caps.
- `voidai image --image-model` is restricted to the mobile image model set.
- No Supabase URL, Worker URL, gate key, Supabase token, or provider key was changed, copied, or bundled. Keys remain in the existing user config or environment.

## Model parity with the APK and IPA

- `VOIDAI BOT` now exposes all 11 PHB modes: `fast`, `deep`, `research`, `companion`, `coder`, `ultra`, `mini`, `github`, `predict`, `protein`, and `builder`.
- Added a shared model catalog covering the 11 modes, the `flux`, `turbo`, and `kontext` image models, and the Worker routing, fallback, consensus, and vision model names.
- `voidai models [--json]` prints the catalog.
- Desktop diagnostics include the same catalog.

## Transport verification

Hybrid post-quantum TLS remains verified on the Worker and Supabase:

```text
TLS 1.3, certificate verified, X25519MLKEM768 negotiated
```

This is transport confidentiality. It is not application-level PQ encryption and not Dilithium/ML-DSA TLS authentication.

## Assets

The desktop workflow attaches Windows x86_64, Linux x86_64, and macOS Intel archives with SHA-256 sidecars. The source workflow attaches the source ZIP.

macOS is unsigned and ad-hoc signed. Windows is unsigned and may show SmartScreen on first launch. For macOS, right-click the app and choose Open, or run `xattr -dr com.apple.quarantine VOIDAI-Desktop.app`.

Full desktop and bot release gates are documented in `docs/DESKTOP_BOT_RELEASE.md`. The Tauri shell, plugin sandbox, voice pipeline, signed updater, and encrypted sync are future work, not part of this build.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/desktop-v0.1.2)

---

## desktop-v0.1.1 — VOIDAI Desktop 0.1.1

Published: 2026-12-03

This release was prepared by an AI agent (OpenHands) on behalf of the repository owner.

VOIDAI Desktop 0.1.1 adds an Intel macOS build and the Grok-like VOIDAI BOT.

> **Superseded by [VOIDAI Desktop 0.1.2](https://github.com/jvoidial/void-ai-apk/releases/tag/desktop-v0.1.2).** These 0.1.1 archives predate the transport-hardening and 11-mode model-parity changes.

- VOIDAI BOT starts in fast conversational chat. Choose research in Settings for live research with sources.
- The mode selector stays in sync with the bot toggle.
- Defaults to the same Worker endpoint as the mobile APK and IPA. Add the gate key in Settings or with `voidai auth login`.
- macOS Intel .app, Windows x86_64, and Linux x86_64 archives.
- Cursor and multi-monitor window placement fixes.
- Bundled GPL-2.0-or-later licensing and third-party notices.
- Source ZIP: `VOIDAI-Desktop-0.1.1-source.zip`.

macOS is unsigned and ad-hoc signed. Windows is unsigned and may show SmartScreen on first launch. For macOS, right-click the app and choose Open, or run: `xattr -dr com.apple.quarantine VOIDAI-Desktop.app`

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/desktop-v0.1.1)

---

## desktop-v0.1.0 — VOIDAI Desktop 0.1.0

Published: 2026-12-03

This release was prepared by an AI agent (OpenHands) on behalf of the VOIDAI maintainer.

VOIDAI Desktop 0.1.0 is the first Windows/Linux tray client for the existing VOIDAI Worker and PHB modes.

- Windows and Linux standalone executables
- Tray icon with summon/new chat/settings/quit
- Global hotkey, default Ctrl+Shift+Space
- All 11 PHB modes
- BOT toggle for live research with sources
- Uses the existing 0600 config; no provider keys are bundled
- SHA-256 sidecars for both archives

This is a pre-release and does not replace the Android APK or iOS IPA. The desktop app does not implement post-quantum cryptography; see docs/PQC.md for the vetted-library plan.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/desktop-v0.1.0)

---

## v1.7.13 — VOIDAI 1.7.13

Published: 2026-12-03

> **Superseded:** download [VOIDAI 1.7.14](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.14) for the VOIDAI BOT CLI and current APK, IPA, desktop, and Python assets.

This release was prepared by an AI agent (OpenHands) on behalf of jvoidial.

VOIDAI 1.7.13 is the synchronized mobile, desktop, and source release.

> **Desktop update (2026-11-24):** The desktop 0.1.1 archives in this release predate the transport-hardening and 11-mode model-parity work. Use [VOIDAI Desktop 0.1.2](https://github.com/jvoidial/void-ai-apk/releases/tag/desktop-v0.1.2) for the current build. No Worker, Supabase, gate-key, or provider-key configuration changed.

## Mobile

- **APK:** `VOID-AI-Odyssey-1.7.13-release.apk`, versionCode 21, versionName 1.7.13, signed with the same certificate as 1.7.12.
- **iOS IPA:** `VOID-AI-Odyssey-1.7.13-unsigned.ipa`, version 1.7.13 (21), bundle `com.voidai.app`. It remains unsigned and must be signed before installing on a stock device.
- Both bundles embed the same mobile server configuration used by the 1.7.13 source:
  - Worker: `https://void-ai-proxy.jacoboliverrevellangel.workers.dev`
  - Supabase: `https://wtyksmoqeehmbcqwedkc.supabase.co`
- GrapheneOS/de-Googled Android: no Google Play Services, Firebase, SafetyNet, or Play Integrity. Permissions are INTERNET, ACCESS_NETWORK_STATE, and RECORD_AUDIO. Camera is not requested; photo input is gallery-only.

## Desktop

- **VOIDAI Desktop 0.1.1:** [desktop release](https://github.com/jvoidial/void-ai-apk/releases/tag/desktop-v0.1.1)
- Windows, Linux, and macOS archives are attached to this release and to the dedicated desktop release, each with a SHA-256 sidecar.
- `VOIDAI BOT` is a Grok-like conversational session with persistent history and a `fast` default. Set the bot mode to `research` for live research with sources.
- The desktop client defaults to the same Worker as the mobile apps. Add the gate key in Settings, or run `voidai auth login`.

## Source and SDK

- **Source ZIP:** `VOID-AI-Odyssey-1.7.13-source.zip` includes the mobile apps, desktop client, Worker, backend, tests, and licensing notices.
- **Python SDK 0.5.1:** `voidai-0.5.1-py3-none-any.whl` and `voidai-0.5.1.tar.gz`. Install with `pip install voidai-0.5.1-py3-none-any.whl`.
- CLI: `voidai --worker-url ... --gate-key ...` and `voidai --health`.

## Licensing

- Source is GPL-2.0-or-later. The combined Android binary is GPL-3.0-or-later because it links Apache-2.0 libraries.
- License and third-party notices are bundled in the APK and IPA assets and included in the source ZIP.

Verify checksums before installing.

## Build artifacts

- [Build APK workflow](https://github.com/jvoidial/void-ai-apk/actions/workflows/build.yml)
- [Build unsigned iOS IPA workflow](https://github.com/jvoidial/void-ai-apk/actions/workflows/ios-unsigned.yml)
- [Build desktop workflow](https://github.com/jvoidial/void-ai-apk/actions/workflows/desktop.yml)

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.13)

---

## v1.7.12 — VOIDAI 1.7.12 - memory sync authentication fix

Published: 2026-11-28

This release was created by an AI agent (OpenHands) on behalf of jvoidial.

## VOIDAI 1.7.12 — memory sync authentication fix

### Root cause

The Worker sent the Supabase anon key on memory and conversation-archive requests. The current Row Level Security policies require an authenticated user, so those requests were rejected.

### Fix

- The Worker now validates `Authorization: Bearer <supabase access token>` with Supabase `/auth/v1/user`.
- Validated requests use the signed-in user's token for PostgREST, so the existing RLS policies work without changes.
- Conversation archives are stored under the user's own `user_id` with a reserved `conversation:` kind prefix.
- Signed-out chat still works. Memory and cross-device archives stay off for guests.
- Android exposes the session token to the WebView. iOS injects the token and refreshes it before expiry.
- All app-to-Worker calls send the token. The existing `X-VOID-KEY`, Supabase keys, and Cloudflare configuration are unchanged.
- Existing long-context limits and defensive 204/empty-body handling are preserved.

### Supabase

No SQL, policy migration, or rollback is required. Apply nothing from the earlier archive-exception draft. The current RLS policy is correct for this build.

### Worker

- Cloudflare Worker `void-ai-proxy` is live on 3.6.3.
- `/health` returns HTTP 200 with status `ok`.
- Signed-out save returns 401. Signed-out conversation list returns an empty guest list.
- Chat returns 200. CORS allows `Authorization`.
- Existing Worker secrets and the AI binding were preserved.

### Verification

- 72 Python tests pass.
- Worker and inline JavaScript pass `node --check`.
- Build APK, unsigned iOS IPA, and Security scan are green on commit `199f531`.
- Android APK: versionCode 20 / versionName 1.7.12.
- iOS IPA: build 20 / version 1.7.12.
- Signed APK certificate SHA-256 matches the 1.7.11 release certificate, so it updates in place: `47eb9172b0b4338dbd86ecd3b925ff421fbf0cd991edfc2f61aaabf12e249784`.
- The bundled `index.html` in both artifacts contains the token-header and native-token bridge paths.

### Artifacts

- `VOID-AI-Odyssey-1.7.12-release.apk` — signed release APK
- `VOID-AI-Odyssey-1.7.12-unsigned.ipa` — unsigned iOS IPA
- SHA-256 sidecars for both

### Upgrade note

Install the 1.7.12 APK over 1.7.11. Sign in again if the app asks. One archive row written under the old `:conversation_archive` namespace is not shown; all other existing user rows remain readable.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.12)

---

## v1.7.11 — VOIDAI 1.7.11 - 502 and sign-in fixes

Published: 2026-11-28

This release was created by an AI agent (OpenHands) on behalf of jvoidial.

## VOIDAI 1.7.11 — 502 and sign-in fixes

### HTTP 502 / empty replies

- The Worker retries an empty or 502 provider result through the full fallback chain: Groq, OpenRouter, Gemini, then Workers AI.
- Research mode keeps its searched sources when it falls back to another provider.
- The app retries the selected mode, then the stable fast route, then a compact 12-turn / 4096-token request.
- The final error message now says what was tried and asks for a retry or a shorter message.

### Sign-in

- Android waits up to 1.8 seconds after the PKCE callback for the Supabase session, with a 15-second deeplink timeout.
- iOS surfaces the provider's real error text, retries transient token-exchange failures once, and uses a 30-second timeout.
- iOS can sign in with a stable user id when GitHub hides the email address.
- Sign-in errors include actionable guidance for Supabase GitHub provider and redirect URL configuration.

### Research mode

- Research sources returned by the Worker are rendered under the answer as a Sources list.
- Source links are restricted to http/https and deduplicated.

### Vortex

- `/vortex`, `/godcode`, and `/codex` are aliases for the same deterministic packet, with no timestamp or version field.
- Synthetic nearest scores are reported accurately.

## Worker 3.6.3

- Cloudflare Worker `void-ai-proxy` is live on 3.6.3.
- `/health` returns HTTP 200 with status `ok`.
- Chat still works for signed-out users.
- Authenticated Supabase requests now use the signed-in user's JWT instead of the anon key, so the current RLS policies work for memory and conversation archives.
- No Supabase policy or key changes are needed.

## Note on memory sync

The 1.7.11 APK and IPA assets in this release were built before the Supabase JWT memory-auth change. Chat works normally. Cross-device memory stays off for this build. A 1.7.12 build is on `main` with the native token bridge and CI-green artifacts; the signed release is pending the release signing key.

## Verification

- 72 Python tests pass.
- Worker and inline JavaScript pass `node --check`.
- Android debug APK: versionCode 20 / versionName 1.7.12.
- Build APK, unsigned iOS IPA, and Security scan are green on commit `8fe3dbe`.
- `app-debug.apk` contains the `voidaiWorkerHeaders` and `voidaiAccessToken` bridge paths.
- Secret scan: no credential-shaped strings in tracked files.

## Artifacts

- `VOID-AI-Odyssey-1.7.11-release.apk`
- `VOID-AI-Odyssey-1.7.11-unsigned.ipa`
- SHA-256 files for both

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.11)

---

## v1.7.10 — VOIDAI 1.7.10 - vortex fixes

Published: 2026-11-28

This release was created by an AI agent (OpenHands) on behalf of jvoidial.

## VOIDAI 1.7.10 — vortex fixes

Follow-up fixes after the PHB God-Code Vortex integration.

- `/vortex`, `/godcode`, and `/codex` now require an explicit slash or `@` prefix. A natural question about codex no longer gets hijacked into a symbolic packet.
- Natural phrases such as “show the vortex state” still map to `/vortex`.
- Synthetic codex output now reports the real nearest score, not a false 7/7.
- Automatic symbolic context is limited to vortex-specific terms. Generic uses of “portal”, “veil”, “coherence”, or “stability” no longer trigger it.
- App local fallback and Worker output now agree on nearest-score reporting.
- Worker version 3.6.1.

## Verification

- 71 Python tests pass.
- All inline JavaScript blocks pass `node --check`.
- Worker `worker.js` passes `node --check`.
- Secret guard reports no credential-shaped strings.
- Android APK is versionCode 18 / versionName 1.7.10.
- iOS unsigned IPA is build 18 / version 1.7.10.
- Build APK, iOS IPA, and Security scan are green on commit 565a8af.

## Deployment note

The live Worker remains 3.5.2 until `CLOUDFLARE_API_TOKEN` and
`CLOUDFLARE_ACCOUNT_ID` are configured and the Deploy Worker workflow is run.
The app Vortex command works now through its local fallback.

## Artifacts

- `VOID-AI-Odyssey-1.7.10-release.apk`
- `VOID-AI-Odyssey-1.7.10-unsigned.ipa`
- SHA-256 files for both

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.10)

---

## v1.7.9 — VOIDAI 1.7.9 - PHB God-Code Vortex

Published: 2026-11-28

This release was created by an AI agent (OpenHands) on behalf of jvoidial.

## VOIDAI 1.7.9 — PHB God-Code Vortex

Adds the sandboxed symbolic God-Code Vortex layer to VOIDAI.

- `/vortex`, `/godcode`, and `/codex` show a deterministic packet with coherence, stability, the seven-symbol codex, portal, veil, energy, and evolution.
- Natural questions about the vortex, codex, vitruvian threshold, golden ratio, portal, or veil get a compact symbolic system-context block.
- The app has a local offline fallback, so the command still works if the Worker `/vortex` route is not deployed yet.
- Python CLI: `@vortex`, `@godcode`, and `@codex`.
- Worker: `/vortex` endpoint, `/brain` vortex state, `/capabilities` metadata, and Worker version 3.6.0.

Security review of `jvoidial/phb-godcode-vortex`:

- Only the pure symbolic engine was ported.
- Excluded: installer, P2P socket listener/sender, shell orchestration, CORS HTTP server, file-writing feed generator, logs, token/ecosystem data, and the Azure deployment workflow.
- The port has no network, subprocess, eval, exec, shell, or file-write calls.
- Step, attempt, and output sizes are bounded.
- All results are labeled symbolic geometry, not a physical, neurological, medical, or consciousness measurement.
- The tracked-file secret guard reports no credential-shaped strings.

## Verification

- 71 Python tests pass.
- All inline JavaScript blocks pass `node --check`.
- Worker `worker.js` passes `node --check`.
- Android lint has 0 errors; existing warnings only.
- Android APK is versionCode 17 / versionName 1.7.9.
- iOS unsigned IPA is build 17 / version 1.7.9.
- Build APK, iOS IPA, and Security scan are green on commit 977dba1.

## Deployment note

The live Worker is still 3.5.2. The `Deploy Worker` workflow requires
`CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` repository secrets.
The app command works without that deployment through its local fallback.

## Artifacts

- `VOID-AI-Odyssey-1.7.9-release.apk`
- `VOID-AI-Odyssey-1.7.9-unsigned.ipa`
- SHA-256 files for both

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.9)

---

## v1.7.8 — VOIDAI 1.7.8 - predict retry

Published: 2026-11-25

This release was created by an AI agent (OpenHands) on behalf of jvoidial.

## VOIDAI 1.7.8

PREDICT mode no longer surfaces a bare 502 on the first empty provider reply.

- Retries 502, 503, 429, 204, 205, timeout, and empty-upstream replies three times with a short delay.
- Then retries the same prompt on the stable Groq route.
- Shows the Worker's provider detail in the error instead of only `HTTP 502`.
- Adds a clear hint to retry or switch to FAST mode if every provider is empty.
- Worker source 3.5.3 adds a Workers AI fallback for PREDICT and PROTEIN.

### Deployment note

The Worker code is in the repository, but the live Worker is still 3.5.2.
The `Deploy Worker` workflow failed because `CLOUDFLARE_API_TOKEN` is not
configured in the repository. Add that secret and `CLOUDFLARE_ACCOUNT_ID`, then
run the workflow, or deploy with `wrangler deploy` from `cloudflare-worker/`.

## Verification

- 69 Python tests pass.
- 12/12 inline JavaScript blocks pass `node --check`.
- Live PREDICT requests returned HTTP 200 on three direct tests.
- Android APK signed as versionCode 16 / versionName 1.7.8.
- iOS unsigned IPA is build 16 / version 1.7.8.
- Security scan, Build APK, and iOS workflows are green on commit 60c0fd2.

## Artifacts

- `VOID-AI-Odyssey-1.7.8-release.apk`
- `VOID-AI-Odyssey-1.7.8-unsigned.ipa`
- SHA-256 files for both

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.8)

---

## v1.7.7 — VOIDAI 1.7.7 - built-in listening

Published: 2026-11-25

This release was created by an AI agent (OpenHands) on behalf of jvoidial.

## VOIDAI 1.7.7

Listening is now built into the VOICE / LISTEN toggle. No Whisper URL or local
server is needed for the normal path.

- Android uses the system `SpeechRecognizer`.
- iOS uses `SFSpeechRecognizer` with an `AVAudioEngine` tap.
- Tap VOICE or LISTEN, speak, and partial text appears in the composer.
- In hands-free mode the final transcript sends automatically, the reply is
  spoken with native TTS, then listening resumes.
- Microphone permission is requested once and remembered by the OS.
- The Whisper URL remains an optional fallback for recorded-audio uploads.
- No Supabase, Worker, Cloudflare, or key changes.

## Verification

- 68 Python tests pass.
- 12/12 inline JavaScript blocks pass `node --check`.
- Android APK signed and verified as versionCode 15 / versionName 1.7.7.
- iOS unsigned IPA verified as build 15 / version 1.7.7.
- Security scan, Build APK, and iOS workflows are green on commit 962508f.

## Artifacts

- `VOID-AI-Odyssey-1.7.7-release.apk`
- `VOID-AI-Odyssey-1.7.7-unsigned.ipa`
- SHA-256 files for both

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.7)

---

## v1.7.6 — VOIDAI 1.7.6 - iOS Whisper mic permission

Published: 2026-11-25

This release was created by an AI agent (OpenHands) on behalf of jvoidial.

## VOIDAI 1.7.6

Fixes the last permission gap in the optional Whisper listening mode.

- iOS WKWebView now grants microphone capture for the local `index.html` page.
  Without this, `getUserMedia` was denied even after the system microphone
  permission prompt, so recorded audio never reached Whisper.
- Camera capture is still denied; gallery photo selection is unchanged.
- This is the same Whisper feature from 1.7.5: record a clip, auto-stop after
  silence, POST it to `/listen`, and put the transcript in the composer or
  send it in hands-free mode.

## Setup reminder

```
pip install -r local-media/requirements-stt.txt
sudo apt install ffmpeg
python local-media/stt_server.py
```

In the app: **TOOLS -> AI VOICE -> Whisper URL**:
`http://<computer-lan-ip>:8002/listen`, then **SAVE LISTEN URL**.

For a remote phone, use an HTTPS tunnel:
```
cloudflared tunnel --url http://localhost:8002
```
and paste `https://<tunnel-host>/listen`.

## Verification

- 68 Python tests pass.
- 12/12 inline JavaScript blocks pass `node --check`.
- Android APK signed and verified as versionCode 14 / versionName 1.7.6.
- iOS unsigned IPA verified as build 14 / version 1.7.6.
- Security scan, Build APK, and iOS workflows are green on commit 9a93190.

## Artifacts

- `VOID-AI-Odyssey-1.7.6-release.apk`
- `VOID-AI-Odyssey-1.7.6-unsigned.ipa`
- SHA-256 files for both

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.6)

---

## v1.7.5 — VOIDAI 1.7.5 - native voice + Whisper listening

Published: 2026-11-25

This release was created by an AI agent (OpenHands) on behalf of jvoidial.

## VOIDAI 1.7.5

Voice output now uses the phone's native TTS engine, and listening can optionally use a local Whisper service.

### Fixed: silent voice replies
- Android uses a native `TextToSpeech` bridge instead of depending only on Web Speech, which is often silent inside a WebView.
- iOS uses `AVSpeechSynthesizer` with a spoken-audio session and speaker output.
- Both pick a young female English system voice, then fall back to Web Speech if native TTS is unavailable.
- Native completion callbacks resume voice mode after a reply.
- Auto-speak remains ON by default for new installs.

### Added: optional Whisper listening
- `TOOLS -> AI VOICE` now has a **Whisper URL** field and **SAVE LISTEN URL** button.
- With a URL set, VOICE/LISTEN records a short clip, auto-stops after silence, uploads it, and places the transcript in the composer.
- In hands-free mode the transcript is sent automatically.
- Empty URL keeps the existing device speech recognition.
- The repo now includes `local-media/stt_server.py`, a dependency-free HTTP server for Whisper `tiny` on port 8002, plus a Dockerfile and setup guide.
- Private-LAN HTTP endpoints are allowed; HTTPS is recommended for remote use.

### Setup
```
pip install -r local-media/requirements-stt.txt
sudo apt install ffmpeg
python local-media/stt_server.py
```
Then set the app URL to `http://<computer-lan-ip>:8002/listen` and save.

For a phone outside the LAN, expose the service with HTTPS:
```
cloudflared tunnel --url http://localhost:8002
```
and use `https://<tunnel-host>/listen`.

### Verification
- 68 Python tests pass.
- 12/12 inline JavaScript blocks pass `node --check`.
- Local STT server health and error paths tested.
- Android APK builds and is signed with the existing release certificate.
- iOS unsigned IPA builds on the GitHub Actions macOS runner.
- Security scan, Build APK, and iOS workflows are green on commit b28668d.

### Artifacts
- `VOID-AI-Odyssey-1.7.5-release.apk` - signed Android APK, versionCode 13
- `VOID-AI-Odyssey-1.7.5-unsigned.ipa` - unsigned iOS IPA, build 13
- SHA-256 files for both artifacts

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.5)

---

## v1.7.4 — VOIDAI 1.7.4 - young female auto-speak

Published: 2026-11-25

This release was created by an AI agent (OpenHands) on behalf of jvoidial.

## VOIDAI 1.7.4

Voice replies are now on by default and prefer a young female English voice.

- New installs auto-speak assistant replies. Existing users keep their saved AUTO-SPEAK setting.
- Auto voice selection prefers young female English system voices, including Samantha, Aria, Jenny, Ava, Emma, Olivia, Karen, and Google US English.
- Known male voice names are skipped when a female alternative exists.
- Auto speech uses pitch 1.12 and rate 1.03 for a younger delivery. Choosing a specific voice keeps natural pitch.
- The voice picker now shows `VOICE: AUTO (FEMALE)`.
- Version 1.7.4, versionCode 12.

The voice is still the system WebView voice. "20-year-old" is approximated by voice choice, pitch, and speed; a real age-specific voice needs a hosted neural TTS model.

## Verification

- 66 Python tests pass.
- 12/12 inline JavaScript blocks pass node --check.
- Android release build signed with the existing release certificate.
- iOS unsigned IPA built by the GitHub Actions macOS job.
- Security scan, Build APK, and iOS IPA workflows are green on commit 21040b4.

## Artifacts

- VOID-AI-Odyssey-1.7.4-release.apk - signed Android APK
- VOID-AI-Odyssey-1.7.4-unsigned.ipa - unsigned iOS IPA
- SHA-256 files for both artifacts

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.4)

---

## v1.7.3 — VOIDAI 1.7.3 - builder prompts in 3D, 4D, and 5D

Published: 2026-11-25

This release was created by an AI agent (OpenHands) on behalf of jvoidial.

## VOIDAI 1.7.3

Builder prompts now drive the preview in 3D, 4D, and 5D.

- A concrete prompt such as "build a human" is sent to the builder model instead of silently loading a generic tesseract or penteract.
- Switching 3D, 4D, or 5D regenerates the same prompt at the selected dimension.
- SIM LAB routes object prompts into the AI builder at the selected dimension; its 3D BUILD button carries the prompt and dimension across.
- `/build` is now an alias for `/builder`.
- Version 1.7.3, versionCode 11.

## Verification

- 65 Python tests pass.
- 12/12 inline JavaScript blocks pass node --check.
- Android release build signed with the existing release certificate.
- iOS unsigned IPA built by the GitHub Actions macOS job.
- Security scan, Build APK, and iOS IPA workflows are green on commit 0a7ae69.

## Artifacts

- VOID-AI-Odyssey-1.7.3-release.apk - signed Android APK
- VOID-AI-Odyssey-1.7.3-unsigned.ipa - unsigned iOS IPA
- SHA-256 files for both artifacts

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.3)

---

## v1.7.2 — VOIDAI 1.7.2 - gallery-only photos and voice

Published: 2026-11-25

This release was created by an AI agent (OpenHands) on behalf of jvoidial.

## VOIDAI 1.7.2

Gallery-only photo capture. No live camera, no live video, and no screen share.

- Photos are chosen from the system gallery only.
- Android CAMERA permission removed; WebView video capture denied.
- iOS uses PHPicker only; camera picker and NSCameraUsageDescription removed.
- /live, /astra, /photo, /camera, and /look open the gallery.
- Voice mode, listening, auto-speak, PHB persona, 11 modes, Supabase, Cloudflare Worker, and server-side keys are unchanged.

## Verification

- 63 Python tests pass.
- 12/12 inline JavaScript blocks pass node --check.
- Android release build signed with the existing release certificate.
- iOS unsigned IPA built by the GitHub Actions macOS job.
- Security scan and both build workflows are green on the tagged commit.

## Artifacts

- VOID-AI-Odyssey-1.7.2-release.apk - signed Android APK
- VOID-AI-Odyssey-1.7.2-unsigned.ipa - unsigned iOS IPA
- SHA-256 files for both artifacts

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.7.2)

---

## v1.5.0 — VOIDAI 1.5 — security hardening

Published: 2026-11-25

> **Android install fix:** The APK was re-signed with the project release certificate (SHA-256 `47eb9172b0b4338dbd86ecd3b925ff421fbf0cd991edfc2f61aaabf12e249784`).

This release was created by an AI agent (OpenHands) on behalf of jvoidial.

# VOIDAI 1.5 security/hardening release

APK and IPA built from `0c5f218`; Worker `3.4.2`.

## Fixed
- Android WebView no longer allows a remote/data page to inherit the native JavaScript bridge; remote links open in the system browser.
- Disabled `allowUniversalAccessFromFileURLs` and `allowFileAccessFromFileURLs`.
- Android backup disabled so auth tokens and chats are not included in ADB/cloud backups.
- Android OAuth callback no longer imports tokens directly from the URL; Supabase SDK PKCE/state validation is authoritative, and the SDK flow is explicitly set to PKCE (its default is ATT/IMPLICIT).
- Android upload bridge now limits size and strips path components from storage object names.
- iOS requires an exact OAuth `state` match and a PKCE `code`; implicit token import was removed.
- iOS blocks remote/data/blob navigation so the WKWebView bridge is never exposed to an untrusted page.
- Worker no longer falls back to a hard-coded personal identity; missing user IDs resolve to `guest`.
- Worker JSON responses now send `X-Content-Type-Options: nosniff` and `Referrer-Policy: no-referrer`.
- Python HTTP servers reject untrusted client-supplied LLM base URLs and refuse non-loopback binds without an API token.
- KaTeX/highlight.js CDN assets are pinned with SHA-384 subresource integrity.

- WebGL builder: AI scene extraction now drops leading/trailing prose and invalid trailing lines, and syntax-checks code before sandbox execution.

- Builder: prompt and AI BUILD now resolve 3D/4D/5D explicitly; 4D/5D use the local mathematical projection templates so the DIM button, template, and preview stay in sync.

- GPT sync: Worker reports all 11 modes and the builder mode instruction is present.
- Builder: strips model-added ES-module imports and scene/camera/renderer redeclarations before sandbox execution; 3D/4D/5D resolution stays tied to the prompt.
- Image Maker now honors model/size/seed when the provider supports them, falls back to FLUX 1024×1024 when Pollinations is rate-limited or rejects a model, and shows the actual provider, model, size, seed, and fallback reason.

## Verification
- pytest: 58 passed.
- Security scan: passed; no credential-shaped strings in tracked files.
- Build APK: success; versionCode 6 / versionName 1.5.
- Build unsigned iOS IPA: success; version 1.5 (6), `com.voidai.app`.
- Worker `/health`: 3.4.1; all protected routes return 401 without `X-VOID-KEY`; chat returns 200 with the key.
- Worker secrets preserved: AI, GITHUB_TOKEN, GROQ_API_KEY, OPENROUTER_API_KEY, SUPABASE_ANON_KEY, SUPABASE_URL, VOIDAI.

## Install notes
- `VOIDAI-1.5-debug.apk` is a debug-signed APK, not a Play Store release.
- `VOIDAI-1.5-unsigned.ipa` is unsigned and must be signed with your Apple developer identity before installation.

## Open risk (requires Supabase dashboard access)
- The Supabase `anon` key can read `voidai_reflections` rows across users (RLS is not restricting reads). This was left unchanged because the task said to leave Supabase configuration as is. Restrict the tables with RLS and use a server-side service role key in the Worker, or route memory through an authenticated endpoint.
- The Worker still uses the shipped app key (`X-VOID-KEY`) as its API gate. It is extractable from any APK/IPA, so rate limiting and provider quotas remain the main abuse controls.

[Release](https://github.com/jvoidial/void-ai-apk/releases/tag/v1.5.0)

---
