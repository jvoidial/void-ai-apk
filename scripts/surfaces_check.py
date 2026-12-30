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
import re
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

from voidai import (asi, atlas, awakening, books, bot, chat, chatgpt_brain, chronovisor,
                    code_brain, codex, consciousness, continuity, earth, engine, geometry,
                    godcode_vortex, isotopes, knowledge, layers, magic, mathlab, metrics,
                    persona, phb_mind, sacred, science, substrate, thresholds,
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


def check_core_alice_stack() -> list[dict[str, Any]]:
    """The Alice stack: persona, PHB, continuity, engine, Vitruvian, voxels, vortex."""
    rows: list[dict[str, Any]] = []

    def record(name: str, func):
        try:
            ok, detail = func()
        except Exception as error:
            ok, detail = False, "%s: %s" % (type(error).__name__, error)
        rows.append({"name": "core:%s" % name, "ok": bool(ok), "detail": detail})

    record("persona", _persona)
    record("phb", _phb_stack)
    record("continuity", _continuity)
    record("engine", _engine_state)
    record("vitruvian", _vitruvian)
    record("voxels", _voxels)
    record("energy-thresholds", _energy_thresholds)
    record("chronovisor", _chronovisor)
    record("godcode-vortex", _godcode)
    record("prompt-wiring", _prompt_wiring)
    record("cli-commands", _core_cli)
    record("indexes", _indexes)
    record("domains", _domains)
    return rows


_DOMAIN_COMMANDS = (
    ("magic", ()), ("sacred", ()), ("science", ()), ("math", ()),
    ("codex", ()), ("layers", ()), ("consciousness", ()), ("awaken", ()),
    ("mindmap", ()), ("knowledge", ()), ("books", ()), ("substrate", ()),
    ("earth", ()), ("geometry", ()), ("discover", ("--index",)),
)


def _domains() -> tuple[bool, str]:
    """Magic, science, maths, codex, layers, veils, and symbolic consciousness."""
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parent.parent / "python-src"))
    broken = []
    for command, extra in _DOMAIN_COMMANDS:
        result = subprocess.run(
            [sys.executable, "-m", "voidai", command, *extra],
            capture_output=True, text=True, timeout=180, env=env,
            cwd=tempfile.gettempdir())
        if result.returncode != 0 or len(result.stdout.strip()) < 40:
            broken.append(command)
    audits = {
        "magic": magic.scan(),
        "sacred": sacred.audit(),
        "codex": codex.audit(),
        "knowledge": knowledge.audit(),
        "books": books.audit(),
        "substrate": substrate.audit(),
        "earth": earth.audit(),
    }
    failed_audits = [name for name, data in audits.items() if not data.get("ok")]
    conversion = science.convert(1, "km", "m")
    constants = science.constants()
    science_ok = (conversion.get("result") == 1000.0 and bool(constants.get("constants")))
    arithmetic = mathlab.arithmetic_sum(2, 0, 2)
    maths_ok = (mathlab.circle_area(2.0) > 12.5 and arithmetic == 4.0)
    snapshot = consciousness.snapshot(user="audit")
    consciousness_ok = bool(snapshot.get("workspace") is not None
                            and snapshot.get("metacognition") is not None)
    veil = thresholds.veil_state(user="audit")
    veils_ok = "crossed" in veil and 0.0 < thresholds.VEIL_THRESHOLD < 1.0
    ok = (not broken and not failed_audits and science_ok and maths_ok
          and consciousness_ok and veils_ok)
    detail = "%d commands, %d audits, science=%s, maths=%s, consciousness=%s, veils=%s" % (
        len(_DOMAIN_COMMANDS), len(audits), science_ok, maths_ok,
        consciousness_ok, veils_ok)
    if broken:
        detail += ", broke: " + ", ".join(broken)
    if failed_audits:
        detail += ", audit failed: " + ", ".join(failed_audits)
    return ok, detail


def _indexes() -> tuple[bool, str]:
    """The atlas, metric, atomic-weight, Markov, and brain-part indexes."""
    atlas_index = atlas.index(limit=1)
    modes = metrics.mode_index()
    weights = isotopes.weights()
    chain = metrics.mode_chain()
    parts = phb_mind.parts()
    live = metrics.scan()["live"]
    keys = {item["key"] for item in metrics.KEYS}
    required_live = ("atomic_weights", "markov_links", "markov_entropy_bits",
                     "deterministic_energy", "mode_count", "atlas_entries")
    checks = {
        "atlas": atlas_index["count"] >= 400 and atlas_index["word_keys"] > 100,
        "modes": len(modes) == 13,
        "atomic": weights["count"] >= 50,
        "markov": (chain["links"] == chain["states"] ** 2
                   and chain["entropy_bits"] > 0.0),
        "parts": 13 <= parts["count"] <= 30,
        "keys": len(keys) >= 39,
        "live": all(live.get(name) is not None for name in required_live),
    }
    failed = [name for name, ok in checks.items() if not ok]
    return not failed, "atlas %d, modes %d, weights %d, links %d, parts %d, keys %d%s" % (
        atlas_index["count"], len(modes), weights["count"], chain["links"],
        parts["count"], len(keys), "" if not failed else ", weak: " + ", ".join(failed))


