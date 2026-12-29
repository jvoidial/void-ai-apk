"""Integration tests for the Astra/OpenAI-compatible local API."""

import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai.server import create_server


class FakeUpstream(BaseHTTPRequestHandler):
    requests = []

    def log_message(self, *_args):
        pass

    def _send(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        type(self).requests.append({"method": "GET", "path": self.path, "body": None})
        if self.path == "/v1/models":
            self._send({"object": "list", "data": [{"id": "voidai-astra"}]})
        else:
            self._send({"error": "not found"}, 404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length) or b"{}")
        type(self).requests.append({"method": "POST", "path": self.path, "body": body})
        self._send({
            "choices": [{"message": {"role": "assistant", "content": "upstream reply"}}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        })


class AstraAPITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.env = patch.dict(os.environ, {
            "VOIDAI_CONFIG": os.path.join(cls.tmp.name, "config.json"),
            "VOIDAI_SERVER_TOKEN": "",
            "OPENAI_API_KEY": "test-key",
            "OPENAI_BASE_URL": "",
            "VOIDAI_ASTRA_URL": "",
            "VOIDAI_ASTRA_MODEL": "voidai-astra",
            "VOIDAI_ASTRA_KEY": "test-astra-key",
        }, clear=False)
        cls.env.start()
        cls.upstream = ThreadingHTTPServer(("127.0.0.1", 0), FakeUpstream)
        cls.upstream_thread = threading.Thread(target=cls.upstream.serve_forever, daemon=True)
        cls.upstream_thread.start()
        cls.upstream_url = "http://127.0.0.1:%d" % cls.upstream.server_port
        os.environ["OPENAI_BASE_URL"] = cls.upstream_url + "/v1"
        os.environ["VOIDAI_ASTRA_URL"] = cls.upstream_url
        cls.server = create_server("127.0.0.1", 0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = "http://127.0.0.1:%d" % cls.server.server_port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls.upstream.shutdown()
        cls.upstream.server_close()
        cls.upstream_thread.join(timeout=5)
        cls.env.stop()
        cls.tmp.cleanup()

    def setUp(self):
        FakeUpstream.requests.clear()

    def call(self, method, path, body=None, headers=None):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = urllib.request.Request(
            self.base_url + path, data=data, method=method,
            headers={"Content-Type": "application/json", **(headers or {})},
        )
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return response.status, json.loads(response.read() or b"{}")
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read() or b"{}")

    def test_models_lists_astra(self):
        status, payload = self.call("GET", "/v1/models")
        self.assertEqual(status, 200)
        ids = [item["id"] for item in payload["data"]]
        self.assertIn("voidai-astra", ids)

    def test_openai_chat_uses_configured_upstream(self):
        status, payload = self.call("POST", "/v1/chat/completions", {
            "model": "gpt-test",
            "messages": [{"role": "user", "content": "hello"}],
        })
        self.assertEqual(status, 200)
        self.assertEqual(payload["choices"][0]["message"]["content"], "upstream reply")
        self.assertEqual(payload["voidai"]["mode"], "fast")
        self.assertEqual(FakeUpstream.requests[-1]["path"], "/v1/chat/completions")

    def test_astra_chat_injects_astra_prompt(self):
        status, payload = self.call("POST", "/v1/chat/completions", {
            "model": "voidai-astra",
            "mode": "deep",
            "messages": [{"role": "user", "content": "hello"}],
        })
        self.assertEqual(status, 200)
        self.assertEqual(payload["choices"][0]["message"]["content"], "upstream reply")
        self.assertEqual(payload["voidai"]["provider"], "huggingface-openai")
        sent = FakeUpstream.requests[-1]["body"]["messages"]
        self.assertEqual(sent[0]["role"], "system")
        self.assertIn("ACTIVE MODE: deep", sent[0]["content"])

    def test_astra_status_and_chat_routes(self):
        status, payload = self.call("GET", "/api/astra/status")
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["protocol"], "openai")

        status, payload = self.call("POST", "/api/astra/chat", {
            "mode": "companion",
            "message": "hello",
        })
        self.assertEqual(status, 200)
        self.assertEqual(payload["response"], "upstream reply")
        self.assertEqual(payload["mode"], "companion")

    def test_bare_chat_route_matches_the_sdk_default(self):
        # sdk.VoidAIClient posts to base_url + "/chat/completions".
        status, payload = self.call("POST", "/chat/completions", {
            "model": "gpt-test",
            "messages": [{"role": "user", "content": "hello"}],
        })
        self.assertEqual(status, 200)
        self.assertEqual(payload["choices"][0]["message"]["content"], "upstream reply")

    def test_invalid_messages_are_rejected(self):
        status, payload = self.call("POST", "/v1/chat/completions", {"model": "voidai-astra"})
        self.assertEqual(status, 400)
        self.assertIn("messages", payload["error"])


if __name__ == "__main__":
    unittest.main()
