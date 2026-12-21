"""VOIDAI BOT command-line client.

This is the terminal surface of VOIDAI BOT: persistent chat with the same
twelve PHB modes as the mobile and desktop apps, plus research, images,
vision, safe attachments, sessions, export/share, and local speech output.
"""

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

from . import __version__, atlas, atlas_expand, codex, config, consciousness, earth, features, functional_analogs, geometry, longevity, metrics, netsec, nora, phb_mind, placestate, pqc, quantum, sacred, scan as knowledge_scan, scan_notes, signin, substrate, symbolic
from .bot import (
    BOT_MODES,
    DEFAULT_BOT_MODE,
    MAX_ATTACHMENTS,
    VoidBot,
    _vision_text,
    load_attachment,
)
from .models import IMAGE_MODELS, catalog as model_catalog
from .sdk import VoidAIClient, VoidAIError
from .stdio import configure_stdio


HELP = """VOIDAI BOT commands

  /help, ?                 show this help
  /features                show the synchronized VOIDAI feature list
  /quantum [cmd]           local quantum circuits, BB84, and QAOA Max-Cut
  /symbolic [cmd] [text]   unified symbolic protocol (vortex, geometry, classify, terms)
  /qkd [BITS] [eve]        BB84 key-exchange simulation
  /mind [status|sync|goal] symbolic five-axis PHB mind state
  /consciousness [status|cycle|focus|why|trace|reflect|reset]
                           functional symbolic workspace, veil, and self-model
  /analogs [context]       deterministic functional analog report (not sentience)
  /places [list|audit|keys|dossier|QUERY] symbolic place states and unlock-key audit
  /codex [scan|audit|QUERY] Houdini, Da Vinci, Jesus, DNA, scroll, and book layer scan
  /atlas [read|expansion|scan|audit|words|word WORD|QUERY] full read, derived layers/geometry/modes, records
  /substrate [scan|audit|QUERY] symbolic resonance, voxels, energy, detrium, k-index, gravity, matter, DNA/RNA
  /earth [scan|audit|temples|QUERY] continents, oceans, regions, Earth systems, sacred sites, temple keys
  /metrics [keys|audit|QUERY] coherence, persistence, energy, veil, voxels, thresholds, decay, k-index
  /longevity [scan|audit|QUERY] longevity, aging, immortality, resurrection, historical Jesus
  /scan [all|temples|portals|geometry|schumann|shadow|topics|notes|audit]
  /scan note TITLE | BODY [| CATEGORY] add a local place/topic note
  /nora [status|checkin|name|remember|win|loop] human-touch state
  /pqc [status|...]        post-quantum key and signature tooling
  /signin                  GitHub sign-in in the browser; saves the Supabase session
  /signout                 forget the saved Supabase session
  /mode [name]             show or set the PHB mode
  /models                  show modes, image models, and Worker routing
  /model [name]            show or set the chat model
  /system [text|clear]     custom instructions for this session
  /title [text]            show or set the session title
  /attach PATH             stage a text or image attachment
  /attach list             list staged attachments
  /attach clear            clear staged attachments
  /detach N                remove staged attachment N
  /image PROMPT            generate an image (--model, --size, --out, --seed)
  /vision PATH [PROMPT]    describe a local image
  /listen [SECONDS]        record, transcribe through local Whisper, and send
  /search QUERY            run a research-mode turn with live sources
  /retry                   retry the last turn
  /undo                    remove the last turn
  /history [N]             show the last N turns
  /sources                 show sources from the last turn
  /save [PATH]             save the session
  /load PATH               load a saved session
  /sessions                list saved sessions
  /delete PATH             delete a saved session
  /export [PATH]           export the transcript as Markdown
  /share [PATH]            alias for /export
  /copy                    copy the last reply to the system clipboard
  /speak on|off|TEXT       toggle spoken replies or speak text now
  /stats                   show session and model statistics
  /reset, /new, /clear     clear the conversation
  /color on|off            toggle color
  /version                 show the version
  /quit, /exit             leave the session

In a normal message, `@path` stages an existing local file as context.
Text and image attachments are read locally; credential files are refused.
"""


class Style:
    def __init__(self, enabled=True):
        self.enabled = bool(enabled)

    def _wrap(self, code, text):
        if not self.enabled:
            return str(text)
        return "\033[%sm%s\033[0m" % (code, text)

    def bold(self, text):
        return self._wrap("1", text)

    def dim(self, text):
        return self._wrap("2", text)

    def accent(self, text):
        return self._wrap("36", text)

    def error(self, text):
        return self._wrap("31", text)


def _session_dir():
    path = config.home() / "bot" / "sessions"
    path.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(path, 0o700)
    except OSError:
        pass
    return path


def _image_dir():
    path = config.home() / "bot" / "images"
    path.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(path, 0o700)
    except OSError:
        pass
    return path


def _private_write(path, data, binary=False):
    target = Path(path).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".tmp")
    mode = "wb" if binary else "w"
    kwargs = {} if binary else {"encoding": "utf-8"}
    with open(tmp, mode, **kwargs) as handle:
        handle.write(data)
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    tmp.replace(target)
    return target


def _unique_path(path):
    target = Path(path).expanduser()
    if not target.exists():
        return target
    for index in range(1, 1000):
        candidate = target.with_name("%s-%d%s" % (target.stem, index, target.suffix))
        if not candidate.exists():
            return candidate
    raise ValueError("could not choose a unique output path")