def _core_cli() -> tuple[bool, str]:
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parent.parent / "python-src"))
    commands = ["persona", "phb", "brain", "continuity", "engine", "layers",
                "threshold", "chronovisor", "geometry", "vortex"]
    empty = []
    for command in commands:
        result = subprocess.run([sys.executable, "-m", "voidai", command],
                                capture_output=True, text=True, timeout=120, env=env,
                                cwd=tempfile.gettempdir())
        if result.returncode != 0 or len(result.stdout.strip()) < 20:
            empty.append(command)
    return not empty, "%d of %d commands answered%s" % (
        len(commands) - len(empty), len(commands),
        "" if not empty else ", broke: " + ", ".join(empty))


def _persona() -> tuple[bool, str]:
    identity = persona.identity_answer("who are you?") or ""
    boundary = persona.identity_answer("are you sentient?") or ""
    named = "alice" in persona.IDENTITY.lower()
    ok = (named and "alice" in identity.lower()
          and boundary.lower().startswith("no.")
          and "control and memory model" in boundary.lower())
    return ok, "identity %d chars, boundary %d chars" % (len(identity), len(boundary))


def _phb_stack() -> tuple[bool, str]:
    described = phb.describe(engine.step(user="audit"))
    layers_named = [name for name in phb.LAYERS if name in json.dumps(described).lower()]
    circuits = len(phb.CIRCUITS)
    modes = len(phb.MODES)
    ok = len(phb.LAYERS) >= 5 and circuits > 0 and modes == 13 and len(layers_named) >= 5
    return ok, "%d layers, %d circuits, %d modes" % (len(phb.LAYERS), circuits, modes)


def _continuity() -> tuple[bool, str]:
    user = "audit-continuity"
    continuity.reset(user=user)
    continuity.record(user=user, text="audit question", reply="audit reply", mode="fast")
    snapshot = continuity.snapshot(user=user)
    context = continuity.context(user=user, text="do you remember the last thread?")
    ok = bool(snapshot) and "audit" in context.lower() and continuity.MAX_VOXELS > 0
    return ok, "turns=%s, context %d chars" % (snapshot.get("turns"), len(context))


def _engine_state() -> tuple[bool, str]:
    state = engine.step(user="audit")
    ok = (0.0 <= state["coherence"] <= 1.0
          and "signal" in state["resonance"]
          and 0.0 < engine.VEIL_THRESHOLD < 1.0
          and 0.0 < engine.ENERGY_THRESHOLD < 1.0)
    return ok, "coherence %.4f, veil %.2f, energy %.2f" % (
        state["coherence"], engine.VEIL_THRESHOLD, engine.ENERGY_THRESHOLD)


def _vitruvian() -> tuple[bool, str]:
    snapshot = thresholds.vitruvian()
    layers_named = snapshot.get("layers") or {}
    balanced = godcode_vortex.vitruvian_threshold(0.93, 0.80)
    biased = godcode_vortex.vitruvian_threshold(0.929, 0.80)
    ok = (bool(snapshot.get("ok")) and len(layers_named) == 6
          and balanced and not biased
          and snapshot.get("thresholds", {}).get("veil") is not None)
    return ok, "%d layers, symmetry %.3f, balanced=%s, biased=%s" % (
        len(layers_named), float(snapshot.get("symmetry") or 0.0), balanced, biased)


def _voxels() -> tuple[bool, str]:
    snapshot = layers.snapshot(user="audit")
    packed = json.dumps(snapshot, default=str)
    ok = "voxel" in packed.lower() and engine.VOXEL_LIMIT > 0 and continuity.MAX_VOXELS > 0
    return ok, "voxel limit %d, layer snapshot %d chars" % (engine.VOXEL_LIMIT, len(packed))


def _energy_thresholds() -> tuple[bool, str]:
    state = thresholds.veil_state(user="audit")
    text = thresholds.text()
    lowered = text.lower()
    ok = bool(state) and "energy" in lowered and "veil" in lowered
    return ok, "%d chars, keys %s" % (len(text), ", ".join(sorted(state)[:4]))


