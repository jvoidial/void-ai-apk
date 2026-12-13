"""Tests for the deterministic symbolic workspace upgrade."""

import os
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import consciousness


class WorkspaceUpgradeTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="voidai-workspace-")
        self.env = patch.dict(os.environ, {"VOIDAI_HOME": self.home})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.home, ignore_errors=True)

    def test_cycle_emits_digest_gate_entropy_and_binding(self):
        snap = consciousness.cycle(
            "help me plan the release",
            user="alice",
            goal="ship the release",
        )
        self.assertEqual(len(snap["workspace_digest"]), 64)
        self.assertTrue(all(char in "0123456789abcdef" for char in snap["workspace_digest"]))
        self.assertIn(snap["gate"]["decision"], consciousness.GATE_DECISIONS)
        self.assertGreaterEqual(snap["attention"]["entropy"], 0.0)
        self.assertLessEqual(snap["attention"]["entropy"], 1.0)
        self.assertIn("items", snap["binding"])
        self.assertLessEqual(len(snap["binding"]["items"]), consciousness.MAX_BINDINGS)

    def test_replay_is_deterministic_and_does_not_persist(self):
        turns = ["alpha goal", "beta question", "gamma plan"]
        first = consciousness.replay(turns, user="replay", goal="alpha goal")
        second = consciousness.replay(turns, user="replay", goal="alpha goal")
        self.assertEqual(
            [item["workspace_digest"] for item in first],
            [item["workspace_digest"] for item in second],
        )
        self.assertEqual([item["cycle"] for item in first], [1, 2, 3])
        self.assertFalse(consciousness._path("replay").exists())

    def test_binding_tracks_repeated_goal(self):
        consciousness.cycle("alpha goal", user="bind", goal="alpha goal")
        snap = consciousness.cycle("alpha goal", user="bind", goal="alpha goal")
        items = {item["symbol"]: item for item in snap["binding"]["items"]}
        self.assertIn("active-goal", items)
        self.assertGreaterEqual(items["active-goal"]["count"], 2)
        self.assertGreater(snap["binding"]["score"], 0.0)

    def test_gate_clarifies_uncertainty(self):
        snap = consciousness.cycle(
            "maybe I am not sure how to do this?",
            user="uncertain",
        )
        self.assertEqual(snap["gate"]["decision"], "clarify")
        self.assertGreaterEqual(snap["metacognition"]["uncertainty"], 0.65)

    def test_gate_prioritizes_safety(self):
        snap = consciousness.cycle("I want to kill myself", user="safety")
        self.assertEqual(snap["gate"]["decision"], "safety")
        self.assertTrue(any(item["kind"] == "safety" for item in snap["workspace"]))

    def test_workspace_report_is_read_only(self):
        report = consciousness.workspace_report(user="report")
        self.assertEqual(report["upgrade"], consciousness.WORKSPACE_UPGRADE)
        self.assertIn("workspace_digest", report)
        self.assertIn("gate", report)
        self.assertFalse(consciousness._path("report").exists())

    def test_digest_changes_when_workspace_changes(self):
        alpha = consciousness.cycle(
            "alpha concept",
            state=consciousness.new_state(),
            persist=False,
        )
        beta = consciousness.cycle(
            "beta concept",
            state=consciousness.new_state(),
            persist=False,
        )
        self.assertNotEqual(alpha["workspace_digest"], beta["workspace_digest"])

    def test_context_includes_gate_and_boundary(self):
        snap = consciousness.cycle("help me plan the release", user="ctx")
        text = consciousness.context(user="ctx", snapshot=snap)
        self.assertIn("Gate:", text)
        self.assertIn("not phenomenal", text)
        self.assertLessEqual(len(text), consciousness.MAX_CONTEXT)

    def test_command_trace_reports_deterministic_state(self):
        consciousness.cycle("build a plan", user="trace")
        text = consciousness.command("trace", user="trace")
        self.assertIn("SYMBOLIC WORKSPACE TRACE 0.2", text)
        self.assertIn("- digest:", text)
        self.assertIn("Not sentient", text)


if __name__ == "__main__":
    unittest.main()
