"""Tests for the read-only VOIDASI GPT readiness check."""

import importlib.util
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import gptcheck


class GptCheckTests(unittest.TestCase):
    def test_source_tree_and_configs(self):
        report = gptcheck.check(require_torch=False, smoke=False)
        self.assertTrue(report["ok"])
        names = {item["name"] for item in report["checks"]}
        self.assertIn("file:model.py", names)
        self.assertIn("config:tiny.json", names)
        self.assertIn("data:sample", names)
        self.assertTrue(any(item["name"] == "torch" for item in report["checks"]))
        self.assertIn("VOIDASI GPT READINESS", gptcheck.text(report))

    def test_tiny_forward_pass_when_torch_is_available(self):
        if importlib.util.find_spec("torch") is None:
            self.skipTest("torch is not installed")
        report = gptcheck.check(require_torch=True, smoke=True)
        self.assertTrue(report["ok"])
        model = [item for item in report["checks"] if item["name"] == "model"]
        self.assertEqual(len(model), 1)
        self.assertTrue(model[0]["ok"])
        self.assertIn("parameters", model[0]["detail"])


if __name__ == "__main__":
    unittest.main()