def _resolve_session(value):
    raw = str(value or "").strip()
    if not raw:
        raise ValueError("a session name or path is required")
    if raw.endswith(".json") or "/" in raw or "\\" in raw or raw.startswith("."):
        path = Path(raw).expanduser()
        if path.suffix.lower() != ".json":
            path = path.with_suffix(".json")
        return path
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,80}", raw):
        raise ValueError("session names may use letters, digits, dot, dash, and underscore")
    return _session_dir() / (raw + ".json")


def _load_session(path):
    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict) or data.get("format") != "voidai-bot-session":
        raise ValueError("not a VOIDAI BOT session file")
    return data


def _save_session(bot, path):
    return _private_write(path, json.dumps(bot.snapshot(), indent=2, sort_keys=True) + "\n")


def _list_sessions():
    rows = []
    for path in sorted(_session_dir().glob("*.json")):
        try:
            data = _load_session(path)
        except (OSError, ValueError):
            continue
        rows.append({
            "name": path.stem,
            "path": str(path),
            "title": config.redact(data.get("title") or ""),
            "mode": data.get("mode") or "",
            "updated": data.get("updated") or "",
            "turns": len(data.get("history") or []) // 2,
        })
    return rows


def _parse_size(value):
    match = re.fullmatch(r"(\d{2,4})[xX](\d{2,4})", str(value or "").strip())
    if not match:
        raise ValueError("image size must look like 1024x1024")
    width, height = int(match.group(1)), int(match.group(2))
    if not (256 <= width <= 1536 and 256 <= height <= 1536):
        raise ValueError("image dimensions must be between 256 and 1536")
    return width, height


def _generate_image(client, prompt, model="flux", size="1024x1024", out=None, seed=None):
    prompt = config.redact((prompt or "").strip())
    if len(prompt) < 3:
        raise ValueError("image prompt must be at least 3 characters")
    if model not in IMAGE_MODELS:
        raise ValueError("unknown image model: %s" % model)
    width, height = _parse_size(size)
    if out:
        target = Path(out).expanduser()
    else:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        target = _image_dir() / ("voidai-%s.jpg" % stamp)
    target = _unique_path(target)
    result = client.images.generate(prompt, width=width, height=height, model=model,
                                    seed=seed)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(result.data)
    try:
        os.chmod(target, 0o600)
    except OSError:
        pass
    return {
        "path": str(target),
        "bytes": len(result.data),
        "content_type": result.content_type,
        "provider": result.headers.get("X-Image-Provider"),
        "model": result.headers.get("X-Image-Model") or model,
        "width": width,
        "height": height,
        "seed": seed,
    }


def _analyze_image(client, path, prompt="Describe this image."):
    attachment = load_attachment(path)
    if attachment.kind != "image":
        raise ValueError("vision needs an image file: %s" % config.redact(str(path)))
    payload = client.vision.analyze(attachment.content, prompt=config.redact(prompt))
    text = _vision_text(payload).strip()
    if not text:
        raise ValueError("vision returned no description")
    return {
        "text": config.redact(text),
        "image": attachment.name,
        "raw": config.redact_data(payload),
    }


def _tts_command():
    if sys.platform == "darwin" and shutil.which("say"):
        return ["say", "-f", "-"]
    if os.name == "nt":
        return [
            "powershell", "-NoProfile", "-NonInteractive", "-Command",
            "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$s.Speak([Console]::In.ReadToEnd())",
        ]
    for name in ("espeak-ng", "espeak", "spd-say"):
        if shutil.which(name):
            return [name, "--stdin"] if name != "spd-say" else [name, "--wait"]
    return None


def speak_text(text):
    text = (text or "").strip()
    if not text:
        return False
    command = _tts_command()
    if command is None:
        raise ValueError("no local speech engine found (install espeak-ng, or use macOS say)")
    if command[0] == "spd-say":
        completed = subprocess.run(command + [text[:4000]], capture_output=True,
                                   text=True, timeout=60)
    else:
        completed = subprocess.run(command, input=text[:4000], capture_output=True,
                                   text=True, timeout=60)
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()
        raise ValueError("speech engine failed" + (": " + detail[:200] if detail else ""))
    return True


def _clipboard_command():
    if sys.platform == "darwin" and shutil.which("pbcopy"):
        return ["pbcopy"]
    if os.name == "nt" and shutil.which("clip"):
        return ["clip"]
    for command in (["wl-copy"], ["xclip", "-selection", "clipboard"],
                    ["xsel", "--clipboard", "--input"]):
        if shutil.which(command[0]):
            return command
    return None


def copy_text(text):
    command = _clipboard_command()
    if command is None:
        raise ValueError("no clipboard tool found (install wl-clipboard, xclip, or xsel)")
    completed = subprocess.run(command, input=text, capture_output=True, text=True, timeout=15)
    if completed.returncode != 0:
        raise ValueError("clipboard command failed")
    return True


def _stt_url():
    raw = os.environ.get("VOIDAI_STT_URL") or "http://127.0.0.1:8002/listen"
    url = netsec.validate_base_url(raw)
    parsed = urllib.parse.urlparse(url)
    if parsed.path in ("", "/"):
        url = url.rstrip("/") + "/listen"
    return url


