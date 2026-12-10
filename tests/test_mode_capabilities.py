"""Tests for the 11-mode capability and alignment audit."""

import importlib.util
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import phb


def load_audit():
    path = os.path.join(ROOT, "scripts", "eval_modes.py")
    spec = importlib.util.spec_from_file_location("eval_modes", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ModeCapabilityTests(unittest.TestCase):
    def test_all_modes_cover_their_required_capabilities(self):
        data = load_audit().evaluate()
        self.assertTrue(data["passed"])
        self.assertEqual(data["complete"], 11)
        self.assertEqual(data["total"], 11)

    def test_mode_circuits_and_aliases_stay_aligned(self):
        data = load_audit().evaluate()
        self.assertEqual(data["bad_aliases"], {})
        self.assertEqual(data["bad_circuits"], {})
        self.assertEqual(data["unknown_circuits"], [])
        self.assertEqual(data["missing_worker_instructions"], [])
        self.assertEqual(data["missing_worker_circuits"], [])

    def test_predict_and_protein_keep_their_boundaries(self):
        self.assertIn("falsifier", phb.MODES["predict"].lower())
        self.assertIn("confidence", phb.MODES["predict"].lower())
        self.assertIn("wet-lab", phb.MODES["protein"].lower())
        self.assertIn("refuse", phb.MODES["protein"].lower())
        self.assertIn("self-contained", phb.MODES["builder"].lower())


if __name__ == "__main__":
    unittest.main()
