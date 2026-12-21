"""Tests for the bot session, desktop settings, and desktop diagnostics."""

import json
import os
import queue
import stat
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import VoidAIClient, __version__ as voidai_version, phb
from voidai.bot import MAX_HISTORY_CHARS, MAX_INPUT_CHARS, VoidBot
from voidai.cli import main
from voidai_desktop import settings
from voidai_desktop.app import DesktopApp, diagnostics
from voidai_desktop.hotkey import normalize_hotkey


class BotWorker(BaseHTTPRequestHandler):
    requests = []

    def log_message(self, *_args):
        pass

    def _send(self, payload):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length) or b"{}")
        type(self).requests.append({"path": self.path, "body": body})
        self._send({
            "choices": [{"message": {"content": "bot reply"}}],
            "mode": body.get("mode", "fast"),
            "model_used": "test-model",
            "sources": [{"title": "source", "url": "https://example.com"}],
        })


class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), BotWorker)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = "http://127.0.0.1:%d" % cls.server.server_port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def setUp(self):
        BotWorker.requests.clear()

    def _client(self):
        return VoidAIClient(
            base_url=self.base_url, gate_key="gate", model="test-model", protocol="worker"
        )

    def test_bot_uses_research_and_bounds_history(self):
        bot = VoidBot(self._client(), mode="research", user_id="alice", max_turns=2)
        result = bot.ask("hello")
        self.assertEqual(result.text, "bot reply")
        request = BotWorker.requests[-1]
        self.assertEqual(request["body"]["mode"], "research")
        self.assertEqual(request["body"]["user_id"], "alice")
        messages = request["body"]["messages"]
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0]["role"], "user")
        self.assertIn("[ALICE CONTINUITY]", messages[0]["content"])
        self.assertIn("[PHB SYSTEM]", messages[0]["content"])
        self.assertIn("Your name is Alice", messages[0]["content"])
        self.assertTrue(messages[0]["content"].endswith("hello"))

        bot.ask("again")
        self.assertEqual(len(BotWorker.requests[-1]["body"]["messages"]), 3)
        bot.ask("third")
        self.assertLessEqual(len(BotWorker.requests[-1]["body"]["messages"]), 5)
        self.assertEqual(len(bot.history), 4)
        bot.reset()
        self.assertEqual(bot.history, [])

    def test_bot_adapts_phb_layers_after_turn(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"VOIDAI_HOME": tmp}, clear=False):
                bot = VoidBot(self._client(), mode="research", user_id="adapt-user")
                before = phb.load_state("adapt-user")
                bot.ask("help me debug this error and remember the thread")
                after = phb.load_state("adapt-user")
                self.assertGreaterEqual(after["narrative"], before["narrative"])
                self.assertGreater(after["intent"], before["intent"])
                self.assertGreater(after["working"], before["working"])

    def test_bot_injects_state_detail_when_asked(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"VOIDAI_HOME": tmp}, clear=False):
                bot = VoidBot(self._client(), mode="research", user_id="detail-user")
                bot.ask("what are your thresholds, voxel values, energy, and detrium decay?")
                content = BotWorker.requests[-1]["body"]["messages"][0]["content"]
                self.assertIn("[ALICE INTERNAL STATE]", content)
                self.assertIn("veil_threshold=0.58", content)
                self.assertIn("temporal_decay=0.82", content)
                self.assertIn("Detrium-style decay", content)
                self.assertIn("Voxels:", content)
                self.assertIn("Coherence persistence:", content)

    def test_bot_rejects_empty_and_unknown_modes(self):
        bot = VoidBot(self._client(), mode="research")
        with self.assertRaises(ValueError):
            bot.ask("   ")
        with self.assertRaises(ValueError):
            bot.set_mode("not-a-mode")

    def test_bot_sanitizes_user_and_caps_input(self):
        bot = VoidBot(self._client(), mode="research", user_id="../../etc/passwd")
        self.assertEqual(bot.user_id, "etc-passwd")
        bot.ask("hello")
        self.assertEqual(BotWorker.requests[-1]["body"]["user_id"], "etc-passwd")
        with self.assertRaises(ValueError):
            bot.ask("x" * (MAX_INPUT_CHARS + 1))
        self.assertEqual(len(BotWorker.requests), 1)

    def test_bot_caps_history_bytes(self):
        bot = VoidBot(self._client(), mode="research", max_turns=8)
        for _ in range(3):
            bot.ask("x" * 30000)
        self.assertLessEqual(
            sum(len(item["content"]) for item in bot.history), MAX_HISTORY_CHARS
        )

    def test_settings_roundtrip_and_redaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "config.json")
            with patch.dict(os.environ, {"VOIDAI_CONFIG": path}, clear=False):
                settings.save({"hotkey": "Ctrl+Alt+V", "always_on_top": False})
                loaded = settings.load()
                self.assertEqual(loaded["hotkey"], "Ctrl+Alt+V")
                self.assertEqual(loaded["bot_mode"], "fast")
                self.assertFalse(loaded["always_on_top"])
                settings.save_connection(
                    worker_url="https://example.workers.dev",
                    gate_key="gate-secret",
                    supabase_token="supabase-secret",
                    model="test-model",
                )
                status = settings.status()
                self.assertTrue(status["gate_key_set"])
                self.assertTrue(status["supabase_token_set"])
                self.assertNotIn("gate-secret", json.dumps(status))
                if os.name != "nt":
                    mode = stat.S_IMODE(os.stat(path).st_mode)
                    self.assertEqual(mode, 0o600)

    def test_connection_defaults_to_mobile_worker(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "config.json")
            with patch.dict(os.environ, {"VOIDAI_CONFIG": path, "VOIDAI_WORKER_URL": ""}, clear=False):
                self.assertEqual(settings.connection()["worker_url"], settings.DEFAULT_WORKER_URL)

    def test_session_roundtrip_and_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "config.json")
            with patch.dict(os.environ, {"VOIDAI_CONFIG": path}, clear=False):
                self.assertFalse(settings.status()["signed_in"])
                settings.save_session({
                    "access_token": "token", "refresh_token": "refresh",
                    "expires_at": 4102444800, "account": "alice",
                })
                stored = settings.session()
                self.assertEqual(stored["access_token"], "token")
                self.assertEqual(stored["account"], "alice")
                status = settings.status()
                self.assertTrue(status["signed_in"])
                self.assertEqual(status["account"], "alice")
                self.assertNotIn('"token"', json.dumps(status))
                settings.clear_session()
                self.assertFalse(settings.status()["signed_in"])

    def test_desktop_account_label_follows_session(self):
        app = object.__new__(DesktopApp)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "config.json")
            with patch.dict(os.environ, {"VOIDAI_CONFIG": path}, clear=False):
                self.assertEqual(app._account_label(), "SIGN IN")
                settings.save_session({
                    "access_token": "token", "refresh_token": "refresh",
                    "expires_at": 4102444800, "account": "alice",
                })
                self.assertEqual(app._account_label(), "ALICE")
                settings.save_session({"access_token": "token", "account": ""})
                self.assertEqual(app._account_label(), "GITHUB LINKED")

    def test_desktop_poll_persists_a_signed_in_event(self):
        class FakeButton:
            def configure(self, **_kwargs):
                pass

        class FakeRoot:
            def __init__(self):
                self.scheduled = 0

            def after(self, _delay, _callback):
                self.scheduled += 1

        app = object.__new__(DesktopApp)
        app.root = FakeRoot()
        app.queue = queue.Queue()
        app.account_button = FakeButton()
        app._shutdown = False
        app._reload_bot = lambda: None
        app._append = lambda *_args, **_kwargs: None
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "config.json")
            with patch.dict(os.environ, {"VOIDAI_CONFIG": path}, clear=False):
                app.queue.put(("signed_in", {
                    "access_token": "token", "refresh_token": "refresh",
                    "expires_at": 4102444800, "account": "alice",
                }))
                app._poll()
                self.assertEqual(settings.session()["account"], "alice")
                self.assertEqual(app._account_label(), "ALICE")
                self.assertEqual(app.root.scheduled, 1)

    def test_openai_bot_omits_worker_fields(self):
        client = VoidAIClient(
            base_url=self.base_url + "/v1", api_key="provider-secret",
            model="test-model", protocol="openai",
        )
        bot = VoidBot(client, mode="research", user_id="alice")
        self.assertEqual(bot.ask("hello").text, "bot reply")
        request = BotWorker.requests[-1]
        self.assertEqual(request["path"], "/v1/chat/completions")
        self.assertEqual(request["body"]["model"], "test-model")
        self.assertNotIn("mode", request["body"])
        self.assertNotIn("user_id", request["body"])

    def test_cli_bot_one_shot(self):
        output = StringIO()
        with redirect_stdout(output):
            code = main([
                "bot", "hello", "--worker-url", self.base_url, "--gate-key", "gate",
                "--mode", "research", "--json",
            ])
        self.assertEqual(code, 0)
        payload = json.loads(output.getvalue())
        self.assertEqual(payload["reply"], "bot reply")
        self.assertEqual(payload["sources"][0]["url"], "https://example.com")

    def test_diagnostics_reports_desktop_surface(self):
        data = diagnostics()
        self.assertEqual(data["name"], "voidai-desktop")
        self.assertEqual(data["sdk_version"], voidai_version)
        self.assertIn("connection", data)
        self.assertIn("signin", data)
        self.assertIn("signed_in", data["signin"])
        self.assertIn("tray", data)
        self.assertEqual(data["symbolic"], "voidai-symbolic")
        self.assertGreaterEqual(data["symbolic_commands"], 8)
        self.assertEqual(len(data["models"]["bot_modes"]), 12)
        gpt = diagnostics(gpt=True)
        self.assertEqual(gpt["name"], "voidasi-gpt-desktop")
        self.assertEqual(gpt["variant"], "gpt")

    def test_desktop_bot_commands(self):
        app = object.__new__(DesktopApp)
        app.messages = []
        app.pending_attachments = []
        app.settings = {"bot_mode": "fast"}
        app.bot = type("Bot", (), {"user_id": "alice"})()
        app._append = lambda who, text, tag: app.messages.append((who, text, tag))
        app._set_busy = lambda value: None
        app.mode_var = type("ModeVar", (), {"set": lambda self, value: None})()
        self.assertTrue(app._handle_bot_command("/help"))
        self.assertTrue(any("/image" in text for _who, text, _tag in app.messages))
        with tempfile.TemporaryDirectory() as tmp:
            note = os.path.join(tmp, "note.txt")
            with open(note, "w", encoding="utf-8") as handle:
                handle.write("attachment context")
            self.assertTrue(app._handle_bot_command("/attach " + note))
            self.assertEqual(len(app.pending_attachments), 1)
            self.assertTrue(app._handle_bot_command("/attachments"))
            self.assertTrue(app._handle_bot_command("/detach"))
            self.assertEqual(app.pending_attachments, [])
        with patch("voidai_desktop.app.save_settings", lambda _values: None):
            self.assertTrue(app._handle_bot_command("/mode research"))
        self.assertEqual(app.settings["bot_mode"], "research")
        self.assertTrue(app._handle_bot_command("/features"))
        self.assertTrue(any("Conversation search" in text for _who, text, _tag in app.messages))
        self.assertTrue(app._handle_bot_command("/quantum bell"))
        self.assertTrue(any("PHB QUANTUM CIRCUIT" in text for _who, text, _tag in app.messages))
        self.assertTrue(app._handle_bot_command("/symbolic vortex"))
        self.assertTrue(any("PHB God-Code Vortex" in text for _who, text, _tag in app.messages))
        self.assertTrue(app._handle_bot_command("/mind"))
        self.assertTrue(any("PHB MIND" in text for _who, text, _tag in app.messages))
        app.bot = type("Bot", (), {"export_markdown": lambda self: "# exported\n"})()
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "chat.md")
            self.assertTrue(app._handle_bot_command("/export " + target))
            with open(target, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "# exported\n")

    def test_hotkey_normalization(self):
        self.assertEqual(normalize_hotkey("Ctrl+Shift+Space"), "<ctrl>+<shift>+<space>")
        self.assertEqual(normalize_hotkey("<ctrl>+<alt>+v"), "<ctrl>+<alt>+v")
        self.assertEqual(normalize_hotkey("Control+Alt+V"), "<ctrl>+<alt>+v")
        self.assertEqual(normalize_hotkey("Cmd+Shift+Space"), "<cmd>+<shift>+<space>")


if __name__ == "__main__":
    unittest.main()