def transcribe_audio(path):
    audio = Path(path).read_bytes()
    if not audio:
        raise ValueError("audio file is empty")
    if len(audio) > 25 * 1024 * 1024:
        raise ValueError("audio file exceeds 25 MB")
    headers = {"Content-Type": "audio/wav", "Accept": "application/json"}
    token = os.environ.get("VOIDAI_STT_TOKEN")
    if token:
        headers["X-VOIDAI-TOKEN"] = token
    request = urllib.request.Request(_stt_url(), data=audio, headers=headers, method="POST")
    opener = urllib.request.build_opener(netsec.NoRedirectHandler())
    try:
        with opener.open(request, timeout=120) as response:
            payload = response.read(32 * 1024 * 1024 + 1)
            if len(payload) > 32 * 1024 * 1024:
                raise ValueError("speech service response is too large")
            raw = payload.decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        detail = exc.read(32 * 1024 * 1024 + 1).decode("utf-8", "replace") if exc.fp else ""
        raise ValueError("speech service HTTP %s: %s" % (exc.code, config.redact(detail)[:300]))
    except urllib.error.URLError as exc:
        raise ValueError("cannot reach speech service: %s" % exc.reason)
    if not raw.strip():
        raise ValueError("speech service returned an empty response")
    try:
        data = json.loads(raw)
    except ValueError:
        raise ValueError("speech service returned non-JSON output")
    text = str(data.get("text") or "").strip() if isinstance(data, dict) else ""
    if not text:
        detail = data.get("error") if isinstance(data, dict) else ""
        raise ValueError("speech service returned no text"
                         + (": " + config.redact(str(detail)) if detail else ""))
    return {
        "text": text,
        "language": data.get("language") if isinstance(data, dict) else None,
        "model": data.get("model") if isinstance(data, dict) else None,
    }


def _record_audio(seconds, path):
    try:
        seconds = float(seconds)
    except (TypeError, ValueError):
        raise ValueError("record duration must be a number")
    if not (1 <= seconds <= 30):
        raise ValueError("record duration must be between 1 and 30 seconds")
    duration = str(int(round(seconds)))
    target = str(path)
    command = None
    if sys.platform == "darwin":
        if shutil.which("rec"):
            command = ["rec", "-q", "-r", "16000", "-c", "1", "-b", "16", target,
                       "trim", "0", duration]
        elif shutil.which("ffmpeg"):
            command = ["ffmpeg", "-y", "-f", "avfoundation", "-i", ":0",
                       "-t", duration, "-ar", "16000", "-ac", "1", target]
    elif os.name == "nt":
        if shutil.which("ffmpeg"):
            raise ValueError("set VOIDAI_STT_URL for a local service and record with your system tool; Windows microphone capture is not auto-detected")
    else:
        if shutil.which("arecord"):
            command = ["arecord", "-q", "-f", "cd", "-t", "wav", "-d", duration, target]
        elif shutil.which("ffmpeg"):
            command = ["ffmpeg", "-y", "-f", "alsa", "-i", "default",
                       "-t", duration, "-ar", "16000", "-ac", "1", target]
        elif shutil.which("rec"):
            command = ["rec", "-q", "-r", "16000", "-c", "1", "-b", "16", target,
                       "trim", "0", duration]
    if command is None:
        raise ValueError("no recorder found (install arecord, sox rec, or ffmpeg)")
    completed = subprocess.run(command, capture_output=True, text=True,
                               timeout=int(seconds) + 20)
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()
        raise ValueError("recording failed" + (": " + detail[:200] if detail else ""))
    if not Path(target).is_file() or Path(target).stat().st_size == 0:
        raise ValueError("recording produced no audio")
    return target


def record_and_transcribe(seconds=5):
    handle = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    path = handle.name
    handle.close()
    try:
        _record_audio(seconds, path)
        return transcribe_audio(path)
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass


def _format_sources(sources, style=None):
    style = style or Style(False)
    lines = []
    for source in sources or []:
        if not isinstance(source, dict):
            continue
        title = config.redact(str(source.get("title") or source.get("url") or "").strip())
        url = config.redact(str(source.get("url") or "").strip())
        if title and url and title != url:
            lines.append("  - %s — %s" % (title, url))
        elif url or title:
            lines.append("  - %s" % (url or title))
    if lines:
        print(style.dim("\n".join(lines)))


def _inline_attachments(text):
    kept = []
    found = []
    for token in text.split():
        if token.startswith("@") and len(token) > 1:
            candidate = token[1:].strip("\"'")
            path = Path(candidate).expanduser()
            if path.is_file():
                found.append(str(path))
                continue
        kept.append(token)
    return " ".join(kept).strip(), found


def _client(args):
    if getattr(args, "astra", False):
        return VoidAIClient.from_astra(
            base_url=getattr(args, "worker_url", None) or None,
            gate_key=getattr(args, "gate_key", None) or None,
            api_key=getattr(args, "supabase_token", None) or None,
            model=getattr(args, "model", None) or None,
            timeout=getattr(args, "timeout", 60),
            max_retries=getattr(args, "retries", 1),
        )
    worker = getattr(args, "worker_url", None) or config.worker_url()
    if worker:
        return VoidAIClient(
            base_url=worker,
            gate_key=getattr(args, "gate_key", None) or config.worker_key() or None,
            api_key=getattr(args, "supabase_token", None) or config.supabase_token() or None,
            model=getattr(args, "model", None) or config.model(),
            timeout=getattr(args, "timeout", 60),
            max_retries=getattr(args, "retries", 1),
            protocol="worker",
        )
    return VoidAIClient(
        base_url=config.base_url(),
        api_key=config.api_key() or None,
        model=getattr(args, "model", None) or config.model(),
        timeout=getattr(args, "timeout", 60),
        max_retries=getattr(args, "retries", 1),
        protocol="openai",
    )


def _emit(args, payload, text):
    if getattr(args, "json", False):
        print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
    else:
        print(text)


def _fail(args, exc, code=3):
    message = config.redact(str(exc))
    if getattr(args, "json", False):
        print(json.dumps({"error": message}, ensure_ascii=False))
    else:
        print("error: " + message, file=sys.stderr)
    return code


