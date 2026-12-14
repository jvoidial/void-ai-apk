"""Model catalog parity with the mobile UI and Worker routing."""

import json
import os
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import phb
from voidai.bot import BOT_MODES, VoidBot
from voidai.cli import main
from voidai.models import (
    CONSENSUS_MODELS,
    DEFAULT_CHAT_MODEL,
    IMAGE_MODELS,
    REMOTE_MODELS,
    VISION_GEMINI_MODELS,
    VISION_GROQ_MODELS,
    VISION_OPENROUTER_MODELS,
    WORKERS_AI_VISION_MODELS,
)


class ModelCatalogTests(unittest.TestCase):
    def test_bot_exposes_all_mobile_modes(self):
        self.assertEqual(BOT_MODES, tuple(phb.MODES))
        self.assertEqual(len(BOT_MODES), 11)

    def test_catalog_matches_worker_routing(self):
        with open(os.path.join(ROOT, "cloudflare-worker", "worker.js"), encoding="utf-8") as handle:
            worker = handle.read()
        self.assertIn(DEFAULT_CHAT_MODEL, worker)
        for model in IMAGE_MODELS:
            self.assertIn(model, worker)
        for model in CONSENSUS_MODELS:
            self.assertIn(model, worker)
        for model in (
            VISION_GROQ_MODELS + VISION_OPENROUTER_MODELS + VISION_GEMINI_MODELS
            + WORKERS_AI_VISION_MODELS
        ):
            self.assertIn(model, worker)

    def test_cli_models_json(self):
        output = StringIO()
        with redirect_stdout(output):
            code = main(["models", "--json"])
        self.assertEqual(code, 0)
        data = json.loads(output.getvalue())
        self.assertEqual(data["bot_modes"], list(phb.MODES))
        self.assertEqual(data["image_models"], list(IMAGE_MODELS))
        self.assertEqual(data["routing"]["primary"], DEFAULT_CHAT_MODEL)
        self.assertEqual(data["remote_models"], REMOTE_MODELS)

    def test_remote_models_are_remote_only(self):
        entry = REMOTE_MODELS["deepseek-v4.1-flash-1214"]
        self.assertEqual(entry["id"], "deepseek-ai/DeepSeek-V4.1-Flash-1214")
        self.assertEqual(entry["license"], "MIT")
        self.assertTrue(entry["remote_only"])
        self.assertIn("unchanged", entry["weightless"])
        self.assertGreater(entry["context_tokens"], 1000000)

    def test_cli_models_lists_remote_models(self):
        output = StringIO()
        with redirect_stdout(output):
            code = main(["models"])
        self.assertEqual(code, 0)
        self.assertIn("REMOTE:", output.getvalue())
        self.assertIn("deepseek-v4.1-flash-1214", output.getvalue())

    def test_bot_accepts_every_mode(self):
        bot = VoidBot(client=None, mode="fast")
        for mode in BOT_MODES:
            bot.set_mode(mode)
            self.assertEqual(bot.mode, mode)


if __name__ == "__main__":
    unittest.main()


class ChatGPTBrainConfigTests(unittest.TestCase):
    def test_bad_numeric_config_values_fall_back(self):
        import tempfile
        from voidai.chatgpt_brain import ChatGPTBrain

        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump({
                "model": "gpt-4.1",
                "max_tokens": "not-a-number",
                "temperature": "hot",
            }, handle)
            path = handle.name
        try:
            brain = ChatGPTBrain(path)
            self.assertEqual(brain.model, "gpt-4.1")
            self.assertEqual(brain.max_tokens, 2048)
            self.assertEqual(brain.temperature, 0.7)
        finally:
            os.unlink(path)

    def test_numeric_config_values_are_clamped(self):
        import tempfile
        from voidai.chatgpt_brain import ChatGPTBrain

        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump({"max_tokens": 999999, "temperature": -3}, handle)
            path = handle.name
        try:
            brain = ChatGPTBrain(path)
            self.assertEqual(brain.max_tokens, 32768)
            self.assertEqual(brain.temperature, 0.0)
        finally:
            os.unlink(path)