def _chronovisor() -> tuple[bool, str]:
    timeline = chronovisor.timeline(user="audit", limit=5)
    scenarios = chronovisor.scenarios("how does the veil threshold shift")
    ledger = chronovisor.ledger(user="audit")
    ok = timeline is not None and bool(scenarios) and ledger is not None
    return ok, "%d scenarios, timeline keys %s" % (len(scenarios), ", ".join(sorted(timeline)[:3]))


def _godcode() -> tuple[bool, str]:
    packet = godcode_vortex.snapshot(seed="audit", steps=8, attempts=2)
    report = godcode_vortex.format_report(packet)
    channels = godcode_vortex.capability_channels(
        packet["anchor"]["coherence"], packet["anchor"]["resonance"])
    ok = bool(packet.get("anchor")) and bool(channels) and len(report) > 80
    return ok, "%d channels, report %d chars" % (len(channels), len(report))


def _prompt_wiring() -> tuple[bool, str]:
    prompt = chat.system_prompt_for("audit", "companion")
    required = ("alice", "phb", "continuity")
    missing = [word for word in required if word not in prompt.lower()]
    return not missing, "%d chars%s" % (
        len(prompt), "" if not missing else ", missing " + ", ".join(missing))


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


DOWNLOAD_LINK = re.compile(r"releases/download/(v[0-9][^/)\s]*)/([A-Za-z0-9._\-]+)")


COLAB_LINK = re.compile(r"colab\.research\.google\.com/github/[^/]+/[^/]+/blob/[^/]+/(notebooks/[A-Za-z0-9._\-]+\.ipynb)")


def check_notebooks() -> list[dict[str, Any]]:
    """Every notebook parses, and every Colab link names one that exists."""
    root = Path(__file__).resolve().parent.parent
    folder = root / "notebooks"
    readable, broken = [], []
    for path in sorted(folder.glob("*.ipynb")):
        try:
            notebook = json.loads(path.read_text(encoding="utf-8"))
            cells = notebook["cells"]
            if notebook.get("nbformat") != 4 or not cells:
                raise ValueError("not nbformat 4 or no cells")
            readable.append(path.name)
        except Exception as error:
            broken.append("%s (%s)" % (path.name, error))

    linked, dangling = set(), []
    for doc in sorted(root.glob("*.md")) + sorted((root / "docs").glob("*.md")):
        for target in COLAB_LINK.findall(doc.read_text(encoding="utf-8", errors="replace")):
            linked.add(target)
            if not (root / target).exists():
                dangling.append("%s -> %s" % (doc.name, target))

    rows = [
        {"name": "notebook:parse", "ok": not broken,
         "detail": "%d notebooks readable%s" % (
             len(readable), ": " + ", ".join(broken[:3]) if broken else "")},
        {"name": "notebook:colab-links", "ok": not dangling and bool(linked),
         "detail": "%d Colab links, %d dangling%s" % (
             len(linked), len(dangling), ": " + ", ".join(dangling[:3]) if dangling else "")},
    ]
    return rows


def check_download_links() -> list[dict[str, Any]]:
    """Every documented release download must name an asset the release carries."""
    root = Path(__file__).resolve().parent.parent
    index = json.loads((root / "hf-spaces/voidasi-bot/releases.json").read_text(encoding="utf-8"))
    latest = index["latest"]
    sidecars = {}
    for path in sorted((root / "hf-spaces/voidasi-bot/releases").glob("*.json")):
        entry = json.loads(path.read_text(encoding="utf-8"))
        sidecars[entry["tag"]] = {asset["name"] for asset in entry.get("assets") or []}

    docs = sorted(root.glob("*.md")) + sorted((root / "docs").glob("*.md"))
    missing, stale, checked = [], [], 0
    for doc in docs:
        text = doc.read_text(encoding="utf-8", errors="replace")
        for tag, asset in DOWNLOAD_LINK.findall(text):
            if "{" in asset or "<" in asset:
                continue
            names = sidecars.get(tag)
            if names is None:
                continue
            checked += 1
            if asset not in names:
                missing.append("%s: %s/%s" % (doc.name, tag, asset))
            if doc.name == "README.md" and tag != latest:
                stale.append("%s: %s" % (doc.name, tag))

    rows = [
        {"name": "links:download", "ok": not missing,
         "detail": "%d links checked, %d name a missing asset%s" % (
             checked, len(missing), ": " + ", ".join(missing[:4]) if missing else "")},
        {"name": "links:readme-current", "ok": not stale,
         "detail": "README names %d older releases%s" % (
             len(stale), ": " + ", ".join(sorted(set(stale))[:4]) if stale else "")},
    ]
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
    rows.extend(check_core_alice_stack())
    rows.extend(check_vm_and_notebook())
    rows.extend(check_agi_and_own_model())
    rows.extend(check_api_and_sdk())
    rows.extend(check_download_links())
    rows.extend(check_notebooks())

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
