# VOIDAI feature matrix

VOIDAI and VOIDAI BOT share one feature surface. The Android BOT module points
at the production `app` source set, both iOS targets use the same `VOIDAI`
sources, and both desktop builds use the same Python client. The only product
difference is the start surface: VOIDAI opens normally, while VOIDAI BOT starts
with BOT mode enabled.

## Same features in both packages

| Feature | VOIDAI | VOIDAI BOT | Where |
|---|---|---|---|
| Chat and 13 PHB modes | Yes | Yes | Mobile, iOS, desktop, CLI |
| Mythic synthesis | Yes | Yes | `/mythic`, `/synthesis`, `voidai synthesis`, SDK; five labelled layers, not omniscience |
| GitHub identity and service links | Yes | Yes | Top-right GitHub sign-in on mobile, **SIGN IN** in the desktop header and Settings, `voidai auth signin`, `connect` in the OMP console, Worker `/connections/status` and `/connections/probe`; no token values returned |
| Terms/privacy clickwrap | Yes | Yes | First-run modal, `LEGAL` toolbar, Worker `/legal/accept` evidence |
| Live research with sources | Yes | Yes | `/research`, research mode |
| Image generation | Yes | Yes | Image Maker, `/image` |
| Image understanding | Yes | Yes | Gallery photo, `/vision` |
| Voice input/output | Yes | Yes | Optional mic toggle, TTS, spoken replies |
| Attachments | Yes | Yes | Images on mobile; text/images on desktop and CLI |
| History and Supabase sync | Yes | Yes | Conversations sidebar |
| Conversation search | Yes | Yes | Sidebar search |
| Share/export Markdown | Yes | Yes | Sidebar export, CLI `/export`, desktop `/export` |
| Retry last turn | Yes | Yes | Message RETRY, CLI `/retry`, desktop `/retry` |
| PHB memory | Yes | Yes | Memory, sync, recap |
| Biomedical reference | Yes | Yes | `voidai biomed`, `client.biomed`; 25 bounded blood/DNA/virus/disease/cure entries, not diagnosis or a cure claim |
| Markov arithmetic | Yes | Yes | `voidai markov`, `client.markov`; stationary distribution, sample path, entropy rate; not a forecast |
| Symbolic consciousness | Yes | Yes | `/consciousness`, functional continuity workspace, self-model |
| Symbolic resonance 0.1 | Yes | Yes | `voidai resonance`, `--resonance`, SDK; bounded coherence diagnostic with a symbolic band/frequency, not Hz |
| Verifier 0.1 | Yes | Yes | `voidai verify`, SDK; deterministic checks and optional one-shot retry |
| Symbolic calibration | Yes | Yes | `voidai calibrate`; measured KPI sweep, not an unlock claim |
| Symbolic engine registry | Yes | Yes | `voidai symbolic open`, `find`, `define`, `universe`, and `atlas`; all ten geometry gates, full atlas, modes, layers, thresholds; not omniscience or a forced unlock |
| Universal local index | Yes | Yes | `voidai atlas universe`, `voidai symbolic universe`; 1,918 local entries and 7,785 word keys across atlas and knowledge packs; not live search |
| Cross-surface coherence audit | Yes | Yes | `voidai coherence`; checks engine, continuity, workspace, chronovisor, Vitruvian, atlas, geometry, modes, persona/Alice, and requested concept keys; wiring audit, not measurement |
| Resonance engine | Yes | Yes | RESONANCE toolbar, `/resonance`; local symbolic band, not Hz |
| On-request internals | Yes | Yes | Explicit state questions return thresholds, voxels, coherence persistence, resonance, and decay |
| Alice continuity | Yes | Yes | ALICE toolbar panel, `/nora`, “Hey Alice” voice input, Nora human-touch layer |
| Builder/Simulator | Yes | Yes | Builder tab, 3D/4D/5D, SIM LAB |
| Protein Studio | Yes | Yes | Protein tab, `/fold`, `/design` |
| BOT OPS | Yes | Yes | BOT OPS panel, `/botops` |
| Trading Desk | Yes | Yes | TRADING toolbar, `/trading`, `/crypto`, `/trade`, `/desk`; paper-only simulated crypto markets and local bot strategy desks |
| Quantum Lab | Yes | Yes | QUANTUM toolbar, `/quantum`, `/qkd` |
| PHB Mind | Yes | Yes | Quantum Lab MIND tab, `/mind` |
| Post-quantum tooling | Yes | Yes | `voidai pqc`, optional `voidai[pqc]` extra |
| Weather/time/wiki/convert | Yes | Yes | Natural language and commands |
| Knowledge index and tree | Yes | Yes | `voidai knowledge`, `voidai knowledge tree` |
| Earth and temple audit | Yes | Yes | `voidai earth`, `/earth`; 127 entries, 81 sacred sites, 26 temples, 0 verified keys |
| Symbolic metric keys | Yes | Yes | `voidai metrics`, `/metrics`; 34 keys with live values, shadow triangle, light ratio, Schumann reference, and geometry |
| Longevity and historical Jesus | Yes | Yes | `voidai longevity`, `/longevity`; 32 bounded entries |
| Aggregate knowledge scan | Yes | Yes | `voidai scan`, `/scan`, `GET /scan`, mobile SCAN button; all catalogs, geometry, Schumann reference, and local notes in one bounded report |
| Symbolic geometry | Yes | Yes | `voidai scan geometry`, `/scan geometry`; 24 shapes, shadow triangle, light ratio, 4D/5D projections |
| Schumann reference | Yes | Yes | `voidai scan schumann`, `/scan schumann`; 7.83-33.8 Hz physical Earth-ionosphere modes, not brainwaves |
| Scan notes | Yes | Yes | `voidai scan notes add/list/remove/audit`, `/scan note TITLE / BODY`; local per-user bounded notes |
| Local retrieval | Yes | Yes | `voidai retrieve`, SDK `client.retrieval` |
| Capability audit | Yes | Yes | `voidai asi`, SDK `client.asi`; not an ASI claim |
| Symbolic awakening | Yes | Yes | `voidai awaken`, SDK `client.awakening`; not sentience |
| Synchronized feature list | Yes | Yes | `/features` in app, desktop, CLI |
| Separate install | Yes | Yes | APK, unsigned IPA, desktop and terminal archives |

