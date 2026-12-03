# VOIDAI Desktop

A native Windows/Linux tray client for the same VOIDAI Worker, SDK, and PHB
modes used by the Android and iOS apps. It does not replace or modify the APK
or IPA builds.

## Features

- Lives in the system tray and stays out of the taskbar until summoned.
- Global hotkey, default `Ctrl+Shift+Space`, opens a compact chat window.
- All eleven PHB modes are available in the mode selector.
- `BOT` toggles live research mode with source output.
- Reuses `~/.config/voidai/config.json`; credentials stay in the existing
  `0600` config and are never bundled into the executable.
- Works with the Cloudflare Worker or an OpenAI-compatible endpoint through the
  same `VoidAIClient` transport.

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

The tray icon is the normal launch path. `--show` opens the window immediately,
`--no-tray` disables the tray, and `--check` prints a JSON diagnostic without
opening a window.

## Global hotkey

The default is `Ctrl+Shift+Space`. Settings accepts human notation such as
`Ctrl+Alt+V` or pynput notation such as `<ctrl>+<alt>+v`. Some Wayland sessions
block global listeners; the tray menu and `--show` still work there.

## Settings

The gear opens Worker URL, gate key, Supabase access token, model, hotkey, bot
mode, and always-on-top controls. Blank secret fields keep the saved value.
`CLEAR CREDENTIALS` removes the stored URL and tokens.

## Build a standalone executable

```sh
python3 -m pip install -e '.[desktop,desktop-build]'
xvfb-run -a python3 scripts/build_desktop.py --archive
```

Outputs:

- `desktop/dist/VOIDAI-Desktop` on Linux
- `desktop/dist/VOIDAI-Desktop.exe` on Windows
- Portable archive and `.sha256` sidecar with `--archive`

The GitHub `desktop.yml` workflow builds both platforms. Release publishing
uploads the same archives to the release without touching the APK/IPA assets.

## Security notes

- No provider key is embedded. The app uses the Worker gate and optional
  Supabase user token from the existing config.
- The desktop app does not add camera, microphone, or file-system capture.
- The app does not implement post-quantum cryptography. Do not add home-grown
  Kyber/Dilithium code; see `docs/PQC.md` for the vetted-library path.
