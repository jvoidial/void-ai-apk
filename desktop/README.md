# VOIDAI Desktop

A native Windows, Linux, and macOS tray client for the same VOIDAI Worker, SDK,
and PHB modes used by the Android and iOS apps. It does not replace or modify
the APK or IPA builds.

## Features

- Lives in the system tray and stays out of the taskbar until summoned.
- Global hotkey (`Ctrl+Shift+Space`, or `Cmd+Shift+Space` on macOS) opens a compact chat window.
- All eleven PHB modes are available in the mode selector.
- `BOT` toggles VOIDAI live research mode with source output.
- `GROK` toggles a direct xAI Grok bot using an optional `XAI_API_KEY`.
- Reuses `~/.config/voidai/config.json`; credentials stay in the existing
  `0600` config and are never bundled into the executable.
- Works with the Cloudflare Worker or an OpenAI-compatible endpoint through the
  same `VoidAIClient` transport.
- Cursor and window placement stay on the active monitor, including monitors
  left of or above the primary display.

## Install from source

Linux needs Tk and the X11 libraries used by the tray and hotkey libraries:

```sh
sudo apt install python3-tk libx11-6 libxext6 libxrender1 libxtst6
python3 -m pip install -e '.[desktop]'
voidai auth login --worker-url https://your-worker.workers.dev --gate-key "$VOIDAI_WORKER_KEY"
voidai-desktop --show
```

Windows uses the Tk runtime included with the official Python installer:

```powershell
py -m pip install -e ".[desktop]"
voidai auth login --worker-url https://your-worker.workers.dev --gate-key $env:VOIDAI_WORKER_KEY
voidai-desktop --show
```

macOS uses the system Tk plus PyObjC for the menu bar and global hotkey:

```sh
python3 -m pip install -e '.[desktop]'
voidai auth login --worker-url https://your-worker.workers.dev --gate-key "$VOIDAI_WORKER_KEY"
voidai-desktop --show
```

The tray/menu-bar icon is the normal launch path. `--show` opens the window immediately,
`--no-tray` disables the tray, and `--check` prints a JSON diagnostic without
opening a window.

## Global hotkey

The default is `Ctrl+Shift+Space` on Windows/Linux and `Cmd+Shift+Space` on
macOS. Settings accepts human notation such as `Ctrl+Alt+V` or pynput notation
such as `<ctrl>+<alt>+v`. Some Wayland sessions block global listeners; the tray
menu and `--show` still work there. macOS may ask for Accessibility and Input
Monitoring permission before the global hotkey works.

## Settings

The gear opens Worker URL, gate key, Supabase access token, model, Grok API key,
Grok model, hotkey, bot mode, and always-on-top controls. Blank secret fields
keep the saved value. `CLEAR CREDENTIALS` removes the stored URL and tokens.

The Grok bot is optional and direct: it uses `https://api.x.ai/v1` with the
`XAI_API_KEY` saved in Settings, or the `XAI_API_KEY` environment variable. It
does not change the Worker, Supabase, or Cloudflare configuration. Model default
is `grok-4`; set `grok_model` or `VOIDAI_GROK_MODEL` to override it.

## Build a standalone executable

```sh
python3 -m pip install -e '.[desktop,desktop-build]'
xvfb-run -a python3 scripts/build_desktop.py --archive
```

Outputs:

- `desktop/dist/VOIDAI-Desktop` on Linux
- `desktop/dist/VOIDAI-Desktop.exe` on Windows
- `desktop/dist/VOIDAI-Desktop.app` on macOS
- Portable archive and `.sha256` sidecar with `--archive`

The GitHub `desktop.yml` workflow builds Linux, Windows, and macOS Intel. The
Intel build also runs on Apple Silicon through Rosetta. Release publishing
uploads the same archives to the release without touching the APK/IPA assets.
macOS builds are ad-hoc signed, not notarized. If Gatekeeper blocks the first launch, right-click the app and choose
Open, or run:

```sh
xattr -dr com.apple.quarantine VOIDAI-Desktop.app
```

## Security notes

- No provider key is embedded. The app uses the Worker gate, optional Supabase
  user token, and optional Grok key from the existing `0600` config.
- The desktop app does not add camera, microphone, or file-system capture.
- The app does not implement post-quantum cryptography. Do not add home-grown
  Kyber/Dilithium code; see `docs/PQC.md` for the vetted-library path.
