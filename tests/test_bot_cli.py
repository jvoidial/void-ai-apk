"""Tests for the VOIDAI BOT CLI and session surface."""

import json
import os
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
from pathlib import Path
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import VoidAIClient
from voidai.bot import VoidBot, load_attachment
from voidai.bot_cli import BotShell, main, transcribe_audio


class BotAPI(BaseHTTPRequestHandler):
    requests = []

    def log_message(self, *_args):
        pass

    def _json(self, payload, status=200, headers=None):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) or b"{}"
        try:
            body = json.loads(raw)
        except ValueError:
            body = {}
        type(self).requests.append({"path": self.path, "body": body})
        if self.path == "/vision":
            self._json({"choices": [{"message": {"content": "a small test image"}}]})
            return
        if self.path == "/listen":
            self._json({"text": "hello from voice", "language": "en", "model": "tiny"})
            return
        if self.path == "/image":
            data = b"\xff\xd8\xff\xe0fake-jpeg-bytes"
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Image-Provider", "test")
            self.send_header("X-Image-Model", "flux")
            self.end_headers()
            self.wfile.write(data)
            return
        last_user = ""
        for message in reversed(body.get("messages") or []):
            if isinstance(message, dict) and message.get("role") == "user":
                last_user = str(message.get("content") or "")
                break
        self._json({
            "choices": [{"message": {"role": "assistant", "content": "ECHO: " + last_user}}],
            "mode": body.get("mode", "fast"),
            "model_used": "test-model",
            "sources": [{"title": "source", "url": "https://example.com"}],
        })


class BotCLITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), BotAPI)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = "http://127.0.0.1:%d" % cls.server.server_port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def setUp(self):
        BotAPI.requests.clear()
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.env = patch.dict(os.environ, {
            "VOIDAI_HOME": str(self.home),
            "VOIDAI_CONFIG": str(self.home / "config.json"),
            "VOIDAI_WORKER_URL": "",
            "VOIDAI_WORKER_KEY": "",
        }, clear=False)
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def _client(self):
        return VoidAIClient(
            base_url=self.base_url, gate_key="gate-secret-12345",
            model="test-model", protocol="worker",
        )

    def _file(self, name, text):
        path = self.home / name
        path.write_text(text, encoding="utf-8")
        return path

    def _image(self, name="pic.png"):
        path = self.home / name
        path.write_bytes(b"\x89PNG\r\n\x1a\nfake-image")
        return path

    def test_empty_reply_gets_a_bounded_route(self):
        from voidai import ChatResult

        class Empty:
            astra_profile = False

            def chat(self, *args, **kwargs):
                return ChatResult(text="")

        bot = VoidBot(Empty(), mode="fast", user_id="empty-bot")
        result = bot.ask("what is anything")
        self.assertIn("I don't have a confident answer", result.text)
        self.assertIn("VOIDAI RESEARCH ROUTER", result.text)

    def test_text_attachment_is_sent_as_context(self):
        path = self._file("notes.txt", "alpha beta gamma")
        bot = VoidBot(self._client(), mode="research")
        result = bot.ask("summarize", attachments=[str(path)])
        self.assertTrue(result.text.startswith("ECHO:"))
        content = BotAPI.requests[-1]["body"]["messages"][-1]["content"]
        self.assertIn("notes.txt", content)
        self.assertIn("alpha beta gamma", content)
        self.assertIn("summarize", content)

    def test_sensitive_attachment_is_refused_before_network(self):
        path = self._file(".env", "API_KEY=do-not-send")
        bot = VoidBot(self._client(), mode="research")
        with self.assertRaises(ValueError):
            bot.ask("read this", attachments=[str(path)])
        self.assertEqual(BotAPI.requests, [])

    def test_image_attachment_is_analyzed_before_chat(self):
        path = self._image()
        bot = VoidBot(self._client(), mode="research")
        bot.ask("what is this?", attachments=[str(path)])
        paths = [item["path"] for item in BotAPI.requests]
        self.assertEqual(paths[0], "/vision")
        self.assertEqual(paths[-1], "/")
        content = BotAPI.requests[-1]["body"]["messages"][-1]["content"]
        self.assertIn("a small test image", content)

    def test_quantum_commands_are_local(self):
        bot = VoidBot(self._client(), mode="fast", user_id="alice")
        shell = BotShell(bot, color=False)
        output = StringIO()
        with redirect_stdout(output):
            self.assertTrue(shell.handle("@quantum bell"))
            self.assertTrue(shell.handle("/qkd 32"))
            self.assertTrue(shell.handle("/mind"))
            self.assertTrue(shell.handle("/pqc status"))
        text = output.getvalue()
        self.assertIn("PHB QUANTUM CIRCUIT", text)
        self.assertIn("BB84", text)
        self.assertIn("PHB MIND", text)
        self.assertIn("PQC available", text)
        self.assertEqual(BotAPI.requests, [])

    def test_session_roundtrip_and_markdown_export(self):
        bot = VoidBot(self._client(), mode="coder", user_id="alice")
        bot.set_system("be concise")
        bot.ask("hello")
        snapshot = bot.snapshot()
        self.assertEqual(snapshot["format"], "voidai-bot-session")
        restored = VoidBot.from_snapshot(self._client(), snapshot, user_id="alice")
        self.assertEqual(restored.history, bot.history)
        self.assertEqual(restored.mode, "coder")
        self.assertEqual(restored.system, "be concise")
        markdown = restored.export_markdown()
        self.assertIn("# hello", markdown)
        self.assertIn("VOIDAI BOT", markdown)
        self.assertIn("https://example.com", markdown)

    def test_cli_one_shot_attachment_and_session(self):
        path = self._file("notes.txt", "alpha")
        session = self.home / "session.json"
        output = StringIO()
        with redirect_stdout(output):
            code = main([
                "summarize", "--attach", str(path), "--session", str(session),
                "--worker-url", self.base_url, "--gate-key", "gate-secret-12345",
                "--mode", "research", "--json",
            ])
        self.assertEqual(code, 0)
        payload = json.loads(output.getvalue())
        self.assertTrue(payload["reply"].startswith("ECHO:"))
        self.assertEqual(payload["attachments"], ["notes.txt"])
        self.assertEqual(payload["session"], str(session))
        stored = session.read_text(encoding="utf-8")
        self.assertIn("alpha", stored)
        self.assertNotIn("gate-secret-12345", stored)
        self.assertNotIn(self.base_url, stored)
        if os.name != "nt":
            self.assertEqual(os.stat(session).st_mode & 0o777, 0o600)

    def test_cli_image_generation(self):
        out = self.home / "image.jpg"
        output = StringIO()
        with redirect_stdout(output):
            code = main([
                "a red square", "--image", "--image-out", str(out),
                "--worker-url", self.base_url, "--gate-key", "gate-secret-12345",
                "--json",
            ])
        self.assertEqual(code, 0)
        payload = json.loads(output.getvalue())
        self.assertEqual(payload["path"], str(out))
        self.assertEqual(out.read_bytes(), b"\xff\xd8\xff\xe0fake-jpeg-bytes")
        self.assertEqual(BotAPI.requests[-1]["path"], "/image")

    def test_cli_vision(self):
        path = self._image()
        output = StringIO()
        with redirect_stdout(output):
            code = main([
                "--vision", str(path), "--worker-url", self.base_url,
                "--gate-key", "gate-secret-12345", "--json",
            ])
        self.assertEqual(code, 0)
        payload = json.loads(output.getvalue())
        self.assertEqual(payload["text"], "a small test image")
        self.assertEqual(BotAPI.requests[-1]["path"], "/vision")

    def test_shell_commands_and_session_autosave(self):
        session = self.home / "auto.json"
        export = self.home / "transcript.md"
        bot = VoidBot(self._client(), mode="fast")
        shell = BotShell(bot, session_path=session, color=False)
        with redirect_stdout(StringIO()):
            self.assertTrue(shell.handle("hello"))
            self.assertTrue(shell.handle("/mode coder"))
            self.assertTrue(shell.handle("/title my session"))
            self.assertTrue(shell.handle("/save"))
            self.assertTrue(shell.handle("/export " + str(export)))
            self.assertTrue(shell.handle("/undo"))
            self.assertFalse(shell.handle("/quit"))
        self.assertEqual(bot.mode, "coder")
        self.assertTrue(session.exists())
        self.assertTrue(export.exists())
        self.assertIn("my session", export.read_text(encoding="utf-8"))
        self.assertEqual(bot.history, [])

    def test_shell_inline_attachment(self):
        path = self._file("inline.txt", "inline context")
        bot = VoidBot(self._client(), mode="fast")
        shell = BotShell(bot, color=False)
        with redirect_stdout(StringIO()):
            shell.handle("@%s summarize" % path)
        content = BotAPI.requests[-1]["body"]["messages"][-1]["content"]
        self.assertIn("inline context", content)
        self.assertIn("summarize", content)

    def test_cli_shell_stages_attach_without_prompt(self):
        path = self._file("staged.txt", "staged context")
        with patch("builtins.input", side_effect=["hello", "/quit"]):
            with redirect_stdout(StringIO()):
                code = main([
                    "--attach", str(path), "--worker-url", self.base_url,
                    "--gate-key", "gate-secret-12345", "--no-color",
                ])
        self.assertEqual(code, 0)
        content = BotAPI.requests[-1]["body"]["messages"][-1]["content"]
        self.assertIn("staged context", content)
        self.assertIn("hello", content)

    def test_shell_features_command(self):
        bot = VoidBot(self._client(), mode="fast")
        shell = BotShell(bot, color=False)
        output = StringIO()
        with redirect_stdout(output):
            shell.handle("/features")
        text = output.getvalue()
        self.assertIn("VOIDAI feature set", text)
        self.assertIn("Conversation search", text)
        self.assertIn("Not included", text)

    def test_shell_route_command_is_local_and_bounded(self):
        bot = VoidBot(self._client(), mode="fast")
        shell = BotShell(bot, color=False)
        output = StringIO()
        with redirect_stdout(output):
            self.assertTrue(shell.handle("/route twin primes --mode predict"))
        text = output.getvalue()
        self.assertIn("VOIDAI RESEARCH ROUTER", text)
        self.assertIn("providers: crossref, arxiv, wikipedia", text)
        self.assertIn("primary mode: predict", text)
        self.assertIn("unlock: no", text)

    def test_shell_retry_and_vision_image(self):
        bot = VoidBot(self._client(), mode="fast")
        shell = BotShell(bot, color=False)
        with redirect_stdout(StringIO()):
            shell.handle("hello")
            before = len(bot.history)
            shell.handle("/retry")
            self.assertEqual(len(bot.history), before)
            image = self._image()
            shell.handle("/vision %s hello" % image)
        self.assertEqual(bot.last_reply, "a small test image")
        self.assertEqual(BotAPI.requests[-1]["path"], "/vision")

    def test_list_sessions_json(self):
        from voidai.bot_cli import _resolve_session, _save_session
        session = _resolve_session("listed")
        bot = VoidBot(self._client(), mode="fast")
        bot.ask("hello")
        _save_session(bot, session)
        output = StringIO()
        with redirect_stdout(output):
            code = main(["--list-sessions", "--json"])
        self.assertEqual(code, 0)
        rows = json.loads(output.getvalue())
        self.assertEqual(rows[0]["name"], "listed")
        self.assertEqual(rows[0]["mode"], "fast")

    def test_binary_attachment_is_rejected(self):
        path = self.home / "blob.bin"
        path.write_bytes(b"\x00\x01\x02")
        with self.assertRaises(ValueError):
            load_attachment(path)

    def test_known_secrets_are_redacted_from_session(self):
        with patch.dict(os.environ, {"VOIDAI_STT_TOKEN": "stt-secret-12345"}):
            bot = VoidBot(self._client(), mode="fast")
            bot.set_system("use stt-secret-12345 only locally")
            bot.ask("hello")
            bot.last_sources = [{
                "title": "private",
                "url": "https://example.com/?token=stt-secret-12345",
            }]
            stored = json.dumps(bot.snapshot())
        self.assertNotIn("stt-secret-12345", stored)
        self.assertIn("[redacted]", stored)

    def test_shell_sources_redact_secrets(self):
        with patch.dict(os.environ, {"VOIDAI_STT_TOKEN": "stt-secret-12345"}):
            bot = VoidBot(self._client(), mode="fast")
            bot.last_sources = [{
                "title": "private",
                "url": "https://example.com/?token=stt-secret-12345",
            }]
            shell = BotShell(bot, color=False)
            output = StringIO()
            with redirect_stdout(output):
                shell.handle("/sources")
        text = output.getvalue()
        self.assertNotIn("stt-secret-12345", text)
        self.assertIn("[redacted]", text)

    def test_local_stt_transcription(self):
        audio = self.home / "voice.wav"
        audio.write_bytes(b"RIFFfake-wav")
        with patch.dict(os.environ, {"VOIDAI_STT_URL": self.base_url + "/listen"}):
            result = transcribe_audio(audio)
        self.assertEqual(result["text"], "hello from voice")
        self.assertEqual(result["language"], "en")
        self.assertEqual(BotAPI.requests[-1]["path"], "/listen")

    def test_remote_plaintext_stt_is_refused(self):
        audio = self.home / "voice.wav"
        audio.write_bytes(b"RIFFfake-wav")
        with patch.dict(os.environ, {"VOIDAI_STT_URL": "http://example.com/listen"}):
            with self.assertRaises(ValueError):
                transcribe_audio(audio)

    def test_error_output_is_redacted(self):
        output = StringIO()
        errors = StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            code = main([
                "hello", "--worker-url", self.base_url, "--gate-key", "wrong",
                "--json",
            ])
        self.assertEqual(code, 0)
        self.assertNotIn("gate-secret-12345", output.getvalue() + errors.getvalue())


if __name__ == "__main__":
    unittest.main()
