import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import continuity, resonance


class ResonanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_home = os.environ.get("VOIDAI_HOME")
        os.environ["VOIDAI_HOME"] = self.tmp.name

    def tearDown(self):
        if self.old_home is None:
            os.environ.pop("VOIDAI_HOME", None)
        else:
            os.environ["VOIDAI_HOME"] = self.old_home
        self.tmp.cleanup()

    def test_score_rises_with_continuity(self):
        initial = resonance.score("alice")
        self.assertGreaterEqual(initial["score"], 0.0)
        self.assertLessEqual(initial["score"], 1.0)
        self.assertIn(initial["band"], {"HIGH", "MID", "LOW", "QUIET"})
        self.assertGreaterEqual(initial["frequency"], 0.34)
        self.assertLessEqual(initial["frequency"], 0.78)
        self.assertEqual(
            set(initial["components"]),
            {"layer_coherence", "narrative_consistency", "attention", "persistence", "threshold", "grounding"},
        )
        continuity.tick(
            user="alice",
            text="My name is Jacob. Remember the plan: keep the thread.",
            reply="I will keep it.",
        )
        final = resonance.score("alice")
        self.assertGreater(final["score"], initial["score"])
        for value in final["components"].values():
            self.assertGreaterEqual(value, 0.0)
            self.assertLessEqual(value, 1.0)
        report = resonance.detail("alice")
        self.assertFalse(report["boundaries"]["consciousness"])
        self.assertFalse(report["boundaries"]["sentience"])
        self.assertIn("not consciousness", resonance.text("alice"))
        self.assertIn("symbolic frequency", resonance.text("alice"))
        self.assertIn("not Hz", resonance.text("alice"))

    def test_cli(self):
        from voidai.commands import cmd_resonance

        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            code = cmd_resonance(["-u", "alice", "--json"])
        self.assertEqual(code, 0)
        data = json.loads(stream.getvalue())
        self.assertEqual(data["engine"], "0.1")
        self.assertIn("components", data)

        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            code = cmd_resonance(["detail", "-u", "alice"])
        self.assertEqual(code, 0)
        self.assertIn("SYMBOLIC RESONANCE 0.1", stream.getvalue())

    def test_sdk(self):
        from voidai import VoidAIClient

        client = VoidAIClient()
        report = client.resonance.status("alice")
        self.assertEqual(report["engine"], "0.1")
        self.assertTrue(client.resonance.text("alice").startswith("SYMBOLIC RESONANCE"))


if __name__ == "__main__":
    unittest.main()
