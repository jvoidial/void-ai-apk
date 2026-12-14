# VOIDAI Terminal

Standalone Linux, Windows, and macOS terminal builds of the same `voidai` CLI
and `voidai-bot` BOT client used by the Android, iOS, and desktop packages.

Each archive contains one executable and the shared docs:

| Archive | Executable | Purpose |
|---|---|---|
| `VOIDAI-Terminal-*` | `voidai` / `voidai.exe` | One-shot and REPL CLI |
| `VOIDAI-BOT-Terminal-*` | `voidai-bot` / `voidai-bot.exe` | BOT mode client |

The terminal binaries use the Python SDK version reported by `voidai --version`.
The release tag and the Android/iOS/desktop app version are separate.

## Run

Linux and macOS:

```sh
tar -xzf VOIDAI-Terminal-linux-x86_64.tar.gz
./voidai --version
./voidai health
./voidai symbolic describe
```

Windows PowerShell:

```powershell
Expand-Archive VOIDAI-Terminal-windows-x86_64.zip -DestinationPath .
.\voidai.exe --version
.\voidai.exe health
```

BOT mode:

```sh
./voidai-bot --version
./voidai-bot
```

## Credentials

The terminal builds use the same `~/.config/voidai/config.json` file as the
Python package. Log in with:

```sh
./voidai auth login --worker-url https://void-ai-proxy.jacoboliverrevellangel.workers.dev --gate-key "$VOIDAI_WORKER_KEY"
```

No provider key is embedded in the executable.

## Build

```sh
python3 -m pip install -e ".[desktop-build]"
python3 scripts/build_terminal.py --archive
```

Outputs are written to `terminal/dist/`. The GitHub `terminal.yml` workflow
builds Linux, Windows, and macOS Intel. The release workflow adds the same
archives to the GitHub release beside the APK, IPA, and desktop assets.
