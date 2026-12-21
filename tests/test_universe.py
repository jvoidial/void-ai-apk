"""Tests for the universal local index over atlas and knowledge packs."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import atlas, knowledge_packs, symbolic


class UniverseTests(unittest.TestCase):
    def test_every_pack_entry_is_indexed(self):
        expected = knowledge_packs.coverage()["entries"]
        rows = atlas.pack_rows()
        self.assertEqual(len(rows), expected)
        self.assertEqual(atlas.universe_stats()["pack_entries"], expected)
        for row in rows:
            self.assertEqual(row["source"], "packs")
            self.assertTrue(row["title"])
            self.assertTrue(row["summary"])
            self.assertTrue(row["url"].startswith("https://"))

    def test_universe_is_larger_than_the_atlas(self):
        stats = atlas.universe_stats()
        self.assertGreater(stats["entries"], stats["pack_entries"])
        self.assertGreater(stats["word_keys"], len(atlas.word_keys()))
        self.assertIn("packs", stats["sources"])

    def test_universe_finds_real_pack_content(self):
        expected = {
            "Milne rationality": "openai-math:math-result-001",
            "NIST CODATA": "science:science-physics",
            "bio-resonator": "symbolic-research:symbolic-bio-resonator-overview",
            "Introduction to Computer Science and Programming": "ossu-cs:ossu-course-001",
        }
        for query, source_id in expected.items():
            with self.subTest(query=query):
                rows = atlas.universe_lookup(query, limit=12)
                ids = [row["source_id"] for row in rows]
                self.assertIn(source_id, ids)

    def test_symbolic_find_includes_pack_entries(self):
        result = symbolic.execute("FIND", {"text": "Milne rationality", "user": "test"})
        self.assertTrue(result["ok"])
        self.assertTrue(result["packs"])
        self.assertIn("packs=", symbolic.command("find Milne rationality", user="test"))
        self.assertTrue(any("Milne" in row["title"] for row in result["packs"]))

    def test_universe_word_keys_and_symbolic_surface(self):
        self.assertTrue(atlas.word_key("milne", universe=True)["ok"])
        result = symbolic.execute("UNIVERSE", {"text": "Milne rationality", "user": "test"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["command"], "UNIVERSE")
        self.assertGreater(result["total"], 0)
        self.assertTrue(result["entries"])
        text = symbolic.command("universe NIST CODATA", user="test")
        self.assertIn("VOIDAI ATLAS UNIVERSE", text)
        self.assertIn("NIST", text)


if __name__ == "__main__":
    unittest.main()
