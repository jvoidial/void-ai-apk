# VOIDAI Desktop

A native Windows, Linux, and macOS tray client for the same VOIDAI Worker, SDK,
and PHB modes used by the Android and iOS apps. It does not replace or modify
the APK or IPA builds.

The standalone **VOIDAI BOT Desktop** package uses the same code and settings,
starts with BOT mode enabled, and is built as `VOIDAI-BOT-Desktop-*`.

## Features

- Lives in the system tray and stays out of the taskbar until summoned.
- Global hotkey (`Ctrl+Shift+Space`, or `Cmd+Shift+Space` on macOS) opens a
  compact chat window.
- All eleven PHB modes are available in the mode selector.
- `VOIDAI BOT` toggles a Grok-like conversational session and exposes all
  eleven PHB modes, matching the APK/IPA selector. Set its mode to `research`
  in Settings for live research with source output.
- Desktop BOT commands: `/image PROMPT` generates and saves an image,
  `/vision PATH [| PROMPT]` analyzes a local image, `/attach PATH` stages a
  text or image file, `/research TEXT` runs a sourced research turn,
  `/symbolic [CMD] [TEXT]` runs the unified symbolic protocol (vortex,
  geometry, classify, terms), `/speak` uses the local TTS engine, and `/copy`
  copies the last reply.
- **SIGN IN** in the header (and Settings) runs GitHub sign-in through Supabase;
  `voidai-desktop --signin` and `--signout` do the same without opening the window
  in the system browser and saves the session to the existing `0600` config, so
  memory, links, and cloud dispatch follow your account. Sign out from the same
  button.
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
voidai auth login --worker-url https://void-ai-proxy.jacoboliverrevellangel.workers.dev --gate-key "$VOIDAI_WORKER_KEY"
voidai-desktop --show
```

Windows uses the Tk runtime included with the official Python installer:

```powershell
py -m pip install -e ".[desktop]"
voidai auth login --worker-url https://void-ai-proxy.jacoboliverrevellangel.workers.dev --gate-key $env:VOIDAI_WORKER_KEY
voidai-desktop --show
```

macOS uses the system Tk plus PyObjC for the menu bar and global hotkey:

```sh
python3 -m pip install -e '.[desktop]'
voidai auth login --worker-url https://void-ai-proxy.jacoboliverrevellangel.workers.dev --gate-key "$VOIDAI_WORKER_KEY"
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

The gear opens Worker URL, gate key, Supabase access token, model, hotkey,
VOIDAI BOT mode (all eleven PHB modes), and always-on-top controls. Blank secret
fields keep the saved value. `SIGN IN WITH GITHUB` opens the browser sign-in;
the saved session refreshes itself when it expires. `CLEAR CREDENTIALS` removes
the stored URL and tokens. `VOIDAI BOT` defaults to `fast` chat; choose
`research` for sources.

The sign-in callback is `http://127.0.0.1:<port>/...` on a random loopback port.
If Supabase reports a redirect mismatch, add `http://127.0.0.1` to
Authentication -> URL Configuration -> Redirect URLs. Nothing is pasted and no
client secret is stored on disk.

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
macOS builds are ad-hoc signed, not notarized. Windows builds are unsigned, so
SmartScreen may warn on first launch.

## First launch

None of the prompts below need an Apple ID, a Microsoft account, a paid
developer program, or a notarized build. Each one appears once per download.

| System | Prompt | Fix |
|---|---|---|
| macOS | "cannot be opened because the developer cannot be verified" | Right-click `VOIDAI-Desktop.app`, Open, Open again |
| macOS | Same prompt from a terminal | `xattr -dr com.apple.quarantine VOIDAI-Desktop.app` |
| macOS on Apple Silicon | Rosetta install prompt | Click Install; the Intel build runs under translation |
| Windows | "Windows protected your PC" | More info, Run anyway |
| Linux | Permission denied after extraction | `chmod +x VOIDAI-Desktop` |

Verify the download first if you like; every archive has a `.sha256` sidecar:

```sh
sha256sum -c VOIDASI-Desktop-linux-x86_64.tar.gz.sha256
shasum -a 256 -c VOIDASI-Desktop-macos-x86_64.tar.gz.sha256
```

## Security notes

- No provider key is embedded. The app uses the Worker gate and optional
  Supabase user token from the existing `0600` config.
- The desktop app does not add camera, microphone, or file-system capture.
- The app does not implement post-quantum cryptography. Do not add home-grown
  Kyber/Dilithium code; see `docs/PQC.md` for the vetted-library path.
