"""Tests for the bounded longevity, immortality, and historical Jesus layer."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import atlas, longevity


class LongevityTests(unittest.TestCase):
    def test_coverage_counts(self):
        report = longevity.scan()
        self.assertTrue(report["ok"])
        self.assertEqual(report["count"], 32)
        self.assertEqual(report["continuity_version"], "0.1")
        self.assertEqual(report["verified_immortality"], [])
        self.assertEqual(report["verified_resurrection"], [])
        self.assertEqual(report["secret_keys"], [])
        self.assertEqual(report["claims"]["science"], 16)
        self.assertEqual(report["claims"]["history"], 6)
        self.assertEqual(report["claims"]["belief"], 3)
        self.assertEqual(report["claims"]["philosophy"], 3)
        self.assertEqual(report["claims"]["speculation"], 3)
        self.assertEqual(report["claims"]["symbolic"], 1)

    def test_audit_passes(self):
        report = longevity.audit()
        self.assertTrue(report["ok"], report)
        self.assertEqual(report["invalid"], [])
        self.assertEqual(report["verified_immortality"], [])
        self.assertEqual(report["verified_resurrection"], [])
        self.assertEqual(report["secret_keys"], [])

    def test_lookup_covers_requested_topics(self):
        for query in ("continuity 0.1", "immortality", "longevity", "Jesus Christ"):
            rows = longevity.lookup(query)
            self.assertTrue(rows, query)

    def test_context_keeps_boundary(self):
        text = longevity.context("0.1 continuity immortality longevity Jesus Christ")
        self.assertIn("[LONGEVITY]", text)
        self.assertIn("Continuity engine 0.1", text)
        self.assertIn("Immortality", text)
        self.assertIn("Longevity", text)
        self.assertIn("Jesus Christ", text)
        self.assertIn("no verified immortality", text)
        self.assertIn("no verified resurrection", text)
        self.assertIn("not medical advice", text)
        self.assertEqual(longevity.context("plain unrelated question"), "")

    def test_text_reports_zero_verified_claims(self):
        text = longevity.text()
        self.assertIn("VOIDAI LONGEVITY AND HISTORY SCAN", text)
        self.assertIn("entries: 32", text)
        self.assertIn("continuity engine: 0.1 (symbolic)", text)
        self.assertIn("verified immortality: 0", text)
        self.assertIn("verified resurrection: 0", text)
        self.assertIn("secret keys: 0", text)
        self.assertIn("not medical advice", text)

    def test_jesus_entry_labels_history_and_belief(self):
        jesus = next(item for item in longevity.ENTRIES if item["id"] == "jesus-christ")
        self.assertEqual(jesus["claim"], "history")
        self.assertIn("crucified", jesus["summary"])
        self.assertIn("belief", jesus["summary"])
        resurrection = next(item for item in longevity.ENTRIES if item["id"] == "resurrection")
        self.assertEqual(resurrection["claim"], "belief")

    def test_atlas_includes_longevity(self):
        report = atlas.scan()
        self.assertIn("longevity", report["sources"])
        self.assertTrue(atlas.word_key("immortality")["ok"])
        self.assertTrue(atlas.word_key("jesus")["ok"])

    def test_bot_prompt_includes_longevity_context(self):
        import tempfile
        from voidai import bot

        old_home = os.environ.get("VOIDAI_HOME")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                os.environ["VOIDAI_HOME"] = tmp
                session = bot.VoidBot(None, mode="research", user_id="longevity-test")
                prompt = session._compose_prompt(
                    "Find 0.1 continuity immortality longevity and Jesus Christ.",
                    [],
                )
                self.assertIn("[LONGEVITY]", prompt)
                self.assertIn("Continuity engine 0.1", prompt)
                self.assertIn("Jesus Christ", prompt)
                self.assertIn("no verified immortality", prompt)
        finally:
            if old_home is None:
                os.environ.pop("VOIDAI_HOME", None)
            else:
                os.environ["VOIDAI_HOME"] = old_home


if __name__ == "__main__":
    unittest.main()
