"""Tests for the VOIDAI SDK and Worker-backed CLI path."""

import io
import json
import os
import sys
import threading
import unittest
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import VoidAIClient, VoidAIError
from voidai.cli import main


class FakeWorker(BaseHTTPRequestHandler):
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
        type(self).requests.append({
            "path": self.path,
            "headers": {key.lower(): value for key, value in self.headers.items()},
            "body": body,
        })
        self._send({
            "choices": [{"message": {"content": "worker reply"}}],
            "mode": body.get("mode", "fast"),
            "model_used": "test-model",
            "sources": [{"title": "source", "url": "https://example.com"}],
        })

    def do_GET(self):
        type(self).requests.append({
            "path": self.path,
            "headers": {key.lower(): value for key, value in self.headers.items()},
            "body": None,
        })
        self._send({"status": "ok", "version": "test", "modes": ["fast"]})


class SDKTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeWorker)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = "http://127.0.0.1:%d" % cls.server.server_port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def setUp(self):
        FakeWorker.requests.clear()

    def test_worker_chat_sends_gate_and_supabase_tokens(self):
        client = VoidAIClient(
            base_url=self.base_url,
            gate_key="gate-secret",
            api_key="supabase-secret",
            model="test-model",
            protocol="worker",
        )
        result = client.chat("hello", mode="research", user_id="alice")
        self.assertEqual(result.text, "worker reply")
        self.assertEqual(result.mode, "research")
        self.assertEqual(result.model, "test-model")
        self.assertEqual(result.sources[0]["url"], "https://example.com")

        request = FakeWorker.requests[-1]
        self.assertEqual(request["path"], "/")
        self.assertEqual(request["headers"]["x-void-key"], "gate-secret")
        self.assertEqual(request["headers"]["authorization"], "Bearer supabase-secret")
        self.assertEqual(request["body"]["mode"], "research")
        self.assertEqual(request["body"]["user_id"], "alice")
        self.assertEqual(request["body"]["messages"][-1]["content"], "hello")

    def test_worker_health(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="gate", protocol="worker")
        health = client.health()
        self.assertEqual(health["status"], "ok")
        self.assertEqual(FakeWorker.requests[-1]["path"], "/health")
        self.assertEqual(FakeWorker.requests[-1]["headers"]["x-void-key"], "gate")

    def test_openai_protocol_appends_endpoint(self):
        client = VoidAIClient(
            base_url=self.base_url + "/v1",
            api_key="model-secret",
            model="gpt-test",
            protocol="openai",
        )
        client.chat("hello")
        request = FakeWorker.requests[-1]
        self.assertEqual(request["path"], "/v1/chat/completions")
        self.assertEqual(request["headers"]["authorization"], "Bearer model-secret")
        self.assertNotIn("x-void-key", request["headers"])

    def test_health_rejects_openai_protocol(self):
        client = VoidAIClient(base_url=self.base_url, api_key="key", protocol="openai")
        with self.assertRaises(VoidAIError):
            client.health()

    def test_cli_worker_one_shot(self):
        with redirect_stdout(io.StringIO()) as output:
            code = main([
                "--worker-url", self.base_url,
                "--gate-key", "gate",
                "--mode", "research",
                "--json",
                "hello",
            ])
        self.assertEqual(code, 0)
        self.assertIn("worker reply", output.getvalue())
        self.assertEqual(FakeWorker.requests[-1]["body"]["mode"], "research")

    def test_cli_health(self):
        with redirect_stdout(io.StringIO()) as output:
            code = main(["--worker-url", self.base_url, "--gate-key", "gate", "--health"])
        self.assertEqual(code, 0)
        self.assertIn('"status": "ok"', output.getvalue())
        self.assertEqual(FakeWorker.requests[-1]["path"], "/health")
