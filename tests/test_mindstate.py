"""Tests for the bounded POMDP/HMM mind-state layer."""

import ast
import json
import os
import shutil
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import bot, config, consciousness, features, mindstate, models, nora, phb


class MindStateTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="voidai-mindstate-")
        self.env = patch.dict(os.environ, {"VOIDAI_HOME": self.home, "VOIDAI_USER": "tester"})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.home, ignore_errors=True)

    def test_default_model_is_stochastic(self):
        model = mindstate.DEFAULT_MODEL
        self.assertEqual(model.states, ("idle", "attend", "act"))
        self.assertAlmostEqual(sum(model.prior), 1.0)
        for action_index, action in enumerate(model.actions):
            for row in model.transition[action_index]:
                self.assertAlmostEqual(sum(row), 1.0, msg=action)
        for state, row in zip(model.states, model.emission):
            self.assertAlmostEqual(sum(row), 1.0, msg=state)

    def test_belief_update_is_normalized_and_responds_to_signal(self):
        model = mindstate.DEFAULT_MODEL
        before = model.prior
        after = mindstate.update(before, model, "signal", "focus")
        self.assertAlmostEqual(sum(after), 1.0)
        self.assertGreater(after[model.states.index("attend")], before[model.states.index("attend")])
        self.assertTrue(0.0 <= mindstate.coherence(after) <= 1.0)
        self.assertTrue(0.0 <= mindstate.concentration(after) <= 1.0)

    def test_unknown_action_and_observation_raise(self):
        model = mindstate.DEFAULT_MODEL
        with self.assertRaises(ValueError):
            mindstate.predict(model.prior, model, "teleport")
        with self.assertRaises(ValueError):
            mindstate.update(model.prior, model, "telepathy", "focus")

    def test_train_learns_a_model_and_round_trips(self):
        episodes = [
            {
                "states": ["idle", "attend", "attend", "act"],
                "observations": ["quiet", "signal", "signal", "novel"],
                "actions": ["wait", "focus", "focus"],
            },
            {
                "states": ["idle", "attend", "act"],
                "observations": ["quiet", "signal", "novel"],
                "actions": ["focus", "focus"],
            },
        ]
        model = mindstate.train(episodes, smoothing=0.1)
        self.assertEqual(model.states, ("idle", "attend", "act"))
        self.assertEqual(model.observations, ("quiet", "signal", "novel"))
        self.assertEqual(model.actions, ("wait", "focus"))
        for action_index in range(len(model.actions)):
            for row in model.transition[action_index]:
                self.assertAlmostEqual(sum(row), 1.0)
        path = Path(self.home) / "model.json"
        mindstate.save_model(model, path)
        loaded = mindstate.load_model(path)
        self.assertEqual(loaded.states, model.states)
        self.assertEqual(loaded.transition, model.transition)

    def test_train_from_jsonl(self):
        path = Path(self.home) / "episodes.jsonl"
        rows = [
            {
                "states": ["idle", "act"],
                "observations": ["quiet", "novel"],
                "actions": ["move"],
            },
            {
                "states": ["idle", "attend", "act"],
                "observations": ["quiet", "signal", "novel"],
                "actions": ["focus", "focus"],
            },
        ]
        path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
        model = mindstate.train_from_jsonl(path)
        self.assertIn("move", model.actions)
        self.assertIn("focus", model.actions)

    def test_cycle_accepts_a_trained_model_with_other_states(self):
        model = mindstate.train(
            [
                {
                    "states": ["sleep", "work", "work", "sleep"],
                    "observations": ["dark", "light", "light", "dark"],
                    "actions": ["switch", "switch", "switch"],
                }
            ]
        )
        report = mindstate.cycle(
            user="trained",
            observation="light",
            action="switch",
            model=model,
        )
        self.assertEqual(set(report["belief"]), {"sleep", "work"})
        self.assertAlmostEqual(sum(report["belief"].values()), 1.0, places=3)
        loaded = mindstate.load_state("trained", model=model)
        self.assertEqual(len(loaded["belief"]), 2)

    def test_branch_covers_every_action(self):
        branches = mindstate.branch(
            mindstate.DEFAULT_MODEL,
            mindstate.DEFAULT_MODEL.prior,
            steps=2,
        )
        self.assertEqual(set(branches), set(mindstate.DEFAULT_MODEL.actions))
        for item in branches.values():
            self.assertAlmostEqual(sum(item["belief"].values()), 1.0, places=3)
            self.assertTrue(0.0 <= item["coherence"] <= 1.0)

    def test_cycle_persists_only_mindstate(self):
        report = mindstate.cycle(user="alice", observation="signal", action="focus")
        path = config.user_dir("alice") / "mindstate.json"
        self.assertTrue(path.exists())
        if os.name != "nt":
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertEqual(report["history"], 1)
        self.assertEqual(report["last"]["action"], "focus")
        self.assertIn("Not sentient", report["disclosure"])
        self.assertFalse(nora._path("alice").exists())
        self.assertFalse(consciousness._path("alice").exists())
        self.assertFalse(config.state_path("alice").exists())

    def test_user_is_sanitized(self):
        report = mindstate.cycle(user="../../evil", observation="quiet", action="wait")
        path = config.user_dir("../../evil") / "mindstate.json"
        self.assertTrue(path.exists())
        self.assertNotIn("..", path.parts)
        self.assertEqual(report["user"], "evil")

    def test_context_is_bounded_and_disclosed(self):
        text = mindstate.context(user="alice")
        self.assertLessEqual(len(text), mindstate.MAX_CONTEXT)
        self.assertIn("[MINDSTATE]", text)
        self.assertIn("Not sentient", text)
        self.assertIn("branches:", text)

    def test_symbolic_snapshot_reads_without_writing_other_layers(self):
        report = mindstate.symbolic_snapshot(user="alice")
        self.assertEqual(report["symbolic"], True)
        for key in (
            "phb", "consciousness", "continuity", "resonance",
            "metrics", "geometry", "vitruvian", "thresholds", "alice",
        ):
            self.assertIn(key, report)
        self.assertFalse(nora._path("alice").exists())
        self.assertFalse(consciousness._path("alice").exists())
        self.assertFalse(config.state_path("alice").exists())

    def test_vitruvian_state_is_deterministic_and_read_only(self):
        first = mindstate.vitruvian_state(user="alice")
        second = mindstate.vitruvian_state(user="alice")
        self.assertEqual(first, second)
        self.assertEqual(first["digest"], second["digest"])
        self.assertEqual(len(first["layers"]), 6)
        self.assertIn("coherence", first["mindstate"])
        self.assertIn("light_ratio", first["geometry"])
        self.assertIn("veil", first["thresholds"])
        self.assertFalse(nora._path("alice").exists())
        self.assertFalse(consciousness._path("alice").exists())
        self.assertFalse(config.state_path("alice").exists())

    def test_deterministic_report_combines_the_symbolic_stack(self):
        report = mindstate.deterministic_report(user="alice")
        self.assertTrue(report["deterministic"])
        for key in ("mindstate", "vitruvian", "symbolic", "digest"):
            self.assertIn(key, report)
        again = mindstate.deterministic_report(user="alice")
        self.assertEqual(report["digest"], again["digest"])
        self.assertEqual(
            set(report["vitruvian"]["layers"]),
            set(report["symbolic"]["vitruvian"]["layers"]),
        )

    def test_source_has_no_network_or_auth_imports(self):
        source = Path(mindstate.__file__).read_text(encoding="utf-8")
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

    def test_existing_modes_features_and_alice_are_unchanged(self):
        self.assertEqual(len(phb.MODES), 11)
        self.assertEqual(set(phb.MODES), set(phb.MODE_CIRCUITS))
        self.assertEqual(len(features.FEATURES), 86)
        self.assertEqual(bot.BOT_MODES, tuple(phb.MODES))
        self.assertEqual(models.catalog()["bot_modes"], list(phb.MODES))
        self.assertEqual(models.catalog()["chat_modes"], dict(phb.MODES))


if __name__ == "__main__":
    unittest.main()
