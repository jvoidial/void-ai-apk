"""The derived atlas expansion and custom entries stay bounded and readable."""

import os
import stat
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import atlas, atlas_expand


class AtlasExpansionTests(unittest.TestCase):
    def test_expansion_is_bounded_and_labelled(self):
        report = atlas_expand.scan()
        self.assertTrue(report["ok"])
        self.assertEqual(report["count"], 128)
        self.assertEqual(len(atlas_expand.EXPANSION_ENTRIES), 128)
        ids = [item["id"] for item in atlas_expand.EXPANSION_ENTRIES]
        self.assertEqual(len(ids), len(set(ids)))
        for item in atlas_expand.EXPANSION_ENTRIES:
            self.assertTrue(item["title"])
            self.assertTrue(item["summary"])
            self.assertIn(item["claim"], ("symbolic", "science", "medicine", "boundary"))
            self.assertTrue(item["url"].startswith("https://"))
        self.assertIn("not evidence of consciousness", atlas_expand.DISCLOSURE)

    def test_full_read_includes_base_custom_and_expansion(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = os.environ.get("VOIDAI_HOME")
            os.environ["VOIDAI_HOME"] = tmp
            try:
                base = atlas.read()
                self.assertEqual(base["total"], len(atlas.ENTRIES) + len(atlas_expand.EXPANSION_ENTRIES))
                self.assertEqual(base["sources"]["expansion"], 128)
                self.assertEqual(base["sources"]["magic"], 17)

                record = atlas.add_entry({
                    "id": "custom-kabbalah-note",
                    "title": "Custom Kabbalah note",
                    "summary": "A source-linked note about Kabbalah history.",
                    "url": "https://example.com/kabbalah-note",
                    "claim": "history",
                    "category": "magic",
                    "keywords": ["kabbalah", "note"],
                }, user="alice")
                self.assertEqual(record["source"], "custom")
                custom = atlas.read(user="alice")
                self.assertEqual(custom["total"], len(atlas.ENTRIES) + len(atlas_expand.EXPANSION_ENTRIES) + 1)
                self.assertEqual(custom["custom"], 1)
                self.assertEqual(custom["sources"]["custom"], 1)
                self.assertEqual(atlas.scan(user="alice")["count"], len(atlas.ENTRIES) + 1)
                self.assertTrue(any(row["title"] == "Custom Kabbalah note" for row in custom["entries"]))
                path = os.path.join(tmp, "users", "alice", "atlas_entries.json")
                self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)
            finally:
                if old is None:
                    os.environ.pop("VOIDAI_HOME", None)
                else:
                    os.environ["VOIDAI_HOME"] = old

    def test_custom_entries_validate_and_remove(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = os.environ.get("VOIDAI_HOME")
            os.environ["VOIDAI_HOME"] = tmp
            try:
                with self.assertRaises(ValueError):
                    atlas.add_entry({
                        "title": "Bad URL", "summary": "x",
                        "url": "http://example.com", "claim": "history",
                    }, user="alice")
                with self.assertRaises(ValueError):
                    atlas.add_entry({
                        "title": "Bad claim", "summary": "x",
                        "url": "https://example.com", "claim": "made-up",
                    }, user="alice")
                atlas.add_entry({
                    "title": "One", "summary": "x", "url": "https://example.com/one",
                    "claim": "culture",
                }, user="alice")
                with self.assertRaises(ValueError):
                    atlas.add_entry({
                        "title": "One", "summary": "x", "url": "https://example.com/one",
                        "claim": "culture",
                    }, user="alice")
                self.assertEqual(len(atlas.custom_entries("alice")), 1)
                self.assertTrue(atlas.remove_entry(atlas.custom_entries("alice")[0]["source_id"], "alice"))
                self.assertEqual(atlas.custom_entries("alice"), ())
            finally:
                if old is None:
                    os.environ.pop("VOIDAI_HOME", None)
                else:
                    os.environ["VOIDAI_HOME"] = old

    def test_science_and_health_terms_resolve(self):
        expected = {
            "hydrogen": "science:hydrogen",
            "collider": "science:particle-collider",
            "antimatter": "science:antimatter",
            "dark matter": "science:dark-matter",
            "virus": "science:virus",
            "disease": "science:disease",
            "cure": "science:cure",
            "vaccine": "science:vaccine",
            "antibiotic": "science:antibiotic",
            "maths": "science:mathematics",
            "schumann": "science:schumann",
            "kpi": "science:kpi",
            "health": "science:health-index",
            "chaos": "science:chaos",
            "rf": "science:radio-frequency",
            "frequency": "science:frequency",
            "decode": "science:decoding",
            "answers": "science:answers",
        }
        for term, entry_id in expected.items():
            with self.subTest(term=term):
                ids = [item["id"] for item in atlas_expand.search(term, limit=8)]
                self.assertIn(entry_id, ids)

    def test_context_reports_derived_entries(self):
        text = atlas.context("geometry state timeline")
        self.assertIn("derived entries", text)
        self.assertIn("source=expansion", text)
        matches = atlas_expand.search("vortex", limit=5)
        self.assertIn("surface:vortex", [item["id"] for item in matches])


if __name__ == "__main__":
    unittest.main()