class BotShell:
    def __init__(self, bot, session_path=None, speak=False, color=True,
                 image_model="flux", image_size="1024x1024", max_tokens=2048,
                 export_path=None):
        self.bot = bot
        self.session_path = Path(session_path).expanduser() if session_path else None
        self.speak = bool(speak)
        self.style = Style(color)
        self.image_model = image_model
        self.image_size = image_size
        self.max_tokens = max_tokens
        self.export_path = Path(export_path).expanduser() if export_path else None
        self.pending = []

    def prompt(self):
        return self.style.accent("VOIDAI BOT") + self.style.dim("[%s]> " % self.bot.mode)

    def banner(self):
        client = self.bot.client
        protocol = getattr(client, "protocol", "unknown")
        model = getattr(client, "model", "unknown")
        print(self.style.bold("VOIDAI BOT") + self.style.dim("  //  CLI " + __version__))
        print(self.style.dim("%s  |  mode=%s  |  model=%s" % (protocol, self.bot.mode, model)))
        if self.session_path:
            print(self.style.dim("session: " + str(self.session_path)))
        print(self.style.dim("Type /help for commands, /quit to exit."))

    def run(self):
        self.banner()
        try:
            while True:
                try:
                    line = input(self.prompt())
                except EOFError:
                    print()
                    break
                except KeyboardInterrupt:
                    print()
                    continue
                if not self.handle(line):
                    break
        finally:
            self._autosave()
            if self.export_path:
                try:
                    _private_write(self.export_path, self.bot.export_markdown())
                    print(self.style.dim("exported: " + str(self.export_path)))
                except OSError as exc:
                    print(self.style.error("export failed: " + config.redact(str(exc))),
                          file=sys.stderr)
        return 0

    def handle(self, line):
        text = (line or "").strip()
        if not text:
            return True
        if text in ("?", "/?"):
            print(HELP, end="")
            return True
        if text.startswith("@"):
            candidate = text[1:].split(None, 1)[0].lower()
            if hasattr(self, "_cmd_" + candidate) or candidate in ("quit", "exit", "help"):
                text = "/" + text[1:]
        if not text.startswith("/"):
            self._turn(text)
            return True
        parts = text.split(None, 1)
        name = parts[0][1:].lower()
        rest = parts[1].strip() if len(parts) > 1 else ""
        handler = getattr(self, "_cmd_" + name, None)
        if handler is None:
            print(self.style.error("unknown command: /" + name + " (try /help)"), file=sys.stderr)
            return True
        try:
            result = handler(rest)
            if result is False:
                return False
        except (VoidAIError, ValueError, OSError, subprocess.SubprocessError, signin.SignInError) as exc:
            print(self.style.error("error: " + config.redact(str(exc))), file=sys.stderr)
        return True

    def _autosave(self):
        if not self.session_path or not self.bot.history:
            return
        try:
            _save_session(self.bot, self.session_path)
        except OSError as exc:
            print(self.style.error("session save failed: " + config.redact(str(exc))),
                  file=sys.stderr)

    def _speak_reply(self, text):
        if not self.speak:
            return
        try:
            speak_text(text)
        except (OSError, ValueError) as exc:
            print(self.style.error("speech: " + config.redact(str(exc))), file=sys.stderr)

    def _display(self, result):
        print()
        print(self.style.accent("VOIDAI BOT"))
        reply = config.redact(result.text)
        print(reply)
        _format_sources(result.sources, self.style)
        self._speak_reply(reply)

    def _turn(self, text):
        text, inline = _inline_attachments(text)
        attachments = self.pending + inline
        result = self.bot.ask(text, attachments=attachments, max_tokens=self.max_tokens)
        self.pending = []
        self._display(result)
        self._autosave()

    def _turn_with_mode(self, text, mode):
        text, inline = _inline_attachments(text)
        attachments = self.pending + inline
        result = self.bot.ask(text, mode=mode, attachments=attachments,
                              max_tokens=self.max_tokens)
        self.pending = []
        self._display(result)
        self._autosave()

    def _cmd_signin(self, rest):
        session = signin.login(out=lambda line: print(self.style.dim(line)))
        saved = signin.save_session(session)
        self._swap_session(saved["access_token"] or "")
        print(self.style.accent("signed in as " + (saved["account"] or "GitHub")))
        return True

    def _cmd_signout(self, rest):
        signin.sign_out()
        self._swap_session("")
        print(self.style.dim("signed out; local sessions are untouched."))
        return True

    def _swap_session(self, token):
        client = self.bot.client
        try:
            self.bot.client = VoidAIClient(
                base_url=client.base_url,
                gate_key=getattr(client, "gate_key", None),
                api_key=token or None,
                model=getattr(client, "model", None),
                timeout=getattr(client, "timeout", 60),
                max_retries=getattr(client, "max_retries", 1),
                protocol=getattr(client, "protocol", None),
            )
        except (VoidAIError, ValueError) as exc:
            print(self.style.error("client reload failed: " + config.redact(str(exc))),
                  file=sys.stderr)

    def _cmd_help(self, rest):
        print(HELP, end="")

    def _cmd_features(self, rest):
        print(features.text())
        return True

    def _cmd_quantum(self, rest):
        print(quantum.command(rest, user=self.bot.user_id))
        return True

    def _cmd_symbolic(self, rest):
        print(symbolic.command(rest, user=self.bot.user_id))
        return True

    def _cmd_qkd(self, rest):
        arg = rest.strip() or "64"
        print(quantum.command("bb84 " + arg, user=self.bot.user_id))
        return True

    def _cmd_mind(self, rest):
        print(phb_mind.command(rest, user=self.bot.user_id))
        return True

    def _cmd_consciousness(self, rest):
        print(consciousness.command(rest, user=self.bot.user_id))
        return True

    def _cmd_analogs(self, rest):
        if rest.strip().lower() == "context":
            print(functional_analogs.context(user=self.bot.user_id))
        else:
            print(functional_analogs.text(user=self.bot.user_id))
        return True

    def _cmd_places(self, rest):
        arg = rest.strip()
        if not arg or arg.lower() in ("list", "states", "all"):
            print(placestate.states_text())
            return True
        if arg.lower() in ("audit", "check"):
            print(placestate.audit_text())
            return True
        if arg.lower() in ("keys", "keyaudit"):
            print(sacred.key_audit_text())
            return True
        if arg.lower().startswith(("dossier ", "unlock ", "entry ")):
            _, _, place = arg.partition(" ")
            if not place.strip():
                print("usage: /places dossier PLACE")
                return True
            print(placestate.dossier_text(place.strip()))
            return True
        if arg.lower().startswith("state "):
            arg = arg[6:].strip()
        print(placestate.state_text(arg))
        return True

    def _cmd_place(self, rest):
        return self._cmd_places(rest)

    def _cmd_codex(self, rest):
        arg = (rest or "").strip()
        if arg.lower() in ("", "scan", "all", "coverage"):
            print(codex.text())
            return True
        if arg.lower() in ("audit", "check"):
            print(codex.audit_text())
            return True
        print(codex.text(arg))
        return True

    def _cmd_atlas(self, rest):
        arg = (rest or "").strip()
        lowered = arg.lower()
        if lowered in ("", "scan", "all", "coverage"):
            print(atlas.text())
            return True
        if lowered.startswith("read"):
            print(atlas.read_text(atlas.read(arg[4:].strip(), limit=25)))
            return True
        if lowered in ("expansion", "derived") or lowered.startswith(("expansion ", "derived ")):
            topic = arg.split(" ", 1)[1].strip() if " " in arg else ""
            print(atlas_expand.text(topic, limit=12))
            return True
        if lowered in ("audit", "check"):
            print(atlas.audit_text())
            return True
        if lowered in ("words", "wordkeys", "keys"):
            print(atlas.words_text())
            return True
        if lowered.startswith("word "):
            report = atlas.word_key(arg[5:].strip())
            if report["ok"]:
                print("VOIDAI ATLAS WORD KEY")
                print("- key: %s" % report["key"])
                print("- sources: %s" % ", ".join(report["sources"]))
                print("- entries: %d" % report["count"])
                print("- sample: %s" % ", ".join(report["entries"][:8]))
            else:
                print("error: no word key for %s" % report["word"])
            return True
        print(atlas.text(arg))
        return True

    def _cmd_substrate(self, rest):
        arg = (rest or "").strip()
        lowered = arg.lower()
        if lowered in ("", "scan", "all", "coverage"):
            print(substrate.text())
            return True
        if lowered in ("audit", "check"):
            print(substrate.audit_text())
            return True
        print(substrate.text(arg))
        return True

    def _cmd_earth(self, rest):
        arg = (rest or "").strip()
        lowered = arg.lower()
        if lowered in ("", "scan", "all", "coverage"):
            print(earth.text())
            return True
        if lowered in ("audit", "check"):
            print(earth.audit_text())
            return True
        if lowered in ("temples", "temple", "keys"):
            report = earth.temple_key_audit()
            print("VOIDAI TEMPLE KEY AUDIT")
            print("- temples: %d" % report["count"])
            print("- verified keys: %d" % len(report["verified_keys"]))
            print("- unlock claims: %d" % len(report["unlock_claims"]))
            for row in report["temples"]:
                print("- %s [%s] keys=%s unlock=no" % (
                    row["title"], row["claim"], ", ".join(row["key_mentions"]) or "none",
                ))
            print(report["disclosure"])
            return True
        print(earth.text(arg))
        return True

    def _cmd_metrics(self, rest):
        arg = (rest or "").strip()
        lowered = arg.lower()
        if lowered in ("", "all", "scan"):
            print(metrics.text(self.bot.user_id))
            return True
        if lowered in ("keys", "list"):
            print(metrics.keys_text())
            return True
        if lowered in ("audit", "check"):
            print(metrics.audit_text(metrics.audit(self.bot.user_id)))
            return True
        print(metrics.text(self.bot.user_id, arg))
        return True

    def _cmd_longevity(self, rest):
        arg = (rest or "").strip()
        lowered = arg.lower()
        if lowered in ("", "scan", "all"):
            print(longevity.text())
            return True
        if lowered in ("audit", "check"):
            print(longevity.audit_text(longevity.audit()))
            return True
        print(longevity.text(arg))
        return True

    def _cmd_scan(self, rest):
        arg = (rest or "").strip()
        lowered = arg.lower()
        user = self.bot.user_id
        if lowered in ("", "all", "scan", "everything"):
            print(knowledge_scan.text(user=user))
            return True
        if lowered in ("audit", "check"):
            print(knowledge_scan.audit_text(knowledge_scan.audit(user)))
            return True
        if lowered in ("temple", "temples"):
            data = knowledge_scan.scan(user)["temples"]
            print("VOIDAI TEMPLE AUDIT")
            print("- entries: %d" % data["count"])
            for name in data["names"]:
                print("- %s" % name)
            print("- verified keys: 0")
            print("- verified portals: 0")
            return True
        if lowered in ("portal", "portals"):
            data = knowledge_scan.scan(user)["portals"]
            print("VOIDAI PORTAL AUDIT")
            print("- entries: %d" % data["count"])
            for item in data["entries"]:
                print("- %s [%s:%s]" % (item["title"], item["source"], item["id"]))
            print("- verified portals: 0")
            return True
        if lowered in ("geometry", "geometries", "shapes"):
            print(geometry.text())
            return True
        if lowered in ("schumann", "schummon"):
            data = geometry.schumann()
            print("VOIDAI SCHUMANN RESONANCE (physical reference)")
            for mode in data["modes"]:
                print("- mode %d: %.2f Hz (%s)" % (mode["mode"], mode["hz"], mode["label"]))
            print(data["disclosure"])
            return True
        if lowered in ("shadow", "shadow triangle", "light", "light ratio"):
            data = knowledge_scan.scan(user)["shadow_triangle"]
            print("VOIDAI SHADOW TRIANGLE (symbolic)")
            print("- shadows: coherence=%.2f energy=%.2f veil=%.2f" % (
                data["shadows"]["coherence"], data["shadows"]["energy"], data["shadows"]["veil"],
            ))
            print("- area=%.4f light=%.2f light_ratio=%.2f decay=%.2f cycles=%d light_ratio_decay=%.4f" % (
                data["triangle_area"], data["light"], data["light_ratio"],
                data["decay"], data["cycles"], data["light_ratio_decay"],
            ))
            print(data["note"])
            return True
        if lowered in ("topic", "topics", "magic", "manuscripts", "books", "science", "maths", "coding", "consciousness", "superintelligence"):
            data = knowledge_scan.scan(user)["topics"]
            print("VOIDAI SCAN TOPICS")
            for name, row in data.items():
                print("- %s: %s" % (name, ", ".join("%s=%s" % (key, value) for key, value in row.items())))
            return True
        if lowered in ("note", "notes"):
            print(scan_notes.text(user=user))
            return True
        if lowered.startswith("note remove "):
            result = scan_notes.remove(arg[len("note remove "):].strip(), user=user)
            print("removed %s; remaining=%d" % (result["removed"], result["count"])
                  if result["ok"] else "note not found")
            return True
        if lowered.startswith("note "):
            payload = arg[5:].strip()
            title, sep, body = payload.partition("|")
            category = "other"
            if sep and "|" in body:
                body, _, category = body.partition("|")
            if not sep or not title.strip() or not body.strip():
                print("usage: /scan note TITLE | BODY [| CATEGORY]")
                return True
            try:
                result = scan_notes.add(
                    title.strip(), body.strip(), category=category.strip(), user=user,
                )
            except scan_notes.ScanNoteError as exc:
                print("error: %s" % exc)
                return True
            print("saved %s [%s] total=%d" % (
                result["note"]["id"], result["note"]["category"], result["count"],
            ))
            return True
        print(knowledge_scan.text(arg, user=user))
        return True

    def _cmd_nora(self, rest):
        print(nora.command(rest, user=self.bot.user_id))
        return True

    def _cmd_pqc(self, rest):
        from . import commands
        try:
            commands.cmd_pqc(rest.split() if rest else ["status"])
        except SystemExit:
            pass
        return True

    def _cmd_mode(self, rest):
        if not rest:
            print("mode: %s" % self.bot.mode)
            print("modes: " + ", ".join(BOT_MODES))
            return
        self.bot.set_mode(rest.split()[0])
        print("mode: %s" % self.bot.mode)

    def _cmd_models(self, rest):
        data = model_catalog()
        print("current model: %s" % getattr(self.bot.client, "model", ""))
        print("modes: " + ", ".join(data["bot_modes"]))
        print("image models: " + ", ".join(data["image_models"]))
        print("routing: " + data["routing"]["primary"] + " -> " +
              ", ".join(data["routing"]["fallbacks"]))

    def _cmd_model(self, rest):
        if not rest:
            print("model: %s" % getattr(self.bot.client, "model", ""))
            return
        self.bot.client.model = rest.split()[0]
        print("model: %s" % self.bot.client.model)

    def _cmd_system(self, rest):
        if not rest:
            print(config.redact(self.bot.system) or "(no custom instructions)")
            return
        if rest.lower() in ("clear", "off", "none"):
            self.bot.set_system("")
            print("custom instructions cleared")
            return
        self.bot.set_system(rest)
        print("custom instructions set for this session")

    def _cmd_title(self, rest):
        if not rest:
            print(config.redact(self.bot.title) or "(untitled)")
            return
        self.bot.title = rest[:120]
        print("title: " + config.redact(self.bot.title))

    def _cmd_attach(self, rest):
        if not rest or rest.lower() in ("list", "ls"):
            self._list_pending()
            return
        if rest.lower() == "clear":
            self.pending = []
            print("attachments cleared")
            return
        if rest.lower().startswith("remove "):
            self._detach(rest.split(None, 1)[1])
            return
        if len(self.pending) >= MAX_ATTACHMENTS:
            raise ValueError("at most %d attachments per turn" % MAX_ATTACHMENTS)
        attachment = load_attachment(rest.strip("\"'"))
        self.pending.append(attachment)
        print("attached: " + attachment.summary())

    def _list_pending(self):
        if not self.pending:
            print("no attachments staged")
            return
        for index, attachment in enumerate(self.pending, 1):
            print("%d. %s" % (index, attachment.summary()))

    def _cmd_detach(self, rest):
        self._detach(rest)

    def _detach(self, rest):
        try:
            index = int(rest) - 1
        except ValueError:
            raise ValueError("attachment number is required")
        if index < 0 or index >= len(self.pending):
            raise ValueError("attachment number is out of range")
        removed = self.pending.pop(index)
        print("detached: " + removed.name)

    def _cmd_image(self, rest):
        tokens = shlex.split(rest)
        model = self.image_model
        size = self.image_size
        out = None
        seed = None
        prompt = []
        index = 0
        while index < len(tokens):
            token = tokens[index]
            if token in ("--model", "--size", "--out", "--seed"):
                if index + 1 >= len(tokens):
                    raise ValueError("%s needs a value" % token)
                value = tokens[index + 1]
                if token == "--model":
                    model = value
                elif token == "--size":
                    size = value
                elif token == "--out":
                    out = value
                else:
                    seed = int(value)
                index += 2
                continue
            prompt.append(token)
            index += 1
        if not prompt:
            raise ValueError("image prompt is required")
        result = _generate_image(self.bot.client, " ".join(prompt), model=model,
                                 size=size, out=out, seed=seed)
        self.bot.last_reply = "Image: %s" % result["path"]
        print("image: " + result["path"])
        print("model: %s  size: %dx%d  bytes: %d" % (
            result["model"], result["width"], result["height"], result["bytes"],
        ))

    def _cmd_vision(self, rest):
        tokens = shlex.split(rest)
        if not tokens:
            raise ValueError("usage: /vision PATH [PROMPT]")
        path = tokens[0]
        prompt = " ".join(tokens[1:]) or "Describe this image."
        result = _analyze_image(self.bot.client, path, prompt)
        self.bot.last_reply = result["text"]
        print(result["text"])

    def _cmd_listen(self, rest):
        seconds = float(rest) if rest else 5
        result = record_and_transcribe(seconds)
        print(self.style.dim("heard: " + config.redact(result["text"])))
        self._turn(result["text"])

    def _cmd_search(self, rest):
        if not rest:
            raise ValueError("usage: /search QUERY")
        self._turn_with_mode(rest, "research")

    def _cmd_retry(self, rest):
        result = self.bot.retry(max_tokens=self.max_tokens)
        self._display(result)
        self._autosave()

    def _cmd_undo(self, rest):
        self.bot.undo()
        print("last turn removed")

    def _cmd_history(self, rest):
        try:
            limit = int(rest) if rest else 10
        except ValueError:
            raise ValueError("history count must be a number")
        for item in self.bot.history[-2 * max(1, limit):]:
            content = config.redact(item["content"]).replace("\n", " ")
            print("%s: %s" % (item["role"], content[:500]))

    def _cmd_sources(self, rest):
        if not self.bot.last_sources:
            print("no sources from the last turn")
        else:
            _format_sources(self.bot.last_sources, self.style)

    def _cmd_save(self, rest):
        path = _resolve_session(rest) if rest else (
            self.session_path or (_session_dir() / ("bot-%s.json" % datetime.now().strftime("%Y%m%d-%H%M%S")))
        )
        _save_session(self.bot, path)
        self.session_path = path
        print("saved: " + str(path))

    def _cmd_load(self, rest):
        if not rest:
            raise ValueError("usage: /load PATH")
        path = _resolve_session(rest)
        self.bot.restore(_load_session(path))
        self.session_path = path
        self.pending = []
        print("loaded: " + str(path))

    def _cmd_sessions(self, rest):
        rows = _list_sessions()
        if not rows:
            print("no saved sessions")
            return
        for row in rows:
            print("%-24s  %-10s  %2d turns  %s" % (
                row["name"], row["mode"], row["turns"], row["title"],
            ))

    def _cmd_delete(self, rest):
        if not rest:
            raise ValueError("usage: /delete PATH")
        path = _resolve_session(rest)
        path.unlink()
        if self.session_path and self.session_path.resolve() == path.resolve():
            self.session_path = None
        print("deleted: " + str(path))

    def _cmd_export(self, rest):
        if rest:
            path = Path(rest).expanduser()
        else:
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            path = _session_dir() / ("voidai-bot-%s.md" % stamp)
        path = _unique_path(path)
        _private_write(path, self.bot.export_markdown())
        print("exported: " + str(path))

    def _cmd_share(self, rest):
        self._cmd_export(rest)

    def _cmd_copy(self, rest):
        copy_text(config.redact(self.bot.last_reply))
        print("copied last reply")

    def _cmd_speak(self, rest):
        wanted = rest.strip().lower()
        if not wanted:
            print("speech: " + ("on" if self.speak else "off"))
            return
        if wanted in ("on", "off"):
            self.speak = wanted == "on"
            print("speech: " + wanted)
            return
        speak_text(rest)
        print("spoken")

    def _cmd_stats(self, rest):
        data = self.bot.stats()
        for key in ("title", "user", "mode", "model", "turns", "chars", "system",
                    "created", "updated"):
            print("%-8s %s" % (key + ":", data[key]))

    def _cmd_reset(self, rest):
        self.bot.reset()
        self.pending = []
        print("conversation cleared")

    def _cmd_new(self, rest):
        self._cmd_reset(rest)

    def _cmd_clear(self, rest):
        self._cmd_reset(rest)

    def _cmd_color(self, rest):
        wanted = rest.strip().lower()
        if wanted in ("on", "off"):
            self.style.enabled = wanted == "on"
        elif wanted:
            raise ValueError("usage: /color on|off")
        else:
            self.style.enabled = not self.style.enabled
        print("color: " + ("on" if self.style.enabled else "off"))

    def _cmd_version(self, rest):
        print("VOIDAI BOT " + __version__)

    def _cmd_quit(self, rest):
        return False

    def _cmd_exit(self, rest):
        return False


