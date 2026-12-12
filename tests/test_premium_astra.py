"""Tests for opt-in GPT-6.3 Astra API access."""

import http.server
import json
import os
import pathlib
import shutil
import socketserver
import subprocess
import sys
import tempfile
import textwrap
import threading
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import premium
from voidai.llm import LLMClient, _chat_payload
from voidai.sdk import VoidAIClient


class PremiumConfigTests(unittest.TestCase):
    def test_defaults_are_disabled_and_do_not_copy_weights(self):
        with patch.dict(os.environ, {}, clear=False):
            for key in (
                "VOIDAI_PREMIUM_ENABLED",
                "VOIDAI_PREMIUM_MODEL",
                "VOIDAI_PREMIUM_MAX_OUTPUT_TOKENS",
                "VOIDAI_PREMIUM_REASONING_EFFORT",
            ):
                os.environ.pop(key, None)
            data = premium.describe()
        self.assertFalse(data["enabled"])
        self.assertEqual(data["model"], "openai/gpt-6.3-astra")
        self.assertFalse(data["capabilities"]["weights"])
        self.assertFalse(data["capabilities"]["training_data"])
        self.assertFalse(data["capabilities"]["distillation"])
        self.assertIn("no weights", data["boundary"])

    def test_env_overrides_are_bounded(self):
        with patch.dict(os.environ, {
            "VOIDAI_PREMIUM_ENABLED": "1",
            "VOIDAI_PREMIUM_MAX_OUTPUT_TOKENS": "999999",
            "VOIDAI_PREMIUM_REASONING_EFFORT": "high",
        }, clear=False):
            self.assertTrue(premium.enabled())
            self.assertEqual(premium.max_output_tokens(), 128000)
            self.assertEqual(premium.reasoning_effort(), "high")
        with patch.dict(os.environ, {
            "VOIDAI_PREMIUM_REASONING_EFFORT": "not-a-level",
        }, clear=False):
            self.assertEqual(premium.reasoning_effort(), "medium")

    def test_request_options_include_reasoning_and_cap(self):
        with patch.dict(os.environ, {
            "VOIDAI_PREMIUM_MODEL": "openai/gpt-6.3-astra",
            "VOIDAI_PREMIUM_MAX_OUTPUT_TOKENS": "4096",
            "VOIDAI_PREMIUM_REASONING_EFFORT": "low",
        }, clear=False):
            opts = premium.request_options()
        self.assertEqual(opts["model"], "openai/gpt-6.3-astra")
        self.assertEqual(opts["max_tokens"], 4096)
        self.assertEqual(opts["reasoning_effort"], "low")
        self.assertTrue(premium.is_premium_model("openai/gpt-6.3-astra"))
        self.assertTrue(premium.is_premium_model("openai/gpt-6.3-astra:batch"))
        self.assertFalse(premium.is_premium_model("openai/gpt-oss-120b"))


class PremiumPayloadTests(unittest.TestCase):
    def test_optional_fields_are_absent_by_default(self):
        payload = _chat_payload(
            "openai/gpt-6.3-astra",
            [{"role": "user", "content": "hi"}],
            128,
            0.2,
        )
        for key in ("reasoning_effort", "response_format", "tools", "tool_choice", "verbosity"):
            self.assertNotIn(key, payload)

    def test_optional_fields_are_forwarded(self):
        tools = [{"type": "function", "function": {"name": "lookup"}}]
        payload = _chat_payload(
            "openai/gpt-6.3-astra",
            [{"role": "user", "content": "hi"}],
            128,
            0.2,
            reasoning_effort="high",
            response_format={"type": "json_object"},
            tools=tools,
            tool_choice="auto",
            verbosity="low",
        )
        self.assertEqual(payload["reasoning_effort"], "high")
        self.assertEqual(payload["response_format"], {"type": "json_object"})
        self.assertEqual(payload["tools"], tools)
        self.assertEqual(payload["tool_choice"], "auto")
        self.assertEqual(payload["verbosity"], "low")


class PremiumToolCallTests(unittest.TestCase):
    def test_sdk_returns_tool_calls_without_content(self):
        client = VoidAIClient(
            base_url="https://example.workers.dev",
            gate_key="test",
            model="openai/gpt-6.3-astra",
            protocol="worker",
        )

        def fake_request(*args, **kwargs):
            return {
                "choices": [{
                    "message": {
                        "role": "assistant",
                        "tool_calls": [{
                            "id": "call_1",
                            "type": "function",
                            "function": {"name": "lookup", "arguments": "{}"},
                        }],
                    },
                }],
                "model_used": "openai/gpt-6.3-astra",
            }, 200

        client._request_with_status = fake_request
        result = client.chat(
            [{"role": "user", "content": "use a tool"}],
            tools=[{"type": "function", "function": {"name": "lookup"}}],
            tool_choice="auto",
        )
        self.assertEqual(result.text, "")
        self.assertEqual(result.tool_calls[0]["function"]["name"], "lookup")
        self.assertEqual(result.model, "openai/gpt-6.3-astra")


