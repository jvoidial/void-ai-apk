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
        self.assertIn(first["veil_state"], ("above-veil", "at-threshold", "below-threshold"))
        self.assertGreaterEqual(first["coherence_persistence"], 0.0)
        self.assertLessEqual(first["coherence_persistence"], 1.0)
        self.assertGreaterEqual(first["light"], 0.0)
        self.assertLessEqual(first["light"], 1.0)
        self.assertEqual(set(first["shadow_triangle"]), {"coherence", "energy", "veil"})
        self.assertTrue(all(0.0 <= value <= 1.0 for value in first["shadow_triangle"].values()))
        self.assertTrue(first["keys"])
        self.assertIn("context-only", first["key_use"])
        self.assertFalse(first["consciousness"]["sentient"])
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

    def test_dossier_is_symbolic_and_complete(self):
        data = placestate.dossier("Stonehenge")
        self.assertTrue(data["ok"])
        self.assertEqual(data["location"]["id"], "stonehenge")
        self.assertFalse(data["location"]["supernatural"])
        self.assertTrue(data["keys"])
        self.assertIn("not an unlock key", data["key_use"])
        self.assertIn("persistence", data["coherence"])
        self.assertIn("threshold", data["energy"])
        self.assertIn("state", data["veil"])
        self.assertEqual(set(data["thresholds"]), {"veil", "memory"})
        self.assertEqual(set(data["temporal"]), {"resonance", "decay"})
        self.assertEqual(len(data["voxels"]), 3)
        self.assertEqual(set(data["shadow_triangle"]), {"coherence", "energy", "veil"})
        self.assertGreaterEqual(data["light"], 0.0)
        self.assertLessEqual(data["light"], 1.0)
        self.assertFalse(data["consciousness"]["sentient"])
        self.assertIn("symbolic-only", data["unlock"])
        text = placestate.dossier_text("Stonehenge")
        self.assertIn("VOIDAI PLACE DOSSIER", text)
        self.assertIn("shadow triangle", text)
        self.assertIn("light:", text)
        self.assertIn("sentient=no", text)
        self.assertIn("symbolic-only; no real unlock", text)
        self.assertIn("not measurements of a physical place", text)

    def test_context_is_bounded_and_explicit(self):
        text = placestate.context("Compare Stonehenge, Teotihuacan, and Palenque.")
        self.assertIn("[PLACE STATE]", text)
        self.assertIn("Stonehenge", text)
        self.assertIn("Teotihuacan", text)
        self.assertNotIn("Palenque", text)
        self.assertEqual(text.count("- "), 2)
        self.assertIn("persistence=", text)
        self.assertIn("veil_state=", text)
        self.assertIn("light=", text)
        self.assertIn("shadow=", text)
        self.assertIn("supernatural=false", text)
        self.assertIn("not measurements of a physical place", text)
        self.assertEqual(placestate.context("plain unrelated question"), "")

    def test_bot_prompt_includes_place_state_for_all_modes(self):
        import tempfile
        from voidai import bot, phb

        old_home = os.environ.get("VOIDAI_HOME")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                os.environ["VOIDAI_HOME"] = tmp
                for mode in phb.MODES:
                    session = bot.VoidBot(None, mode=mode, user_id="place-test")
                    prompt = session._compose_prompt("Tell me about Stonehenge.", [])
                    self.assertIn("[PLACE STATE]", prompt, mode)
                    self.assertIn("Stonehenge", prompt, mode)
        finally:
            if old_home is None:
                os.environ.pop("VOIDAI_HOME", None)
            else:
                os.environ["VOIDAI_HOME"] = old_home

    def test_text_keeps_the_boundary(self):
        text = placestate.states_text()
        self.assertIn("VOIDAI PLACE-STATE INDEX", text)
        self.assertIn("not measurements of a physical place", text)
        self.assertIn("not energy", text)
        self.assertIn("not magic", text)
        self.assertIn("not evidence of a portal or relic", text)


if __name__ == "__main__":
    unittest.main()
