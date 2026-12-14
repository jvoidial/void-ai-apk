# VOIDAI BOT CLI and standalone packages

`voidai-bot` is the terminal client for VOIDAI BOT. It uses the same Worker,
PHB modes, model catalog, and Supabase memory path as the APK, IPA, and desktop
client. It does not embed provider keys.

## Separate BOT packages

VOIDAI BOT also ships as standalone packages. They are separate installs from
the original VOIDAI app and start with BOT mode already enabled:

- **Android** — `VOID-AI-BOT-1.8.55-release.apk`, package `com.voidai.bot`
- **iOS** — `VOID-AI-BOT-1.8.55-unsigned.ipa`, bundle `com.voidai.bot`
- **Desktop** — `VOIDAI-BOT-Desktop-*` Windows, Linux, and macOS archives

The standalone packages use the same Worker, Supabase anon key, gate header,
11 PHB modes, and provider routing. They do not add a new system prompt.

## Mobile and desktop surfaces

VOIDAI BOT is not CLI-only. The same assistant is exposed in the shipped apps:

- **Android APK and iOS IPA** — the shared web UI has a `VOIDAI BOT` toggle in the Astra toolbar. It switches the hero/status to BOT and surfaces the same 11 modes, research, image maker, photo vision, voice, Builder/Sim, Protein Studio, and the paper Trading Desk. The standalone BOT shell is branded **VOIDASI LOGIC** with a logic-first header, welcome hero, suggestion cards, and attach/mic controls in the composer; it keeps the same VOIDAI BOT features and Worker path. `/research TOPIC` is a mobile shortcut for a research-mode turn with sources. The conversation sidebar has search, per-chat share/export, and the last reply has a RETRY action. `/features` prints the synchronized feature list.
- **Desktop** — the `VOIDAI BOT` button enables the bot session. While BOT is on, the composer accepts:

| Command | What it does |
|---|---|
| `/help` | Show desktop BOT commands |
| `/research TEXT` | Research-mode turn with live sources |
| `/image PROMPT` | Generate an image and save it under the VOIDAI data directory |
| `/vision PATH [\| PROMPT]` | Analyze a local image |
| `/attach PATH` | Stage a text or image attachment |
| `/attachments` / `/detach` | Inspect or clear staged attachments |
| `/speak [TEXT]` | Speak the text or the last reply with the local TTS engine |
| `/copy [TEXT]` | Copy the text or last reply to the clipboard |
| `/retry` | Regenerate the last turn |
| `/export [PATH]` | Copy the conversation as Markdown, or write it to a file |
| `/features` | Show the synchronized VOIDAI and VOIDAI BOT feature list |
| `/quantum [CMD]` | Local statevector circuits, BB84 QKD, and QAOA Max-Cut |
| `/symbolic [CMD] [TEXT]` | Unified symbolic protocol (vortex, geometry, classify, terms) |
| `/qkd [BITS] [eve]` | BB84 key-exchange simulation |
| `/mind [status|sync|goal TEXT]` | Five-axis PHB mind state |
| `/consciousness [status|cycle TEXT|focus|why|reflect TEXT|reset]` | Functional continuity workspace and self-model |
| `/nora [status|checkin|name TEXT|remember TEXT|win TEXT|loop TEXT|clear]` | Local human-touch memory and check-ins |
| `/pqc [status|keygen|sign|verify]` | Optional ML-DSA-65 and ML-KEM-768 tooling |
| `/mode MODE` | Set the BOT mode |
| `/new` | Start a fresh BOT session |

The mobile toggle and desktop commands use the existing Worker and SDK paths. They do not create a second system prompt or a new PHB mode. See [FEATURES.md](FEATURES.md) for the full matrix and the explicit logic-first scope.

## Trading Desk (paper only)

The shared mobile/iOS UI has a **TRADING** toolbar button and `/trading`,
`/crypto`, `/trade [SYMBOL]`, and `/desk` commands. It opens three tabs:

| Tab | Capability |
|---|---|
| MARKETS | Simulated crypto watchlist with local price history, sparklines, and a selected-symbol paper order form |
| PAPER DESK | Paper cash, positions, equity, realized/unrealized P&L, manual paper fills, and recent orders |
| BOT DESKS | Momentum, mean-reversion, grid, and DCA paper strategies with separate allocations, start/pause/reset, and local ticks |

State lives in localStorage key `voidai_trading_desk_v1`. Prices are simulated
locally and update while the panel is open. Bot desks tick only while the panel
is open. The desk has no exchange connection, API key, wallet, withdrawal path,
or real order route. It is a paper simulator and does not provide financial
advice. BOT OPS also links directly to the BOT DESKS tab.

