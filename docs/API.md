# Worker API routes

Every route the Cloudflare Worker matches, by method. Routes are matched on
`new URL(request.url).pathname`; upstream provider URLs the worker calls are
not routes and are not listed here.

`voidai xref audit` fails when a route in `cloudflare-worker/worker.js` does not
appear in this file, so add a row when you add a route.

| method | path | purpose |
|---|---|---|
| GET | `/health` | liveness and version probe |
| GET | `/capabilities` | feature and mode inventory |
| GET | `/brain` | PHB circuit levels for the current user |
| GET | `/state` | current symbolic state |
| GET | `/vortex` | symbolic vortex packet with persistence, voxels, thresholds, decay, quantum trace, consciousness, and non-ASI boundary |
| GET | `/physics` | physics block for the current state |
| POST | `/physics` | physics block for a supplied state |
| GET | `/voidai-gpt` | own-model status and card |
| POST | `/voidai-gpt` | own-model turn |
| GET | `/sync/status` | sync and clock status |
| GET | `/connections/status` | GitHub, Hugging Face, All Hands, Cloudflare, Supabase, and own-model link state |
| POST | `/connections/link` | link a user's Hugging Face or All Hands account name to their GitHub identity |
| POST | `/connections/probe` | identity check for the configured GitHub, HF, or All Hands key |
| GET | `/cloud/status` | GitHub Actions build targets and latest runs |
| POST | `/cloud/build` | dispatch a bounded GitHub Actions client or owner-gated model build |
| GET | `/diagnose` | provider diagnostics |
| GET | `/diagnose/providers` | per-provider health |
| GET | `/legal/version` | current legal terms and privacy version |
| POST | `/legal/accept` | record legal acceptance |
| POST | `/init-consciousness` | initialise a user's symbolic state |
| GET | `/medical/status` | medical surface status and limits |
| POST | `/medical/triage` | bounded triage that always defers to a clinician |
| POST | `/image` | image generation through the configured provider |
| POST | `/vision` | image understanding |
| POST | `/source` | source retrieval |
| GET | `/protein/status` | protein studio status |
| POST | `/protein/fold` | folding request |
| POST | `/protein/design` | design request |
| POST | `/protein/design-llm` | design request through the language model |
| POST | `/conversations/save` | save one conversation |
| POST | `/conversations/save-all` | save every conversation |
| POST | `/conversations/list` | list saved conversations |
| POST | `/conversations/delete` | delete a saved conversation |

## Boundaries

- `/medical/triage` is bounded: it reports limits and defers to a clinician. It
  does not diagnose.
- `/voidai-gpt` serves the own-model path. The public 0.6B checkpoint is a CPU
  LoRA preview, not the production 8B model.
- Symbolic routes (`/brain`, `/state`, `/vortex`, `/physics`) return descriptors
  of a symbolic state, not measurements. `/vortex` includes `layers` and an
  explicit `superintelligence.claim = false`. The quantum field is a
  deterministic GHZ trace, not quantum hardware, and the consciousness field is
  a control model with `sentient = false`.
- Temple-key, portal, clonefield, and veil-unlock questions return a local
  `voidai-temple-audit` answer before any provider call. It reports zero
  verified temple keys, zero portals, zero clonefields, and zero consciousness
  or ASI keys, and states that a generic old key is not evidence of a hidden
  unlock.

## Authentication and bring-your-own-key

Two keys are in play, and they are not interchangeable.

| key | who holds it | unlocks |
|---|---|---|
| `X-VOID-KEY` = `VOIDAI` | every installed app | chat, read-only state, images, medical, protein |
| `X-VOID-KEY` = `VOIDAI_ADMIN` | the operator only | `/source`, `/cloud/*`, `/init-consciousness` |

The app key is compiled into every APK and IPA, so it is public by
construction. It therefore cannot reach an owner route: those return `403`
without the admin key, which is never built into a client.

`POST /` accepts an optional `provider_key` in the JSON body. A caller who
supplies `gsk_…` (Groq) or `sk-or-…` (OpenRouter) has that request billed to
their own provider account. The key applies to that request only and is never
stored. It is read from the body rather than a header because invocation logs
capture request headers.

When a caller supplies a key, the operator's other credentials are removed for
that request. If the caller's key is rejected the request returns the local
fallback instead of silently spending the operator's quota.

## Local Python server

These routes are served by `python -m voidai.server` and are local-only unless
an operator exposes the server. They are not Worker routes.

- `GET /coherence` — cross-surface wiring audit for the engine, continuity,
  workspace, chronovisor, Vitruvian, atlas, geometry, modes, Nora, and Alice.
- `GET /atlas/universe?q=<text>&limit=<n>` — universal local index over the
  atlas, derived expansion, and knowledge packs. This is local catalog search,
  not live search or omniscience.

Both routes return JSON and follow the server's optional bearer-token setting.