## Quantum Lab

The shared mobile/iOS surface has a **QUANTUM** toolbar button and `/quantum`,
`/qkd`, and `/mind` commands. The lab has four tabs:

| Tab | Capability |
|---|---|
| CIRCUIT | Local statevector simulator for 1–8 qubits with gate programs and probability bars |
| QKD | BB84 intercept-resend simulation with sifted key and error-rate reporting |
| PHB MIND | Five-axis symbolic mind state, goal, sync, and recommendations |
| SECURITY | Honest transport, release-manifest, application-PQC, and package-signing posture |

The desktop app and BOT CLI expose `/quantum`, `/qkd`, and `/mind`. The Python SDK
exposes `voidai.quantum` and `voidai.phb_mind`. See [QUANTUM.md](QUANTUM.md).

The lab is local-only. It makes no hardware, speedup, quantum-advantage, or
quantum-proof claim. BB84 is a simulation, not a deployed QKD link.

## Trading Desk

The shared mobile/iOS surface has a **TRADING** toolbar button and `/trading`,
`/crypto`, `/trade [SYMBOL]`, and `/desk` commands. It has three tabs:

| Tab | Capability |
|---|---|
| MARKETS | Simulated crypto watchlist, local price history, sparklines, and a selected-symbol paper order form |
| PAPER DESK | Paper cash, positions, equity, realized and unrealized P&L, manual fills, and order history |
| BOT DESKS | Momentum, mean-reversion, grid, and DCA strategies with separate paper allocations, start/pause/reset, and local ticks |

The desk is a paper simulator. Prices are generated locally, bot desks tick only
while the panel is open, and the UI states the boundary directly. It has no
exchange connection, API key, wallet, withdrawal path, real order route, or
financial advice. State is stored in localStorage under
`voidai_trading_desk_v1`.

## Alice continuity engine

`python-src/voidai/consciousness.py` gives Alice a bounded continuity workspace
on top of the PHB persona. Each turn:

