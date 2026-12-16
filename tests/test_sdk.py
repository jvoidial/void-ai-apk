"""Tests for the VOIDAI SDK and Worker-backed CLI path."""

import io
import json
import os
import sys
import threading
import unittest
from unittest.mock import patch
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import VoidAIClient, VoidAIError
from voidai.cli import main
from voidai.llm import fit_messages


class FakeWorker(BaseHTTPRequestHandler):
    requests = []

    def log_message(self, *_args):
        pass

    def _send(self, payload, status=200):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_bytes(self, data, content_type="image/jpeg"):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Image-Provider", "test-provider")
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
        if self.path == "/conversations/list":
            self._send({"ok": True, "conversations": [{"id": "c1"}]})
        elif self.path == "/conversations/save":
            self._send({"ok": True, "id": body.get("conversation", {}).get("id")})
        elif self.path == "/image":
            self._send_bytes(b"\xff\xd8test-image")
        elif self.path == "/empty-image/image":
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Content-Length", "0")
            self.end_headers()
        elif self.path == "/protein/fold":
            self._send({"ok": True, "pdb": "ATOM"})
        elif self.path == "/empty":
            self.send_response(204)
            self.end_headers()
        elif self.path == "/empty-chat":
            self.send_response(204)
            self.end_headers()
        elif self.path == "/malformed-chat":
            self._send({"choices": [{"message": "not-a-dict"}]})
        elif self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/steal")
            self.end_headers()
        else:
            content = "worker reply"
            if body.get("model") == "list-model":
                content = [{"type": "text", "text": "worker reply"}]
            self._send({
                "choices": [{"message": {"content": content}}],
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
        if self.path == "/capabilities":
            self._send({"version": "test", "modes": ["fast"], "tools": ["time"]})
        elif self.path == "/diagnose":
            self._send({"ok": True, "diagnose": "test"})
        elif self.path == "/brain":
            self._send({"layers": ["coherence", "reflex"], "tick_count": 4})
        elif self.path.startswith("/vortex"):
            self._send({"ok": True, "vortex": {"seed": "test", "portal": "PORTAL"}})
        elif self.path == "/protein/status":
            self._send({"ok": True, "phase": 2})
        else:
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

    def test_knowledge_resource_is_local(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="gate", protocol="worker")
        result = client.knowledge.lookup("photosynthesis")
        self.assertTrue(result["ok"])
        self.assertEqual(result["matches"][0]["domain"], "biology")
        self.assertTrue(client.knowledge.audit()["ok"])
        self.assertIn("geography", client.knowledge.text())

    def test_awakening_resource_is_local(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="gate", protocol="worker")
        report = client.awakening.run(cycles=24, seed="sdk")
        self.assertTrue(report["ok"])
        self.assertFalse(report["superintelligence"])
        self.assertEqual(len(report["voxels"]), 9)
        self.assertTrue(client.awakening.test()["ok"])
        self.assertIn("not sentience", client.awakening.text(report))

    def test_knowledge_tree_resource_is_local(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="gate", protocol="worker")
        report = client.knowledge.tree()
        self.assertTrue(report["ok"])
        self.assertEqual(report["unmapped"], [])
        self.assertIn("VOIDAI KNOWLEDGE TREE", client.knowledge.tree_text(report))

    def test_books_resource_is_local(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="gate", protocol="worker")
        result = client.books.lookup("Pride and Prejudice")
        self.assertTrue(result["ok"])
        self.assertEqual(result["matches"][0]["author"], "Jane Austen")
        self.assertTrue(client.books.audit()["ok"])
        self.assertIn("No full texts are bundled", client.books.text())

    def test_gpt_readiness_resource_is_local(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="gate", protocol="worker")
        report = client.gpt.check(require_torch=False, smoke=False)
        self.assertTrue(report["ok"])
        self.assertIn("VOIDASI GPT READINESS", client.gpt.text(report))

    def test_retrieval_and_asi_resources_are_local(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="gate", protocol="worker")
        result = client.retrieval.search("photosynthesis", limit=2)
        self.assertTrue(result["ok"])
        self.assertIn("knowledge", result["sources"])
        self.assertIn("LOCAL RETRIEVAL CONTEXT", client.retrieval.context("photosynthesis", limit=1))
        report = client.asi.audit()
        self.assertTrue(report["ok"])
        self.assertTrue(client.asi.plan())
        self.assertIn("not ASI", client.asi.text(report))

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

    def test_worker_chat_normalizes_mode_and_rejects_unknown(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="gate", protocol="worker")
        result = client.chat("hello", mode="THINK")
        self.assertEqual(result.mode, "deep")
        self.assertEqual(FakeWorker.requests[-1]["body"]["mode"], "deep")
        with self.assertRaises(ValueError):
            client.chat("hello", mode="not-a-mode")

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
            gate_key="worker-only-secret",
            model="gpt-test",
            protocol="openai",
        )
        client.chat("hello", mode="research", user_id="alice")
        request = FakeWorker.requests[-1]
        self.assertEqual(request["path"], "/v1/chat/completions")
        self.assertEqual(request["headers"]["authorization"], "Bearer model-secret")
        self.assertNotIn("x-void-key", request["headers"])
        self.assertNotIn("mode", request["body"])
        self.assertNotIn("user_id", request["body"])

    def test_openai_reasoning_model_uses_completion_tokens(self):
        client = VoidAIClient(
            base_url=self.base_url + "/v1",
            api_key="model-secret",
            model="gpt-5-test",
            protocol="openai",
        )
        client.chat("hello", max_tokens=123)
        body = FakeWorker.requests[-1]["body"]
        self.assertEqual(body["max_completion_tokens"], 123)
        self.assertNotIn("max_tokens", body)
        self.assertNotIn("temperature", body)

    def test_openai_content_part_list_is_joined(self):
        client = VoidAIClient(
            base_url=self.base_url + "/v1",
            api_key="model-secret",
            model="list-model",
            protocol="openai",
        )
        self.assertEqual(client.chat("hello").text, "worker reply")

    def test_worker_capabilities_and_diagnose(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="gate", protocol="worker")
        self.assertEqual(client.worker.capabilities()["tools"], ["time"])
        self.assertTrue(client.worker.diagnose()["ok"])
        self.assertEqual(FakeWorker.requests[-1]["path"], "/diagnose")

    def test_worker_phb_brain_and_vortex(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="gate", protocol="worker")
        self.assertEqual(client.worker.brain()["tick_count"], 4)
        self.assertEqual(FakeWorker.requests[-1]["path"], "/brain")
        vortex = client.worker.vortex(seed="smoke", steps=24, attempts=4)
        self.assertEqual(vortex["vortex"]["portal"], "PORTAL")
        self.assertIn("seed=smoke", FakeWorker.requests[-1]["path"])
        self.assertIn("steps=24", FakeWorker.requests[-1]["path"])

    def test_worker_conversations(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="gate", protocol="worker")
        self.assertEqual(client.conversations.list()["conversations"][0]["id"], "c1")
        saved = client.conversations.save({"id": "c2", "title": "test"})
        self.assertEqual(saved["id"], "c2")
        self.assertEqual(FakeWorker.requests[-1]["body"]["conversation"]["title"], "test")

    def test_conversation_delete_requires_an_id(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="gate", protocol="worker")
        with self.assertRaises(ValueError):
            client.conversations.delete()
        self.assertEqual(FakeWorker.requests, [])

    def test_worker_image_returns_binary(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="gate", protocol="worker")
        result = client.images.generate("a test image")
        self.assertEqual(result.content_type, "image/jpeg")
        self.assertEqual(result.data, b"\xff\xd8test-image")
        self.assertEqual(result.headers.get("X-Image-Provider"), "test-provider")

    def test_worker_protein_and_generic_request(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="gate", protocol="worker")
        self.assertEqual(client.protein.fold("ACDE")["pdb"], "ATOM")
        self.assertEqual(client.request("/capabilities")["version"], "test")

    def test_protein_design_timeout_is_transport_only(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="gate", protocol="worker")
        client.protein.design("target", timeout=5, steps=2)
        request = FakeWorker.requests[-1]
        self.assertEqual(request["path"], "/protein/design")
        self.assertEqual(request["body"]["target"], "target")
        self.assertEqual(request["body"]["steps"], 2)
        self.assertNotIn("timeout", request["body"])

        client.protein.design_llm("target", seed_sequence="ACDE", timeout=5)
        request = FakeWorker.requests[-1]
        self.assertEqual(request["path"], "/protein/design-llm")
        self.assertEqual(request["body"]["seed_sequence"], "ACDE")
        self.assertNotIn("timeout", request["body"])

    def test_empty_image_body_is_rejected(self):
        client = VoidAIClient(
            base_url=self.base_url + "/empty-image", gate_key="gate", protocol="worker",
        )
        with self.assertRaises(VoidAIError):
            client.images.generate("test")

    def test_malformed_message_raises_clean_error(self):
        client = VoidAIClient(base_url=self.base_url + "/malformed-chat",
                              api_key="key", protocol="worker", max_retries=0)
        with self.assertRaises(VoidAIError) as caught:
            client.chat("hi")
        self.assertIn("no message content", str(caught.exception).lower())

    def test_empty_204_response_is_success(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="gate", protocol="worker")
        self.assertEqual(client.request("/empty", method="POST", payload={}), {})

    def test_empty_204_chat_retries_with_clear_error(self):
        client = VoidAIClient(
            base_url=self.base_url + "/empty-chat",
            gate_key="gate",
            protocol="worker",
            max_retries=1,
        )
        before = len(FakeWorker.requests)
        with self.assertRaises(VoidAIError) as caught:
            client.chat("hi")
        self.assertIn("Empty response", str(caught.exception))
        self.assertEqual(caught.exception.status, 204)
        self.assertEqual(len(FakeWorker.requests) - before, 2)

    def test_from_config_uses_saved_credentials(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        with TemporaryDirectory() as directory:
            path = os.path.join(directory, "config.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({"worker_url": self.base_url, "gate_key": "gate",
                           "supabase_token": "supabase"}, handle)
            with patch.dict(os.environ, {"VOIDAI_CONFIG": path}):
                client = VoidAIClient.from_config()
        self.assertEqual(client.protocol, "worker")
        self.assertEqual(client.gate_key, "gate")
        self.assertEqual(client.api_key, "supabase")

    def test_from_config_uses_openai_key_without_worker(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        with TemporaryDirectory() as directory:
            path = os.path.join(directory, "config.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({}, handle)
            env = {
                "VOIDAI_CONFIG": path,
                "VOIDAI_WORKER_URL": "",
                "VOIDAI_SUPABASE_TOKEN": "",
                "OPENAI_API_KEY": "model-secret",
                "OPENAI_BASE_URL": self.base_url,
            }
            with patch.dict(os.environ, env):
                client = VoidAIClient.from_config()
        self.assertEqual(client.protocol, "openai")
        self.assertEqual(client.api_key, "model-secret")
        self.assertEqual(client.base_url, self.base_url)

    def test_from_config_explicit_openai_url_drops_worker_gate_key(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as directory:
            path = os.path.join(directory, "config.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({"worker_url": "https://worker.example",
                           "gate_key": "gate", "supabase_token": "supabase"}, handle)
            env = {
                "VOIDAI_CONFIG": path,
                "OPENAI_API_KEY": "model-secret",
            }
            with patch.dict(os.environ, env):
                client = VoidAIClient.from_config(base_url=self.base_url)
        self.assertEqual(client.protocol, "openai")
        self.assertIsNone(client.gate_key)
        self.assertEqual(client.api_key, "model-secret")

    def test_from_config_openai_override_drops_worker_credentials(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        with TemporaryDirectory() as directory:
            path = os.path.join(directory, "config.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({"worker_url": self.base_url, "gate_key": "gate",
                           "supabase_token": "supabase"}, handle)
            env = {
                "VOIDAI_CONFIG": path,
                "OPENAI_API_KEY": "model-secret",
                "OPENAI_BASE_URL": self.base_url + "/v1",
            }
            with patch.dict(os.environ, env):
                client = VoidAIClient.from_config(protocol="openai")
        self.assertEqual(client.protocol, "openai")
        self.assertEqual(client.base_url, self.base_url + "/v1")
        self.assertEqual(client.api_key, "model-secret")
        self.assertIsNone(client.gate_key)

    def test_cli_api_uses_openai_key_without_worker(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        with TemporaryDirectory() as directory:
            path = os.path.join(directory, "config.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({"gate_key": "gate", "supabase_token": "supabase-secret"}, handle)
            env = {
                "VOIDAI_CONFIG": path,
                "VOIDAI_WORKER_URL": "",
                "VOIDAI_WORKER_KEY": "",
                "VOIDAI_SUPABASE_TOKEN": "",
                "OPENAI_API_KEY": "model-secret",
                "OPENAI_BASE_URL": self.base_url,
            }
            with patch.dict(os.environ, env):
                with redirect_stdout(io.StringIO()) as output:
                    code = main(["api", "/capabilities", "--json"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(output.getvalue())["tools"])
        request = FakeWorker.requests[-1]
        self.assertEqual(request["path"], "/capabilities")
        self.assertEqual(request["headers"]["authorization"], "Bearer model-secret")
        self.assertNotIn("x-void-key", request["headers"])

    def test_health_rejects_openai_protocol(self):
        client = VoidAIClient(base_url=self.base_url, api_key="key", protocol="openai")
        with self.assertRaises(VoidAIError):
            client.health()

    def test_worker_protocol_requires_base_url(self):
        with patch.dict(os.environ, {"VOIDAI_WORKER_URL": "", "VOIDAI_CONFIG": os.devnull}, clear=False):
            with self.assertRaises(VoidAIError):
                VoidAIClient.from_config(protocol="worker")

    def test_rejects_unknown_protocol(self):
        with self.assertRaises(VoidAIError):
            VoidAIClient(base_url=self.base_url, api_key="key", protocol="bogus")

    def test_rejects_plaintext_remote_base_url(self):
        with self.assertRaises(VoidAIError):
            VoidAIClient(base_url="http://example.com", gate_key="secret")

    def test_rejects_base_url_query_and_fragment(self):
        for suffix in ("?token=secret", "#fragment"):
            with self.assertRaises(VoidAIError):
                VoidAIClient(base_url=self.base_url + suffix, gate_key="secret")

    def test_rejects_invalid_port(self):
        with self.assertRaises(VoidAIError):
            VoidAIClient(base_url="https://example.com:not-a-port", gate_key="secret")
        client = VoidAIClient(base_url=self.base_url, gate_key="secret", protocol="worker")
        with self.assertRaises(VoidAIError):
            client.request("http://127.0.0.1:not-a-port/capabilities")

    def test_rejects_cross_origin_absolute_request(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="secret", protocol="worker")
        for url in ("http://127.0.0.1:1/steal", "https://evil.example/steal"):
            with self.assertRaises(VoidAIError):
                client.request(url)
        self.assertEqual(FakeWorker.requests, [])

    def test_rejects_absolute_request_credentials(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="secret", protocol="worker")
        with self.assertRaises(VoidAIError):
            client.request("http://user:pass@127.0.0.1:%d/capabilities" % self.server.server_port)
        self.assertEqual(FakeWorker.requests, [])

    def test_does_not_follow_redirects(self):
        client = VoidAIClient(base_url=self.base_url, gate_key="secret", protocol="worker")
        with self.assertRaises(VoidAIError) as caught:
            client.request("/redirect", method="POST", payload={})
        self.assertEqual(caught.exception.status, 302)
        self.assertEqual([item["path"] for item in FakeWorker.requests], ["/redirect"])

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

    def test_cli_brain_and_vortex(self):
        with redirect_stdout(io.StringIO()) as output:
            code = main(["brain", "--worker-url", self.base_url,
                         "--gate-key", "gate", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["tick_count"], 4)
        self.assertEqual(FakeWorker.requests[-1]["path"], "/brain")

        with redirect_stdout(io.StringIO()) as output:
            code = main(["vortex", "--seed", "smoke", "--steps", "24",
                         "--worker-url", self.base_url, "--gate-key", "gate", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["vortex"]["portal"], "PORTAL")

    def test_cli_capabilities_and_api(self):
        with redirect_stdout(io.StringIO()) as output:
            code = main(["capabilities", "--worker-url", self.base_url,
                         "--gate-key", "gate", "--json"])
        self.assertEqual(code, 0)
        self.assertIn('"tools"', output.getvalue())
        self.assertEqual(FakeWorker.requests[-1]["path"], "/capabilities")

        with redirect_stdout(io.StringIO()) as output:
            code = main(["api", "/diagnose", "--worker-url", self.base_url,
                         "--gate-key", "gate", "--json"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(output.getvalue())["ok"])

    def test_cli_conversations_list(self):
        with redirect_stdout(io.StringIO()) as output:
            code = main(["conversations", "list", "--worker-url", self.base_url,
                         "--gate-key", "gate", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["conversations"][0]["id"], "c1")

    def test_cli_conversations_delete_requires_an_id(self):
        with redirect_stdout(io.StringIO()) as output:
            code = main(["conversations", "delete", "--worker-url", self.base_url,
                         "--gate-key", "gate", "--json"])
        self.assertEqual(code, 2)
        self.assertIn("--id", json.loads(output.getvalue())["error"])
        self.assertEqual(FakeWorker.requests, [])

    def test_cli_chat_subcommand(self):
        with redirect_stdout(io.StringIO()) as output:
            code = main(["chat", "--worker-url", self.base_url,
                         "--gate-key", "gate", "--mode", "research", "--json", "hello"])
        self.assertEqual(code, 0)
        self.assertIn("worker reply", output.getvalue())
        self.assertEqual(FakeWorker.requests[-1]["body"]["mode"], "research")

    def test_cli_image_writes_file(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as directory:
            target = os.path.join(directory, "image.jpg")
            with redirect_stdout(io.StringIO()) as output:
                code = main(["image", "a test image", "--out", target,
                             "--worker-url", self.base_url, "--gate-key", "gate", "--json"])
            self.assertEqual(code, 0)
            with open(target, "rb") as handle:
                self.assertEqual(handle.read(), b"\xff\xd8test-image")
            self.assertEqual(json.loads(output.getvalue())["bytes"], 12)

    def test_cli_image_rejects_out_of_range_dimensions(self):
        with redirect_stdout(io.StringIO()) as output:
            code = main(["image", "a test image", "--width", "10",
                         "--worker-url", self.base_url, "--gate-key", "gate", "--json"])
        self.assertEqual(code, 2)
        self.assertIn("256", json.loads(output.getvalue())["error"])
        self.assertEqual(FakeWorker.requests, [])

    def test_cli_vision_rejects_text_file(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as directory:
            path = os.path.join(directory, "note.txt")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("not an image")
            with redirect_stderr(io.StringIO()) as error:
                code = main(["vision", path, "--worker-url", self.base_url,
                             "--gate-key", "gate"])
        self.assertEqual(code, 3)
        self.assertIn("image", error.getvalue())
        self.assertEqual(FakeWorker.requests, [])


class MessageBudgetTests(unittest.TestCase):
    def test_short_conversation_is_unchanged(self):
        messages = [
            {"role": "system", "content": "system"},
            {"role": "user", "content": "hello"},
        ]
        self.assertEqual(fit_messages(messages), messages)

    def test_oversized_conversation_keeps_system_and_latest_turn(self):
        messages = [
            {"role": "system", "content": "s" * 5000},
            {"role": "user", "content": "old " * 500},
            {"role": "assistant", "content": "older reply " * 500},
            {"role": "user", "content": "latest " * 500},
        ]
        fitted = fit_messages(messages, budget=6000, max_message_chars=5000)
        self.assertLessEqual(sum(len(item["content"]) for item in fitted), 6000)
        self.assertEqual(fitted[0]["role"], "system")
        self.assertEqual(fitted[-1]["role"], "user")
        self.assertTrue(fitted[-1]["content"].endswith("latest "))

    def test_single_huge_turn_is_clipped_not_dropped(self):
        fitted = fit_messages(
            [{"role": "user", "content": "a" * 2000}],
            budget=500, max_message_chars=2000,
        )
        self.assertEqual(len(fitted), 1)
        self.assertLessEqual(len(fitted[0]["content"]), 500)
        self.assertIn("chars trimmed", fitted[0]["content"])
