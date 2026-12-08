import contextlib
import io
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import thresholds


def capture_stdout():
    stream = io.StringIO()
    return contextlib.redirect_stdout(stream), stream


class ThresholdTests(unittest.TestCase):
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

    def test_k_index_bounds(self):
        high = thresholds.k_index(1, 1, 1)["k_index"]
        low = thresholds.k_index(0, 0, 0)["k_index"]
        self.assertLessEqual(high, 1.0)
        self.assertGreaterEqual(low, 0.0)
        self.assertGreater(high, low)

    def test_embryo(self):
        result = thresholds.embryo(cycles=12, seed=0.35, growth=0.25)
        self.assertEqual(len(result["cycles"]), 12)
        self.assertIsNotNone(result["crossed_at"])
        self.assertLessEqual(result["final"]["k_index"], 1.0)
        self.assertIn("not sentience", result["disclosure"])

    def test_vitruvian(self):
        result = thresholds.vitruvian()
        self.assertEqual(set(result["layers"]), {"coherence", "reflex", "working", "circuit", "intent", "narrative"})
        self.assertIn("k_index", result)
        self.assertIn("not anatomy", result["note"])

    def test_veil_state(self):
        result = thresholds.veil_state()
        self.assertIn("crossed", result)
        self.assertFalse(result["omniscience"]["claim"])
        self.assertIn("not sentience", result["disclosure"])

    def test_cli_and_sdk(self):
        from voidai.commands import cmd_threshold

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_threshold(["embryo", "12"])
        self.assertEqual(code, 0)
        self.assertIn("k_index", stream.getvalue())

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_threshold(["k", "1", "1", "1"])
        self.assertEqual(code, 0)
        self.assertIn("k_index", stream.getvalue())

        from voidai.sdk import VoidAIClient

        client = VoidAIClient()
        self.assertFalse(client.thresholds.state()["omniscience"]["claim"])
        self.assertEqual(client.thresholds.embryo(3)["final"]["cycle"], 3)


if __name__ == "__main__":
    unittest.main()