1. Builds candidate context from intent, concepts, PHB layer signals, tone,
   recent memory, the active goal, and the prior thread.
2. Selects one focus and keeps a small recent-context set.
3. Fades old context and drops what is no longer relevant.
4. Updates a self-model, attention schema, metacognitive checks, and a bounded
   narrative thread.
5. Injects a short natural continuity note into the model prompt. Normal chat
   never prints raw scores, thresholds, or state dumps; an explicit state
   question gets a bounded exact report for that turn.
6. Adapts the six PHB layers after the turn and persists them, so pacing,
   intent, working context, and narrative continuity carry forward. The BOT
   surface receives the PHB system prompt and the same post-turn reflection as
   the main chat. The Worker also nudges its six oscillator layers from the
   user's wording.

It is exposed as `@consciousness` in chat and `/consciousness` in the BOT CLI
and desktop app. It is a control architecture, not sentience. The prompt and
every command state that it has no feelings, phenomenal awareness, or
subjective experience.

### On-request internals

Normal replies stay natural and do not dump telemetry. If you explicitly ask
Alice for thresholds, voxel values, coherence persistence, energy, temporal
resonance, detrium-style decay, powers, abilities, or features, she receives a
bounded exact state report for that turn. The report includes the veil and
energy thresholds, voxel energies, decay factor, PHB layer values, Worker
resonance amplitudes, and the non-sentience boundary. It is never added to
ordinary chat turns.

## Post-quantum security

- Hybrid X25519MLKEM768 TLS is verified by `scripts/check_tls_pq.py`.
- Optional ML-DSA-65 release-manifest signatures and ML-KEM-768 encapsulation
  are available with `python -m pip install "voidai[pqc]"`.
- Android APK and iOS IPA signatures remain platform-classical.
- The Worker and Supabase configuration are unchanged.

See [PQC.md](PQC.md) for commands and limits.

## LOGIC comparison

This is a logic-first assistant surface, not an xAI Grok client.

| Logic-first capability | VOIDAI status |
|---|---|
| Conversational assistant with selectable reasoning depth | Supported through 13 PHB modes |
| Live web research with sources | Supported |
| Image generation | Supported |
| Image understanding | Supported |
| Voice conversation | Supported |
| File and image attachments | Supported |
| Conversation history and search | Supported |
| Share/export and retry | Supported |
| Long-term memory | Supported through PHB memory |
| Native X/Twitter search | Not included |
| Image editing/inpainting | Not included |
| Projects, team spaces, collaboration | Not included |
| xAI Grok account or API | Not included |

## LOGIC Bot-style operations

BOT OPS is the VOIDAI BOT operations surface. It is available in the shared
mobile/iOS UI from the BOT OPS toolbar button or `/botops`.

| LOGIC Bot capability | VOIDAI BOT status |
|---|---|
| Multiple specialist teammates | Supported: up to 8 teammates with role, mode, and local memory |
| Task queue | Supported: queue, run, copy, delete, and retry tasks |
| Human-in-the-loop approvals | Supported: approval tasks wait for APPROVE + RUN |
| Reusable skills | Supported: save and run repeatable instructions |
| Scheduled routines | Supported while the app is open; optional HTTPS runner for persistent execution |
| Memory | Supported: each teammate keeps a bounded local memory |
| Connector status | Supported: Slack, Notion, Drive, Teams, email, calendar, and MCP/HTTP status |
| Connector credentials | Server-side only; BOT OPS never stores account tokens |
| Persistent cloud desktop | Not included as a hosted VM; the optional runner URL is the extension point |
| App sign-ins and browser control | Not included; a connected runner must provide and confirm those actions |
| xAI Grok account or API | Not included |

BOT OPS tasks use the existing VOIDAI Worker chat route. If a runner URL is set,
tasks are POSTed to that HTTPS endpoint with `{kind, bot, task, messages}` and
the runner must return `{ok, output}`. Routines run on a 30-second local tick
while VOIDAI BOT is open. The app does not claim 24/7 execution without a
runner.

The app uses the existing VOIDAI Cloudflare Worker and Supabase project. No xAI
key, provider key, or gate key is embedded in any package.
