"""Tests for the deterministic functional-analog layer."""

import ast
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import bot_cli, chat, commands, config, consciousness, continuity, functional_analogs, mindstate, nora, predict


class FunctionalAnalogTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="voidai-analogs-")
        self.env = patch.dict(os.environ, {"VOIDAI_HOME": self.home})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.home, ignore_errors=True)

    def test_report_is_deterministic_and_has_all_blocks(self):
        first = functional_analogs.report(user="alice")
        second = functional_analogs.report(user="alice")
        self.assertEqual(first, second)
        self.assertEqual(first["digest"], second["digest"])
        self.assertTrue(first["deterministic"])
        self.assertEqual(
            set(first["blocks"]),
            {
                "self_model_analog", "affect_analog", "forecast_analog",
                "resource_analog", "continuity_analog", "digital_twin_analog",
            },
        )

    def test_every_block_carries_a_non_claim_boundary(self):
        report = functional_analogs.report(user="alice")
        for name, block in report["blocks"].items():
            self.assertIn("claim", block, name)
            self.assertIn("not", block, name)
            self.assertTrue(block["claim"], name)
            self.assertTrue(block["not"], name)
        self.assertIn("not sentience", report["not"])
        self.assertIn("not precognition", report["not"])
        self.assertIn("not a human mind clone", report["not"])

    def test_affect_bounds(self):
        block = functional_analogs.affect_analog(user="alice")
        self.assertGreaterEqual(block["valence"], -1.0)
        self.assertLessEqual(block["valence"], 1.0)
        self.assertGreaterEqual(block["arousal"], 0.0)
        self.assertLessEqual(block["arousal"], 1.0)
        self.assertIn("not feelings", " ".join(block["not"]).lower())

    def test_forecast_is_estimation_not_precognition(self):
        block = functional_analogs.forecast_analog(user="alice")
        self.assertIn("not precognition", " ".join(block["not"]).lower())
        self.assertIn("forecast", block["claim"].lower())
        self.assertIn("branch_actions", block)

    def test_resource_is_budget_not_physical_energy(self):
        block = functional_analogs.resource_analog()
        self.assertIn("not physical energy", " ".join(block["not"]).lower())
        self.assertIn("budget", block["claim"].lower())
        self.assertGreaterEqual(block["workspace_slots"], 1)
        self.assertGreaterEqual(block["replay_turns"], 1)

    def test_continuity_uses_workspace_digest_and_gate(self):
        consciousness.cycle("help me plan the release", user="alice", goal="ship")
        block = functional_analogs.continuity_analog(user="alice")
        self.assertEqual(len(block["workspace_digest"]), 64)
        self.assertIn(block["gate"], consciousness.GATE_DECISIONS)
        self.assertIn("not a copy of a person", " ".join(block["not"]).lower())

    def test_digital_twin_requires_consent_and_is_not_a_clone(self):
        block = functional_analogs.digital_twin_analog(user="alice")
        self.assertTrue(block["requires_explicit_consent"])
        self.assertIn("consented", block["claim"].lower())
        self.assertIn("not a human mind clone", " ".join(block["not"]).lower())

    def test_report_is_read_only(self):
        functional_analogs.report(user="alice")
        self.assertFalse(nora._path("alice").exists())
        self.assertFalse(consciousness._path("alice").exists())
        self.assertFalse(continuity._path("alice").exists())
        self.assertFalse(mindstate._path("alice").exists())
        self.assertFalse((config.user_dir("alice") / "predictions.json").exists())

    def test_context_is_bounded_and_disclosed(self):
        text = functional_analogs.context(user="alice")
        self.assertLessEqual(len(text), functional_analogs.MAX_CONTEXT)
        self.assertIn("FUNCTIONAL ANALOGS", text)
        self.assertIn("not a feeling", text)
        self.assertIn("not precognition", text)
        self.assertIn("not a mind clone", text)

    def test_chat_command_short_circuits_analogs(self):
        reply = chat.answer(user_text="@analogs", user_id="analog")
        self.assertIn("FUNCTIONAL ANALOGS", reply)
        self.assertIn("not sentience", reply)
        self.assertIn("not precognition", reply)

    def test_cli_json_reports_all_blocks(self):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            code = commands.run("analogs", ["--json", "--user", "alice"])
        self.assertEqual(code, 0)
        report = json.loads(stream.getvalue())
        self.assertEqual(report["layer"], functional_analogs.LAYER)
        self.assertIn("self_model_analog", report["blocks"])
        self.assertIn("not a human mind clone", report["not"])

    def test_help_lists_analogs(self):
        self.assertIn("@analogs", chat.HELP_TEXT)
        self.assertIn("analogs", commands.HELP)
        self.assertIn("/analogs", bot_cli.HELP)

    def test_bot_command_renders_report(self):
        class FakeBot:
            user_id = "alice"

        shell = bot_cli.BotShell(FakeBot(), color=False)
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            self.assertTrue(shell._cmd_analogs(""))
        self.assertIn("FUNCTIONAL ANALOGS", stream.getvalue())
        self.assertIn("not sentience", stream.getvalue())

    def test_source_has_no_network_or_auth_imports(self):
        source = Path(functional_analogs.__file__).read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        blocked = {
            "urllib", "socket", "http", "requests", "ssl", "sdk", "llm",
            "supabase", "worker",
        }
        self.assertFalse(imported & blocked, imported & blocked)
        for marker in (
            "VOIDAI_KEY", "X-VOID-KEY", "VOIDAI_SERVER_TOKEN",
            "VOIDAI_BACKEND_TOKEN", "SUPABASE_ANON_KEY",
            "SUPABASE_SERVICE_ROLE_KEY",
        ):
            self.assertNotIn(marker, source)


if __name__ == "__main__":
    unittest.main()
