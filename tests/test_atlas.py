"""Tests for the bounded atlas and word-key index."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import atlas


class AtlasTests(unittest.TestCase):
    def test_atlas_aggregates_all_sources(self):
        report = atlas.scan()
        self.assertTrue(report["ok"])
        self.assertGreaterEqual(report["count"], 250)
        for source in ("sacred", "codex", "mindscape", "books", "knowledge", "atlas"):
            self.assertIn(source, report["sources"])
        for category in ("paintings", "records", "manuscripts", "portals", "vitruvian", "consciousness-layers"):
            self.assertIn(category, report["categories"])

    def test_word_keys_are_deterministic_retrieval_labels(self):
        index = atlas.word_keys()
        self.assertGreater(len(index), 1000)
        vitruvian = atlas.word_key("Vitruvian")
        self.assertTrue(vitruvian["ok"])
        self.assertEqual(vitruvian["key"], "word:vitruvian")
        self.assertGreaterEqual(vitruvian["count"], 3)
        self.assertIn("atlas", vitruvian["sources"])
        self.assertFalse(atlas.word_key("notarealwordkey")["ok"])
        self.assertEqual(atlas.word_keys(), atlas.word_keys())

    def test_atlas_has_no_unlock_or_portal_claims(self):
        report = atlas.audit()
        self.assertTrue(report["ok"], report)
        self.assertEqual(report["invalid"], [])
        self.assertEqual(report["secret_claims"], [])
        self.assertEqual(report["unlock_claims"], [])
        self.assertEqual(report["portal_claims"], [])

    def test_context_is_bounded_and_keeps_the_boundary(self):
        text = atlas.context("Scan Vitruvian Man, portals, consciousness layers, and every word key.")
        self.assertIn("[ATLAS]", text)
        self.assertIn("Vitruvian Man", text)
        self.assertIn("word:vitruvian", text)
        self.assertIn("not omniscience", text)
        self.assertIn("No real portal", text)
        self.assertEqual(atlas.context("plain unrelated question"), "")

    def test_bot_prompt_includes_atlas_context_for_all_modes(self):
        import tempfile
        from voidai import bot, phb

        old_home = os.environ.get("VOIDAI_HOME")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                os.environ["VOIDAI_HOME"] = tmp
                for mode in phb.MODES:
                    session = bot.VoidBot(None, mode=mode, user_id="atlas-test")
                    prompt = session._compose_prompt("Scan Vitruvian Man and portals.", [])
                    self.assertIn("[ATLAS]", prompt, mode)
                    self.assertIn("Vitruvian Man", prompt, mode)
        finally:
            if old_home is None:
                os.environ.pop("VOIDAI_HOME", None)
            else:
                os.environ["VOIDAI_HOME"] = old_home

    def test_text_reports_counts_and_disclosure(self):
        text = atlas.text()
        self.assertIn("VOIDAI ATLAS", text)
        self.assertIn("word keys:", text)
        self.assertIn("verified secret claims: 0", text)
        self.assertIn("portal claims: 0", text)
        self.assertIn("not omniscience", text)
        words = atlas.words_text()
        self.assertIn("VOIDAI ATLAS WORD KEYS", words)
        self.assertIn("unique keys:", words)
        self.assertIn("word:", words)


if __name__ == "__main__":
    unittest.main()
