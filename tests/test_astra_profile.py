"""Tests for the shared VOIDAI Astra profile and SDK surface."""

import os
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import ChatResult, VoidAIClient, astra
from voidai import commands


class AstraProfileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {
            "VOIDAI_CONFIG": os.path.join(self.tmp.name, "config.json"),
            "VOIDAI_ASTRA_URL": "https://voidai-gpt.jacoboliverrevellangel.workers.dev",
            "VOIDAI_ASTRA_MODEL": "voidai-gpt",
            "VOIDAI_ASTRA_KEY": "test-astra-key",
        }, clear=False)
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_prompt_includes_identity_and_active_mode(self):
        prompt = astra.system_prompt("deep")
        self.assertIn("VOIDAI Astra", prompt)
        self.assertIn("ACTIVE MODE: deep", prompt)
        self.assertIn("Reason step by step", prompt)
        self.assertIn("Answer contract", prompt)
        self.assertIn("Every user turn gets a response", prompt)

    def test_from_astra_uses_worker_protocol(self):
        client = VoidAIClient.from_astra()
        self.assertEqual(client.protocol, "worker")
        self.assertEqual(client.model, "voidai-gpt")
        self.assertEqual(client.gate_key, "test-astra-key")
        self.assertTrue(hasattr(client, "astra"))

    def test_from_astra_worker_chat_uses_v1_route(self):
        client = VoidAIClient.from_astra()
        self.assertEqual(
            client._chat_url(),
            "https://voidai-gpt.jacoboliverrevellangel.workers.dev/v1/chat/completions",
        )

    def test_main_worker_chat_stays_on_root(self):
        client = VoidAIClient(
            base_url="https://void-ai-proxy.jacoboliverrevellangel.workers.dev",
            gate_key="test",
            protocol="worker",
        )
        self.assertEqual(
            client._chat_url(),
            "https://void-ai-proxy.jacoboliverrevellangel.workers.dev",
        )

    def test_from_astra_accepts_huggingface_endpoint(self):
        client = VoidAIClient.from_astra(
            base_url="https://abc123.endpoints.huggingface.cloud",
            model="voidai-astra",
        )
        self.assertEqual(client.protocol, "openai")
        self.assertEqual(client.base_url, "https://abc123.endpoints.huggingface.cloud/v1")
        self.assertEqual(client.model, "voidai-astra")

    def test_openai_astra_chat_injects_system_prompt(self):
        client = VoidAIClient(
            base_url="http://127.0.0.1:9/v1",
            api_key="test",
            model="voidai-astra",
            protocol="openai",
        )
        captured = {}

        def fake_create(messages, **kwargs):
            captured["messages"] = messages
            captured["kwargs"] = kwargs
            return ChatResult(text="ok", model="voidai-astra")

        client.chat.create = fake_create
        result = client.astra.chat("hello", mode="companion")
        self.assertEqual(result.text, "ok")
        self.assertEqual(captured["messages"][0]["role"], "system")
        self.assertIn("ACTIVE MODE: companion", captured["messages"][0]["content"])

    def test_worker_astra_chat_passes_mode_and_user(self):
        client = VoidAIClient(
            base_url="https://example.workers.dev",
            gate_key="test",
            model="voidai-gpt",
            protocol="worker",
        )
        captured = {}

        def fake_create(messages, **kwargs):
            captured.update(kwargs)
            return ChatResult(text="ok", mode=kwargs.get("mode"), model="voidai-gpt")

        client.chat.create = fake_create
        result = client.astra.chat("hello", mode="research", user_id="alice")
        self.assertEqual(result.mode, "research")
        self.assertEqual(captured["mode"], "research")
        self.assertEqual(captured["user_id"], "alice")


class AstraCommandTests(unittest.TestCase):
    def test_status_and_chat_commands(self):
        class FakeAstra:
            def __init__(self):
                self.astra = self

            def status(self):
                return {"status": "ok", "version": "test", "base_model": "gpt-oss-20b"}

            def capabilities(self):
                return {"modes": ["fast"]}

            def models(self):
                return {"data": [{"id": "voidai-gpt"}]}

            def chat(self, messages, mode="companion", user_id=None, **kwargs):
                return ChatResult(text="astra reply", mode=mode, model="voidai-gpt")

        with patch.object(commands.VoidAIClient, "from_astra", return_value=FakeAstra()):
            self.assertEqual(commands.cmd_astra(["status"]), 0)
            self.assertEqual(commands.cmd_astra(["chat", "hello", "--mode", "deep"]), 0)


if __name__ == "__main__":
    unittest.main()