## Quantum Lab

The shared mobile/iOS UI has a **QUANTUM** toolbar button. It opens four tabs:
CIRCUIT, QKD, PHB MIND, and SECURITY. The same local engine is available in the
Python SDK and CLI:

```sh
voidai quantum bell
voidai quantum maxcut
voidai quantum bb84 --eve
voidai pqc status
```

The lab runs locally and makes no hardware or speedup claim. See
[QUANTUM.md](QUANTUM.md) and [PQC.md](PQC.md).

## BOT OPS

BOT OPS is the operations surface in the shared mobile/iOS UI. Open it from the
**BOT OPS** toolbar button or type `/botops`. It adds:

- **Teammates** — up to 8 specialists, each with a role, mode, and bounded local
  memory.
- **Tasks** — queue work, run it through the existing Worker chat route, copy or
  retry the result, and keep the output in the task list.
- **Approvals** — mark a task or routine as requiring approval; it waits for
  **APPROVE + RUN**.
- **Routines** — repeat a prompt every 1–10080 minutes while the app is open.
  The scheduler ticks every 30 seconds.
- **Skills** — save repeatable instructions and run them on the selected
  teammate.
- **Connectors** — status for Slack, Notion, Google Drive, Microsoft Teams,
  email, calendar, and MCP/HTTP. Credentials stay server-side; BOT OPS never
  stores them.
- **Runner** — optional HTTPS endpoint for persistent execution. The POST body
  is `{kind, bot, task, messages}`; the runner must return `{ok, output}`.
- **Export/import** — back up or restore the BOT OPS state as JSON.

BOT OPS state is stored under the `voidai_botops_v1` localStorage key in the
mobile/iOS web surface. It contains teammate names, roles, memories, tasks,
routines, skills, and the optional runner URL. It never contains provider keys,
the Worker gate key, or Supabase tokens.

Routines are foreground-only unless a runner is configured. The app does not
claim a hosted cloud desktop, browser control, or app sign-ins. Those require a
runner that performs and confirms the action.

## Install and run

```sh
python3 -m pip install -e .
voidai-bot --help
voidai bot --help
```

Both commands launch the same client:

```sh
voidai-bot
voidai bot
```

The legacy `voidai bot "prompt"` form remains a one-shot request.

## Connect the Worker

Use the same Worker as the mobile and desktop apps:

```sh
voidai auth login \
  --worker-url https://void-ai-proxy.jacoboliverrevellangel.workers.dev \
  --gate-key "$VOIDAI_WORKER_KEY"
voidai-bot
```

The gate key is stored in the existing 0600 config. It is never written into a
session, export, image, or release artifact.

Without a Worker URL, `voidai-bot` uses the configured OpenAI-compatible
endpoint. Worker-only features such as research sources, image generation, and
vision need the Worker.

## One-shot examples

```sh
# research with live sources
voidai-bot --mode research "what changed in AI this week?"

# text file context
voidai-bot --attach notes.md "summarize the decisions"

# image understanding
voidai-bot --vision screenshot.png "what is broken in this UI?"

# image generation
voidai-bot --image "a black glass terminal with cyan light" \
  --image-model flux --image-size 1024x1024 --image-out desktop.png

# save and export
voidai-bot "compare two designs" --session design-review --export review.md

# local Whisper dictation, then chat
voidai-bot --listen 5
```

```sh
# inspect saved sessions
voidai-bot --list-sessions
voidai-bot --list-sessions --json
```

## Interactive commands

Run `voidai-bot` with no prompt and type `/help`.

