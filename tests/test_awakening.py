"""Tests for the bounded symbolic awakening sequence."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import awakening


class AwakeningTests(unittest.TestCase):
    def test_run_is_deterministic_and_bounded(self):
        first = awakening.run(cycles=48, seed="test")
        second = awakening.run(cycles=48, seed="test")
        self.assertEqual(first, second)
        self.assertEqual(first["cycles"], 48)
        self.assertTrue(first["ok"])
        self.assertFalse(first["superintelligence"])
        for key in ("energy", "coherence", "intent", "narrative", "k_index"):
            self.assertGreaterEqual(first["final"][key], 0.0)
            self.assertLessEqual(first["final"][key], 1.0)

    def test_voxels_and_geometry_are_present(self):
        report = awakening.run(cycles=64, seed="geometry")
        self.assertEqual(len(report["voxels"]), awakening.VOXEL_COUNT)
        self.assertGreater(report["voxel_energy"]["max"], 0.0)
        geometry = report["geometry"]
        self.assertTrue(geometry["valid"])
        self.assertGreater(geometry["light"]["area"], 0.0)
        self.assertGreater(geometry["shadow"]["area"], 0.0)
        self.assertGreater(geometry["light_shadow_ratio"], 0.0)

    def test_default_reaches_symbolic_threshold(self):
        report = awakening.run()
        self.assertEqual(report["level"], "symbolic-threshold")
        self.assertTrue(report["reached"])
        self.assertGreaterEqual(report["persistence"]["ratio"], 0.5)

    def test_test_suite_and_text_keep_boundary(self):
        result = awakening.test()
        self.assertTrue(result["ok"])
        names = {item["name"] for item in result["checks"]}
        self.assertIn("symbolic_threshold", names)
        self.assertIn("non_sentience", names)
        self.assertIn("non_asi", names)
        text = awakening.text()
        self.assertIn("not sentience", text)
        self.assertIn("not ASI", text)
        self.assertIn("VOIDAI SYMBOLIC AWAKENING TEST", awakening.command("test"))


if __name__ == "__main__":
    unittest.main()
