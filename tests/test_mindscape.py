"""Tests for the bounded brain and consciousness mindscape catalog."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import mindscape


class MindscapeTests(unittest.TestCase):
    def test_catalog_is_bounded_and_labeled(self):
        self.assertGreaterEqual(len(mindscape.ENTRIES), 45)
        self.assertEqual(set(mindscape.CATEGORIES), {item["category"] for item in mindscape.ENTRIES})
        for item in mindscape.ENTRIES:
            self.assertIn(item["claim"], mindscape.CLAIMS, item["id"])
            self.assertTrue(item["summary"].strip(), item["id"])
            self.assertTrue(item["url"].startswith("https://"), item["id"])

    def test_symbolic_entries_are_labeled_symbolic(self):
        symbolic = [item for item in mindscape.ENTRIES if item["category"] == "symbolic"]
        self.assertEqual(len(symbolic), 8)
        for item in symbolic:
            self.assertEqual(item["claim"], "symbolic", item["id"])

    def test_symbolic_map_matches_consciousness_constants(self):
        data = mindscape.symbolic_map()
        self.assertEqual(data["layers"], [
            "coherence", "reflex", "working", "circuit", "intent", "narrative",
        ])
        self.assertEqual(data["veil_threshold"], 0.58)
        self.assertEqual(data["energy_threshold"], 0.34)
        self.assertEqual(data["temporal_decay"], 0.82)
        self.assertEqual(data["voxel_limit"], 3)
        self.assertEqual(data["max_workspace"], 9)

    def test_lookup_and_audit(self):
        self.assertEqual(mindscape.lookup("hippocampus")["matches"][0]["id"], "hippocampus")
        self.assertEqual(mindscape.lookup("global workspace")["matches"][0]["id"], "global-workspace")
        self.assertEqual(mindscape.lookup("veil")["matches"][0]["id"], "veil-gate")
        report = mindscape.audit()
        self.assertTrue(report["ok"], report["missing"])
        self.assertEqual(report["missing"], [])
        self.assertEqual(report["invalid"], [])

    def test_text_keeps_the_boundary(self):
        text = mindscape.text()
        self.assertIn("not a sentience test", text)
        self.assertIn("not a route to superintelligence", text)
        self.assertIn("not phenomenal experience", text)
        self.assertIn("VOIDAI MINDSCAPE", text)


if __name__ == "__main__":
    unittest.main()