class PremiumClientTests(unittest.TestCase):
    def test_client_sends_premium_options_and_larger_budget(self):
        captured = {}

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("content-length", "0"))
                captured["body"] = json.loads(self.rfile.read(length).decode("utf-8"))
                data = json.dumps({
                    "model": "openai/gpt-6.3-astra",
                    "choices": [{"message": {"role": "assistant", "content": "ok"}}],
                }).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        server = socketserver.TCPServer(("127.0.0.1", 0), Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            client = LLMClient(
                api_key="test",
                base_url="http://127.0.0.1:%d/v1" % port,
                model="openai/gpt-6.3-astra",
            )
            reply = client.chat(
                [{"role": "user", "content": "hi"}],
                max_tokens=2048,
                reasoning_effort="high",
                response_format={"type": "json_object"},
                tools=[{"type": "function", "function": {"name": "lookup"}}],
                tool_choice="auto",
                verbosity="low",
                budget=250000,
                max_message_chars=200000,
            )
        finally:
            server.shutdown()
            server.server_close()

        self.assertEqual(reply, "ok")
        body = captured["body"]
        self.assertEqual(body["model"], "openai/gpt-6.3-astra")
        self.assertEqual(body["reasoning_effort"], "high")
        self.assertEqual(body["response_format"], {"type": "json_object"})
        self.assertEqual(body["tool_choice"], "auto")
        self.assertEqual(body["verbosity"], "low")
        self.assertEqual(body["tools"][0]["function"]["name"], "lookup")

    def test_premium_budget_keeps_a_long_single_turn(self):
        captured = {}
        long_text = "x" * 200000

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("content-length", "0"))
                captured["body"] = json.loads(self.rfile.read(length).decode("utf-8"))
                data = json.dumps({
                    "choices": [{"message": {"role": "assistant", "content": "ok"}}],
                }).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        server = socketserver.TCPServer(("127.0.0.1", 0), Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with patch.dict(os.environ, {
                "VOIDAI_PREMIUM_ENABLED": "1",
                "VOIDAI_PREMIUM_MAX_INPUT_CHARS": "250000",
            }, clear=False):
                client = LLMClient(
                    api_key="test",
                    base_url="http://127.0.0.1:%d/v1" % port,
                    model="openai/gpt-6.3-astra",
                )
                self.assertEqual(client.chat([{"role": "user", "content": long_text}]), "ok")
        finally:
            server.shutdown()
            server.server_close()

        self.assertEqual(len(captured["body"]["messages"][0]["content"]), len(long_text))


class WorkerPremiumTests(unittest.TestCase):
    def _run_worker(self, response_message, request_body):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")

        captured = {}

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("content-length", "0"))
                captured["body"] = json.loads(self.rfile.read(length).decode("utf-8"))
                data = json.dumps({
                    "model": "openai/gpt-6.3-astra",
                    "choices": [{"message": response_message}],
                }).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        server = socketserver.TCPServer(("127.0.0.1", 0), Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        temp_dir = pathlib.Path(tempfile.mkdtemp(prefix="voidai-premium-test-"))
        try:
            worker_copy = temp_dir / "worker.mjs"
            shutil.copy(ROOT / "cloudflare-worker" / "worker.js", worker_copy)
            script = temp_dir / "run.mjs"
            script.write_text(
                textwrap.dedent(
                    f"""
                    import worker from {json.dumps(worker_copy.as_uri())};
                    const env = {{
                      VOIDAI: 'gate',
                      OPENROUTER_API_KEY: 'test-key',
                      OPENROUTER_BASE_URL: 'http://127.0.0.1:{port}',
                      PREMIUM_ENABLED: '1',
                      PREMIUM_MODEL: 'openai/gpt-6.3-astra',
                      PREMIUM_MAX_OUTPUT_TOKENS: '4096'
                    }};
                    const res = await worker.fetch(new Request('https://worker.test/', {{
                      method: 'POST',
                      headers: {{
                        'Content-Type': 'application/json',
                        'X-VOID-KEY': 'gate'
                      }},
                      body: JSON.stringify({json.dumps(request_body)})
                    }}), env, {{ waitUntil() {{}} }});
                    console.log(JSON.stringify({{status: res.status, body: await res.json()}}));
                    """
                ),
                encoding="utf-8",
            )
            result = subprocess.run(
                [node, str(script)],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout), captured
        finally:
            server.shutdown()
            server.server_close()
            shutil.rmtree(temp_dir, ignore_errors=True)

    def test_worker_premium_request_uses_openrouter_model(self):
        output, captured = self._run_worker(
            {"role": "assistant", "content": "premium reply"},
            {
                "premium": True,
                "mode": "deep",
                "max_tokens": 99999,
                "reasoning_effort": "high",
                "response_format": {"type": "json_object"},
                "tools": [{"type": "function", "function": {"name": "lookup"}}],
                "tool_choice": "auto",
                "verbosity": "low",
                "messages": [{"role": "user", "content": "hello"}],
            },
        )

        self.assertEqual(output["status"], 200)
        self.assertEqual(output["body"]["choices"][0]["message"]["content"], "premium reply")
        body = captured["body"]
        self.assertEqual(body["model"], "openai/gpt-6.3-astra")
        self.assertEqual(body["reasoning_effort"], "high")
        self.assertEqual(body["response_format"], {"type": "json_object"})
        self.assertEqual(body["tool_choice"], "auto")
        self.assertEqual(body["verbosity"], "low")
        self.assertEqual(body["max_tokens"], 4096)
        self.assertEqual(body["tools"][0]["function"]["name"], "lookup")

    def test_worker_returns_tool_calls_without_text(self):
        tool_calls = [{
            "id": "call_1",
            "type": "function",
            "function": {"name": "lookup", "arguments": "{}"},
        }]
        output, _ = self._run_worker(
            {"role": "assistant", "tool_calls": tool_calls},
            {
                "premium": True,
                "mode": "deep",
                "tools": [{"type": "function", "function": {"name": "lookup"}}],
                "tool_choice": "auto",
                "messages": [{"role": "user", "content": "use a tool"}],
            },
        )
        self.assertEqual(output["status"], 200)
        self.assertEqual(
            output["body"]["choices"][0]["message"]["tool_calls"][0]["function"]["name"],
            "lookup",
        )


if __name__ == "__main__":
    unittest.main()