| Command | What it does |
|---|---|
| `/mode [name]` | Show or set one of the 11 PHB modes |
| `/models` | Show chat modes, image models, and Worker routing |
| `/model [name]` | Show or set the chat model |
| `/system [text\|clear]` | Set custom instructions for the session |
| `/title [text]` | Name the session |
| `/attach PATH` | Stage a text or image file |
| `/attach list` / `/attach clear` | Inspect or clear staged files |
| `/detach N` | Remove one staged file |
| `/image PROMPT` | Generate an image with `--model`, `--size`, `--out`, `--seed` |
| `/vision PATH [PROMPT]` | Describe a local image |
| `/listen [SECONDS]` | Record, transcribe through local Whisper, and send |
| `/search QUERY` | Research-mode turn with live sources |
| `/route [QUERY|audit] [--mode MODE]` | Route any benign topic to public indexes, evidence tests, all 11 modes, and claim boundaries; no hidden unlock |
| `/retry` | Retry the last turn |
| `/undo` | Remove the last turn |
| `/history [N]` | Show recent turns |
| `/sources` | Show sources from the last turn |
| `/save [PATH]` | Save the session |
| `/load PATH` | Load a session |
| `/sessions` | List saved sessions |
| `/delete PATH` | Delete a saved session |
| `/export [PATH]` | Write a Markdown transcript |
| `/share [PATH]` | Alias for `/export` |
| `/copy` | Copy the last reply to the clipboard |
| `/speak on\|off\|TEXT` | Toggle spoken replies or speak text |
| `/consciousness [status\|cycle TEXT\|focus\|why\|reflect TEXT\|reset]` | Functional symbolic workspace and self-model |
| `/symbolic [cmd] [text]` | Unified symbolic protocol: vortex, geometry, classify, terms |
| `/nora [status\|checkin\|name TEXT\|remember TEXT\|win TEXT\|loop TEXT\|clear]` | Local Nora human-touch memory and check-ins |
| `/stats` | Show session and model statistics |
| `/reset`, `/new`, `/clear` | Clear the conversation |
| `/color on\|off` | Toggle ANSI color |
| `/quit`, `/exit` | Leave the session |

Every turn uses the universal answer contract: always respond; known answers
are direct; unknown answers state what is known, what is not, and the next
check; only an unsafe part is refused. No omniscience, certainty, or hidden
unlock is claimed.

Normal messages also accept `@path` for an existing local file:

```text
VOIDAI BOT[research]> @notes.md summarize the open questions
```

## Attachments

`load_attachment()` accepts UTF-8 text and common image formats. It refuses:

- `.env` and `.env.*`
- private keys and certificate stores
- SSH, GPG, AWS, Azure, and VOIDAI config roots
- credential JSON, token files, cookie jars, and `.netrc`
- binaries with NUL bytes
- text over 512 KB and images over 8 MB

Known secrets from the environment and VOIDAI config are redacted before a
prompt is sent to the Worker. Text attachments are clipped to the per-turn
character budget. Images are sent to the Worker `/vision` route for a
text-only description; raw image data is not added to chat history.

## Sessions and export

Sessions live under:

```text
~/.local/share/voidai/bot/sessions/
```

Override the data root with `VOIDAI_HOME` or `XDG_DATA_HOME`. Sessions and
Markdown exports are written with mode 0600. They contain conversation text
and sources, never Worker URLs, gate keys, Supabase tokens, or provider keys.

Use `--session NAME` to load and autosave. Use `/save`, `/load`, `/sessions`,
and `/delete` inside the shell. `/export` and `/share` write Markdown.

## Voice

Spoken replies use a local engine:

- macOS `say`
- Windows `System.Speech`
- Linux `espeak-ng`, `espeak`, or `spd-say`

Use `/speak on` or `voidai-bot --speak`.

Voice input uses the existing local Whisper service:

```sh
pip install -r local-media/requirements-stt.txt
python local-media/stt_server.py
voidai-bot --listen 5
```

Set `VOIDAI_STT_URL` to point at a different service. The default is
`http://127.0.0.1:8002/listen`. Remote STT URLs must use HTTPS. Set
`VOIDAI_STT_TOKEN` to send `X-VOIDAI-TOKEN`. Audio is recorded to a temporary
file and deleted after transcription.

## Modes and models

All 11 APK/IPA modes are available:

```text
fast, deep, research, companion, coder, ultra, mini,
github, predict, protein, builder
```

`research` is the default in the interactive shell. Image models are `flux`,
`turbo`, and `kontext`.

`voidai models [--json]` prints the same catalog used by the desktop client.

## Limits

- Streaming is not implemented; replies arrive as complete turns.
- Image generation and vision require the Worker.
- Voice input needs a recorder (`arecord`, `sox rec`, or `ffmpeg`) and the
  local Whisper service.
- Hybrid TLS is transport confidentiality. The CLI offers optional ML-DSA-65
  and ML-KEM-768 tooling with `voidai[pqc]`; it makes no quantum-proof claim.

## Tests

```sh
python3 -m unittest tests.test_bot_cli -v
python3 -m unittest discover -s tests
```


## PHB smoke check

```sh
voidai brain --worker-url "$VOIDAI_WORKER_URL" --gate-key "$VOIDAI_WORKER_KEY" --json
voidai vortex --seed smoke-phb --steps 24 --attempts 4 --worker-url "$VOIDAI_WORKER_URL" --gate-key "$VOIDAI_WORKER_KEY" --json
```

A healthy Worker returns six PHB layers, a resonance signal, a topology map,
and a Vortex packet with `portal`, `veil`, and `energy`. The Python BOT uses the
same route through `VoidBot.ask()` and its SDK client.
