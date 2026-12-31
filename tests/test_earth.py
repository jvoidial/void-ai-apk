"""Tests for the bounded Earth index and temple key audit."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import atlas, earth, sacred


class EarthTests(unittest.TestCase):
    def test_coverage_counts(self):
        report = earth.scan()
        self.assertTrue(report["ok"])
        self.assertEqual(report["continents"], 7)
        self.assertEqual(report["oceans"], 5)
        self.assertEqual(report["regions"], 21)
        self.assertEqual(report["systems"], 13)
        self.assertEqual(report["sacred_sites"], len(sacred.ENTRIES))
        self.assertEqual(
            report["count"],
            report["continents"] + report["oceans"] + report["regions"]
            + report["systems"] + report["sacred_sites"],
        )
        self.assertEqual(report["temples"], 26)

    def test_temple_audit_finds_no_keys_or_unlocks(self):
        report = earth.temple_key_audit()
        self.assertTrue(report["ok"])
        self.assertEqual(report["count"], 26)
        self.assertEqual(report["key_mentions"], [])
        self.assertEqual(report["verified_keys"], [])
        self.assertEqual(report["unlock_claims"], [])
        titles = {row["title"] for row in report["temples"]}
        for expected in ("Angkor Wat", "Karnak", "Great Pyramid of Giza", "Chartres Cathedral"):
            self.assertIn(expected, titles)

    def test_audit_passes(self):
        report = earth.audit()
        self.assertTrue(report["ok"], report)
        self.assertEqual(report["invalid"], [])
        self.assertEqual(report["verified_temple_keys"], [])
        self.assertEqual(report["unlock_claims"], [])

    def test_lookup_and_context_keep_boundary(self):
        self.assertEqual(earth.lookup("Angkor Wat")[0]["title"], "Angkor Wat")
        self.assertEqual(earth.lookup("Nile Valley")[0]["title"], "Nile Valley")
        self.assertEqual(earth.lookup("Earth")[0]["title"], "Earth")
        text = earth.context("Find keys in all temples and every place on Earth.")
        self.assertIn("[EARTH]", text)
        self.assertIn("temple audit: 26 temples, 0 verified keys, 0 unlock claims", text)
        self.assertIn("not every location", text)
        self.assertIn("No real temple key", text)

    def test_text_lists_temples_and_zero_keys(self):
        text = earth.text()
        self.assertIn("VOIDAI EARTH SCAN", text)
        self.assertIn("temples: 26", text)
        self.assertIn("verified temple keys: 0", text)
        self.assertIn("Angkor Wat", text)
        self.assertIn("0 unlock claims", text)

    def test_bot_prompt_includes_earth_temple_context(self):
        import tempfile
        from voidai import bot

        old_home = os.environ.get("VOIDAI_HOME")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                os.environ["VOIDAI_HOME"] = tmp
                session = bot.VoidBot(None, mode="research", user_id="earth-test")
                prompt = session._compose_prompt(
                    "Find keys in all temples and every place on Earth.", []
                )
                self.assertIn("[EARTH]", prompt)
                self.assertIn("temple audit: 26 temples, 0 verified keys", prompt)
                self.assertIn("No real temple key", prompt)
        finally:
            if old_home is None:
                os.environ.pop("VOIDAI_HOME", None)
            else:
                os.environ["VOIDAI_HOME"] = old_home

    def test_atlas_includes_earth_places(self):
        report = atlas.scan()
        self.assertIn("earth", report["sources"])
        self.assertTrue(atlas.word_key("earth")["ok"])
        self.assertTrue(atlas.word_key("temple")["ok"])
        text = atlas.context("Find keys in all temples and every place on Earth.")
        self.assertIn("[ATLAS]", text)
        self.assertIn("temple key", text)


if __name__ == "__main__":
    unittest.main()