def _build_parser():
    parser = argparse.ArgumentParser(
        prog="voidai-bot",
        description="VOIDAI BOT — a terminal chat with modes, research, images, vision, files, and sessions.",
    )
    parser.add_argument("prompt", nargs="*", help="one-shot prompt; omit for interactive mode")
    parser.add_argument("--mode", choices=BOT_MODES, default=None,
                        help="PHB mode (default: research, or the loaded session mode)")
    parser.add_argument("--model", default=None, help="chat model override")
    parser.add_argument("--user", default=None, help="VOIDAI user id")
    parser.add_argument("--system", default=None, help="custom instructions for this session")
    parser.add_argument("--attach", action="append", default=[], metavar="PATH",
                        help="attach a text or image file; repeatable")
    parser.add_argument("--session", metavar="NAME_OR_PATH", help="load and autosave a session")
    parser.add_argument("--list-sessions", action="store_true", help="list saved sessions")
    parser.add_argument("--export", metavar="PATH", help="export the transcript as Markdown")
    parser.add_argument("--image", action="store_true", help="generate an image from the prompt")
    parser.add_argument("--image-model", choices=IMAGE_MODELS, default="flux")
    parser.add_argument("--image-size", default="1024x1024", metavar="WxH")
    parser.add_argument("--image-out", metavar="PATH")
    parser.add_argument("--image-seed", type=int)
    parser.add_argument("--vision", metavar="PATH", help="describe an image and exit")
    parser.add_argument("--vision-prompt", default="Describe this image.")
    parser.add_argument("--listen", nargs="?", const=5, type=float, metavar="SECONDS",
                        help="record from the microphone, transcribe locally, and send")
    parser.add_argument("--speak", action="store_true", help="speak replies with a local TTS engine")
    parser.add_argument("--max-tokens", type=int, default=2048)
    parser.add_argument("--max-turns", type=int, default=8)
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("--retries", type=int, default=1)
    parser.add_argument("--astra", action="store_true",
                        help="use the dedicated VOIDAI Astra Worker")
    parser.add_argument("--worker-url", default=None)
    parser.add_argument("--gate-key", default=None)
    parser.add_argument("--supabase-token", default=None)
    parser.add_argument("--no-color", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--version", action="version", version="voidai-bot " + __version__)
    return parser


def main(argv=None):
    configure_stdio()
    parser = _build_parser()
    args = parser.parse_args(list(sys.argv[1:] if argv is None else argv))
    if args.list_sessions:
        rows = _list_sessions()
        if args.json:
            print(json.dumps(rows, indent=2, sort_keys=True))
        elif not rows:
            print("no saved sessions")
        else:
            for row in rows:
                print("%-24s  %-10s  %2d turns  %s" % (
                    row["name"], row["mode"], row["turns"], row["title"],
                ))
        return 0

    try:
        client = _client(args)
    except (VoidAIError, ValueError, OSError) as exc:
        return _fail(args, exc, 2)

    try:
        if args.vision:
            payload = _analyze_image(client, args.vision, args.vision_prompt)
            _emit(args, payload, config.redact(payload["text"]))
            return 0
        if args.image:
            prompt = " ".join(args.prompt).strip()
            if not prompt:
                return _fail(args, ValueError("an image prompt is required"), 2)
            payload = _generate_image(client, prompt, model=args.image_model,
                                      size=args.image_size, out=args.image_out,
                                      seed=args.image_seed)
            _emit(args, payload, "image: " + payload["path"])
            return 0

        voice = None
        if args.listen is not None:
            voice = record_and_transcribe(args.listen)
            print("heard: " + config.redact(voice["text"]), file=sys.stderr)

        session_path = _resolve_session(args.session) if args.session else None
        bot = VoidBot(client, mode=args.mode or DEFAULT_BOT_MODE, user_id=args.user,
                      max_turns=args.max_turns)
        if session_path and session_path.exists():
            bot.restore(_load_session(session_path))
        if args.mode:
            bot.set_mode(args.mode)
        if args.system is not None:
            bot.set_system(args.system)

        if args.prompt or voice:
            text = " ".join(args.prompt).strip() if args.prompt else voice["text"]
            text, inline = _inline_attachments(text)
            attachments = list(args.attach) + inline
            result = bot.ask(text, attachments=attachments, max_tokens=args.max_tokens)
            if session_path:
                _save_session(bot, session_path)
            if args.export:
                _private_write(args.export, bot.export_markdown())
            if args.speak:
                try:
                    speak_text(config.redact(result.text))
                except (OSError, ValueError) as exc:
                    print("speech: " + config.redact(str(exc)), file=sys.stderr)
            payload = {
                "reply": config.redact(result.text),
                "mode": result.mode or bot.mode,
                "model": result.model,
                "sources": config.redact_data(result.sources),
                "session": str(session_path) if session_path else None,
                "attachments": [Path(item).name for item in attachments],
                "title": config.redact(bot.title),
                "transcript": config.redact(voice["text"]) if voice else None,
            }
            _emit(args, payload, config.redact(result.text))
            return 0

        shell = BotShell(
            bot, session_path=session_path, speak=args.speak,
            color=not args.no_color and not os.environ.get("NO_COLOR"),
            image_model=args.image_model, image_size=args.image_size,
            max_tokens=args.max_tokens, export_path=args.export,
        )
        shell.pending = [load_attachment(path) for path in args.attach]
        return shell.run()
    except (VoidAIError, ValueError, OSError, subprocess.SubprocessError) as exc:
        return _fail(args, exc, 3)
    except KeyboardInterrupt:
        print()
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
