"""Tests for the deterministic symbolic place-state index."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import placestate, sacred


class PlaceStateTests(unittest.TestCase):
    def test_every_place_has_a_state(self):
        data = placestate.states()
        self.assertEqual(data["count"], len(sacred.ENTRIES))
        self.assertEqual({row["id"] for row in data["states"]}, {item["id"] for item in sacred.ENTRIES})

    def test_state_is_deterministic_and_bounded(self):
        first = placestate.state_for("Stonehenge")
        second = placestate.state_for("stonehenge")
        self.assertEqual(first, second)
        self.assertGreaterEqual(first["coherence"], 0.0)
        self.assertLessEqual(first["coherence"], 1.0)
        self.assertGreaterEqual(first["energy"], 0.0)
        self.assertLessEqual(first["energy"], 1.0)
        self.assertEqual(len(first["voxels"]), 3)
        self.assertEqual(first["veil"], 0.58)
        self.assertEqual(first["memory_threshold"], 0.34)
        self.assertEqual(first["temporal_decay"], 0.82)
        self.assertIn(first["state"], ("broadcast", "workspace", "dormant"))
        self.assertTrue(first["symbolic"])

    def test_relics_keep_the_non_supernatural_label(self):
        for place in ("Ark of the Covenant", "Holy Grail", "Holy Chalice of Valencia", "holy portals"):
            row = placestate.state_for(place)
            self.assertFalse(row["supernatural"], place)
            self.assertIn(row["claim"], ("belief", "legend", "fiction"), place)

    def test_audit_passes(self):
        report = placestate.audit()
        self.assertTrue(report["ok"], report["invalid"])
        self.assertEqual(report["count"], report["expected"])
        self.assertTrue(report["deterministic"])
        self.assertEqual(report["invalid"], [])

    def test_text_keeps_the_boundary(self):
        text = placestate.states_text()
        self.assertIn("VOIDAI PLACE-STATE INDEX", text)
        self.assertIn("not measurements of a physical place", text)
        self.assertIn("not energy", text)
        self.assertIn("not magic", text)
        self.assertIn("not evidence of a portal or relic", text)


if __name__ == "__main__":
    unittest.main()
