#!/usr/bin/env python3
"""Exercise every product surface: modes, bot, terminal, SDK, ML API, VM, brains.

    PYTHONPATH=python-src python3 scripts/surfaces_check.py
    PYTHONPATH=python-src python3 scripts/surfaces_check.py --json

The ML API and the SDK are tested against a real server: a stub OpenAI-compatible
upstream answers on loopback, `voidai serve` runs on another loopback port, and the
SDK calls the server over HTTP. Nothing leaves the machine and no model weights
are needed; this proves the request path, not the model quality.

Exit code is 1 when any surface fails.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from voidai import (asi, bot, chat, chatgpt_brain, code_brain, consciousness, engine,
                    memory_mesh, metacognition, mindstate, nora, ownmodel, phb,
                    phb_mind, production, sdk, virtualize)
from voidai import brain_analyzer, brain_api


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


STUB_REPLY = "Local stub reply for the surfaces audit."


def _stub_handler() -> type[BaseHTTPRequestHandler]:
    class Stub(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            self.rfile.read(length)
            body = json.dumps({
                "id": "chatcmpl-stub",
                "object": "chat.completion",
                "created": int(time.time()),
                "model": "stub",
                "choices": [{"index": 0, "finish_reason": "stop",
                             "message": {"role": "assistant", "content": STUB_REPLY}}],
                "usage": {"prompt_tokens": 3, "completion_tokens": 8, "total_tokens": 11},
            }).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            body = json.dumps({"object": "list", "data": [
                {"id": "stub", "object": "model", "owned_by": "local"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    return Stub


def _post(url: str, payload: dict, headers: dict | None = None) -> tuple[int, Any]:
    data = json.dumps(payload).encode()
    request = urllib.request.Request(url, data=data, method="POST",
                                     headers={"Content-Type": "application/json",
                                              **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status, json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or b"{}")


def _get(url: str, headers: dict | None = None) -> tuple[int, Any]:
    request = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status, json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or b"{}")


def check_modes() -> list[dict[str, Any]]:
    rows = []
    for mode in phb.MODES:
        try:
            prompt = phb.system_prompt(mode) or ""
            chat_prompt = chat.system_prompt_for(mode) or ""
            lens = virtualize.lens(engine.step(user="audit"), mode)
            ok = bool(prompt.strip()) and bool(chat_prompt.strip()) and bool(lens)
            detail = "prompt %d chars, chat %d chars, lens %s" % (
                len(prompt), len(chat_prompt), "yes" if lens else "no")
        except Exception as error:
            ok, detail = False, "%s: %s" % (type(error).__name__, error)
        rows.append({"name": "mode:%s" % mode, "ok": ok, "detail": detail})
    return rows


def check_bot() -> list[dict[str, Any]]:
    rows = []
    port = _free_port()
    stub = ThreadingHTTPServer(("127.0.0.1", port), _stub_handler())
    threading.Thread(target=stub.serve_forever, daemon=True).start()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            try:
                client = sdk.VoidAIClient(base_url="http://127.0.0.1:%d/v1" % port,
                                          api_key="audit-key", model="stub")
                instance = bot.VoidBot(client, mode="companion", user_id="audit")
                rows.append({"name": "bot:construct", "ok": True,
                             "detail": "VoidBot over a local stub"})
            except Exception as error:
                rows.append({"name": "bot:construct", "ok": False,
                             "detail": "%s: %s" % (type(error).__name__, error)})
                return rows

            try:
                reply = instance.ask("audit ping")
                text = getattr(reply, "text", "") or str(reply)
                rows.append({"name": "bot:ask", "ok": STUB_REPLY in text,
                             "detail": "%d chars from the stub" % len(text)})
            except Exception as error:
                rows.append({"name": "bot:ask", "ok": False,
                             "detail": "%s: %s" % (type(error).__name__, error)})

            try:
                instance.set_mode("coder")
                instance.set_system("audit system prompt")
                path = Path(tmp) / "session.json"
                path.write_text(json.dumps(instance.snapshot()), encoding="utf-8")
                restored = bot.VoidBot.from_snapshot(instance.client,
                                                     json.loads(path.read_text()),
                                                     user_id="audit")
                markdown = restored.export_markdown()
                ok = restored.mode == "coder" and isinstance(markdown, str) and markdown
                rows.append({"name": "bot:session", "ok": bool(ok),
                             "detail": "snapshot, restore, export %d chars" % len(markdown or "")})
            except Exception as error:
                rows.append({"name": "bot:session", "ok": False,
                             "detail": "%s: %s" % (type(error).__name__, error)})

            try:
                attachment = bot.load_attachment(_write_text(tmp, "note.txt", "audit attachment"))
                summary = attachment.summary() if callable(attachment.summary) \
                    else str(attachment.summary)
                rows.append({"name": "bot:attach", "ok": bool(summary),
                             "detail": summary[:60]})
            except Exception as error:
                rows.append({"name": "bot:attach", "ok": False,
                             "detail": "%s: %s" % (type(error).__name__, error)})
    finally:
        stub.shutdown()
    return rows


def _write_text(folder: str, name: str, text: str) -> str:
    path = Path(folder) / name
    path.write_text(text, encoding="utf-8")
    return str(path)


def check_terminal() -> list[dict[str, Any]]:
    """The terminal client must list its modes and print every mode prompt offline."""
    rows = []
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parent.parent / "python-src"))

    def run(args: list[str], stdin: str = "") -> tuple[int, str]:
        command = [sys.executable] + (args if args[:1] == ["-m"] else ["-m", "voidai"] + args)
        result = subprocess.run(command, input=stdin,
                                text=True, capture_output=True, timeout=120, env=env,
                                cwd=tempfile.gettempdir())
        return result.returncode, result.stdout + result.stderr

    try:
        code, output = run([], "modes\nexit\n")
        rows.append({"name": "terminal:repl", "ok": code == 0 and len(output) > 40,
                     "detail": "exit %d, %d chars" % (code, len(output))})
    except Exception as error:
        rows.append({"name": "terminal:repl", "ok": False,
                     "detail": "%s: %s" % (type(error).__name__, error)})

    try:
        code, output = run(["--modes"])
        listed = [line.strip() for line in output.split() if line.strip()]
        missing = [mode for mode in phb.MODES if mode not in listed]
        rows.append({"name": "terminal:modes", "ok": code == 0 and not missing,
                     "detail": "%d modes%s" % (len(listed),
                                               "" if not missing else ", missing " + ", ".join(missing))})
    except Exception as error:
        rows.append({"name": "terminal:modes", "ok": False,
                     "detail": "%s: %s" % (type(error).__name__, error)})

    try:
        code, output = run(["-m", "voidai.bot_cli", "--help"])
        rows.append({"name": "terminal:bot-cli", "ok": code == 0 and "--mode" in output,
                     "detail": "voidai-bot --help exit %d" % code})
    except Exception as error:
        rows.append({"name": "terminal:bot-cli", "ok": False,
                     "detail": "%s: %s" % (type(error).__name__, error)})

    empty = []
    user = "audit"
    for mode in phb.MODES:
        try:
            code, output = run(["--print-system", "-m", mode, "-u", user])
            expected = chat.system_prompt_for(user, mode).strip()
            if code != 0 or output.strip() != expected:
                empty.append(mode)
        except Exception as error:
            empty.append("%s (%s)" % (mode, error))
    rows.append({"name": "terminal:mode-prompts", "ok": not empty,
                 "detail": "%d prompts%s" % (len(phb.MODES) - len(empty),
                                             "" if not empty else ", broken: " + ", ".join(empty))})
    return rows


def check_brains() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    def record(name: str, func):
        try:
            ok, detail = func()
        except Exception as error:
            ok, detail = False, "%s: %s" % (type(error).__name__, error)
        rows.append({"name": "brain:%s" % name, "ok": ok, "detail": detail})

    record("phb_mind", lambda: _truthy(phb_mind.command("status") or "", "coherence"))
    record("nora", lambda: _truthy(nora.detect_tone("I am worn out today") or "", ""))
    record("consciousness", lambda: _truthy(consciousness.workspace_report(consciousness.new_state()), ""))
    record("metacognition", lambda: _truthy(metacognition.self_reflect("audit") or "", ""))
    record("memory_mesh", lambda: _mesh())
    record("mindstate", lambda: _mindstate())
    record("code_brain", lambda: _code_brain())
    record("chatgpt_brain", lambda: _chatgpt_brain())
    record("brain_api", lambda: _brain_api())
    record("brain_analyzer", lambda: _brain_analyzer())
    record("asi", lambda: _truthy(asi.text() if hasattr(asi, "text") else "", ""))
    record("providers", _providers)
    return rows


def _providers() -> tuple[bool, str]:
    from voidai import providers
    reports = [providers.github(), providers.huggingface(), providers.openrouter(),
               providers.openhands(), providers.node()]
    keys = ("provider", "env", "configured", "reachable", "detail")
    shaped = all(isinstance(item, dict) and all(key in item for key in keys) for item in reports)
    configured = sum(1 for item in reports if item.get("configured"))
    reachable = sum(1 for item in reports if item.get("reachable"))
    return shaped, "%d probes, %d configured, %d reachable" % (len(reports), configured, reachable)


def _truthy(value: Any, needle: str) -> tuple[bool, str]:
    text = value if isinstance(value, str) else json.dumps(value, default=str)
    ok = len(text.strip()) > 0 and (needle in text.lower() if needle else True)
    return ok, "%d chars%s" % (len(text), " with %s" % needle if needle else "")


def _mesh() -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as tmp:
        previous = os.environ.get("HOME")
        os.environ["HOME"] = tmp
        try:
            stored = memory_mesh.store_fragment("audit", "note about the oxygen cycle", user="audit")
            recalled = memory_mesh.recall("audit", user="audit")
            packed = json.dumps(recalled, default=str)
            return bool(stored) and "oxygen" in packed.lower(), \
                "store and recall %d chars" % len(packed)
        finally:
            if previous is None:
                os.environ.pop("HOME", None)
            else:
                os.environ["HOME"] = previous


def _mindstate() -> tuple[bool, str]:
    model = mindstate.DEFAULT_MODEL
    belief = list(model.prior)
    predicted = mindstate.predict(belief, model, model.actions[0])
    values = (round(mindstate.entropy(belief), 4), round(mindstate.coherence(belief), 4),
              round(mindstate.concentration(belief), 4))
    total = round(sum(predicted), 6)
    report = json.dumps({"values": list(values), "belief_sum": total})
    return abs(total - 1.0) < 1e-6, report


def _code_brain() -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as tmp:
        previous = os.environ.get("HOME")
        os.environ["HOME"] = tmp
        try:
            memory_mesh.store_fragment("code", "def audit(): return 1", user="audit")
            context = code_brain.best_code_context(limit=3, user="audit")
            return "def audit" in context, "%d chars recalled" % len(context)
        finally:
            if previous is None:
                os.environ.pop("HOME", None)
            else:
                os.environ["HOME"] = previous


def _chatgpt_brain() -> tuple[bool, str]:
    brain = chatgpt_brain.ChatGPTBrain()
    methods = [name for name in dir(brain) if not name.startswith("_")]
    return bool(methods), "class builds with %d methods" % len(methods)


def _brain_api() -> tuple[bool, str]:
    try:
        app = brain_api.create_app()
    except RuntimeError as error:
        if "flask" in str(error).lower():
            return True, "optional dependency: %s" % error
        raise
    routes = sorted(rule.rule for rule in app.url_map.iter_rules())
    client = app.test_client()
    status = client.get("/health").status_code if "/health" in routes else None
    return bool(routes) and status in (200, None), \
        "%d routes: %s" % (len(routes), ", ".join(routes[:4]))


def _brain_analyzer() -> tuple[bool, str]:
    analyzer = brain_analyzer.BrainAnalyzer()
    names = [name for name in dir(analyzer) if not name.startswith("_")]
    return bool(names), "%d methods: %s" % (len(names), ", ".join(sorted(names)[:4]))


def check_vm_and_notebook() -> list[dict[str, Any]]:
    rows = []
    try:
        grid = virtualize.grid()
        cells = grid.get("cells") or grid.get("rows") or grid
        rows.append({"name": "vm:grid", "ok": bool(cells),
                     "detail": "%d cells" % (len(cells) if hasattr(cells, "__len__") else 0)})
    except Exception as error:
        rows.append({"name": "vm:grid", "ok": False,
                     "detail": "%s: %s" % (type(error).__name__, error)})
    try:
        found = virtualize.find("coherence") or virtualize.find("atlas")
        rows.append({"name": "vm:find", "ok": bool(found), "detail": "%d hits" % (len(found) if hasattr(found, "__len__") else 1)})
    except Exception as error:
        rows.append({"name": "vm:find", "ok": False,
                     "detail": "%s: %s" % (type(error).__name__, error)})
    try:
        state = engine.step(user="audit")
        lensed = {mode: virtualize.lens(state, mode) for mode in phb.MODES}
        routed = virtualize.route("what is the veil threshold")
        ok = all(lensed.values()) and routed in phb.MODES
        rows.append({"name": "vm:route", "ok": ok,
                     "detail": "%d mode lenses, question routed to %s" % (len(lensed), routed)})
    except Exception as error:
        rows.append({"name": "vm:route", "ok": False,
                     "detail": "%s: %s" % (type(error).__name__, error)})
    try:
        recent = memory_mesh.recent(user="audit") if hasattr(memory_mesh, "recent") else None
        summary = memory_mesh.summary(user="audit")
        rows.append({"name": "notebook:notes", "ok": summary is not None and recent is not None,
                     "detail": "%d recent notes" % (len(recent) if hasattr(recent, "__len__") else 0)})
    except Exception as error:
        rows.append({"name": "notebook:summary", "ok": False,
                     "detail": "%s: %s" % (type(error).__name__, error)})
    return rows


def check_agi_and_own_model() -> list[dict[str, Any]]:
    rows = []
    for name, func in (("asi:matrix", lambda: asi.matrix()),
                       ("asi:recommendations", lambda: asi.recommendations()),
                       ("ownmodel:status", lambda: ownmodel.status()),
                       ("ownmodel:manifest", lambda: ownmodel.manifest()),
                       ("ownmodel:ondevice", lambda: ownmodel.ondevice()),
                       ("production:plan", lambda: production.plan())):
        try:
            value = func()
            text = json.dumps(value, default=str)
            rows.append({"name": name, "ok": bool(value), "detail": "%d chars" % len(text)})
        except Exception as error:
            rows.append({"name": name, "ok": False,
                         "detail": "%s: %s" % (type(error).__name__, error)})
    return rows


def check_api_and_sdk() -> list[dict[str, Any]]:
    """Run `voidai serve` against a stub upstream, then drive it with the SDK."""
    rows: list[dict[str, Any]] = []
    stub_port, api_port = _free_port(), _free_port()
    stub = ThreadingHTTPServer(("127.0.0.1", stub_port), _stub_handler())
    threading.Thread(target=stub.serve_forever, daemon=True).start()

    env = dict(os.environ,
               PYTHONPATH=str(Path(__file__).resolve().parent.parent / "python-src"),
               OPENAI_API_KEY="audit-key",
               VOIDAI_GPT_KEY="audit-key",
               VOIDAI_BASE_URL="http://127.0.0.1:%d/v1" % stub_port,
               VOIDAI_ASTRA_URL="http://127.0.0.1:%d/v1" % stub_port)
    server = subprocess.Popen(
        [sys.executable, "-m", "voidai", "serve", "--port", str(api_port)],
        env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        cwd=tempfile.gettempdir(),
    )
    base = "http://127.0.0.1:%d" % api_port
    headers = {"Authorization": "Bearer audit-key"}
    try:
        for _ in range(60):
            time.sleep(0.5)
            try:
                with contextlib.suppress(Exception):
                    _get(base + "/health")
                    break
            except Exception:
                pass

        for path in ("/health", "/v1/models", "/api/astra/status", "/api/agents",
                     "/api/memory", "/api/history"):
            try:
                status, payload = _get(base + path, headers)
                rows.append({"name": "api:GET %s" % path, "ok": status == 200,
                             "detail": "%d, %d keys" % (status, len(payload) if isinstance(payload, dict) else 1)})
            except Exception as error:
                rows.append({"name": "api:GET %s" % path, "ok": False,
                             "detail": "%s: %s" % (type(error).__name__, error)})

        upstream = "http://127.0.0.1:%d/v1" % stub_port
        for path in ("/v1/chat/completions", "/api/chat", "/api/astra/chat"):
            payload = {"messages": [{"role": "user", "content": "audit ping"}],
                       "message": "audit ping", "mode": "companion",
                       "base_url": upstream, "model": "stub", "api_key": "audit-key"}
            try:
                status, body = _post(base + path, payload, headers)
                text = json.dumps(body, default=str)
                rows.append({"name": "api:POST %s" % path, "ok": status == 200,
                             "detail": "%d, %s" % (status, text[:60].replace("\n", " "))})
            except Exception as error:
                rows.append({"name": "api:POST %s" % path, "ok": False,
                             "detail": "%s: %s" % (type(error).__name__, error)})

        try:
            client = sdk.VoidAIClient(base_url=base, api_key="audit-key")
            result = client.chat.create([{"role": "user", "content": "audit ping"}],
                                        mode="companion")
            text = getattr(result, "text", "") or getattr(result, "content", "") or str(result)
            rows.append({"name": "sdk:chat", "ok": bool(text),
                         "detail": "%d chars" % len(str(text))})
        except Exception as error:
            rows.append({"name": "sdk:chat", "ok": False,
                         "detail": "%s: %s" % (type(error).__name__, error)})

        try:
            client = sdk.VoidAIClient(base_url=base, api_key="audit-key")
            status = client.astra.status()
            rows.append({"name": "sdk:astra_status", "ok": bool(status),
                         "detail": "%d fields" % (len(status) if hasattr(status, "__len__") else 1)})
        except Exception as error:
            rows.append({"name": "sdk:astra_status", "ok": False,
                         "detail": "%s: %s" % (type(error).__name__, error)})
    finally:
        server.terminate()
        with contextlib.suppress(Exception):
            server.wait(timeout=10)
        stub.shutdown()
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Exercise every VOIDASI surface.")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    rows: list[dict[str, Any]] = []
    rows.extend(check_modes())
    rows.extend(check_bot())
    rows.extend(check_terminal())
    rows.extend(check_brains())
    rows.extend(check_vm_and_notebook())
    rows.extend(check_agi_and_own_model())
    rows.extend(check_api_and_sdk())

    failed = [row for row in rows if not row["ok"]]
    if args.json:
        print(json.dumps({"rows": rows, "failed": len(failed)}, indent=2, default=str))
    else:
        for row in rows:
            print("%s %-28s %s" % ("PASS" if row["ok"] else "FAIL", row["name"], row["detail"]))
        print("\n%d checks, %d failed" % (len(rows), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
