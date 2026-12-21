"""Tests for the local classic-book catalog."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import books


class BookCatalogTests(unittest.TestCase):
    def test_magic_query_finds_the_golden_bough(self):
        result = books.lookup("magic")
        self.assertTrue(result["ok"])
        self.assertIn("The Golden Bough", [book["title"] for book in result["matches"]])

    def test_lookup_by_title_and_author(self):
        result = books.lookup("Who wrote Pride and Prejudice?")
        self.assertTrue(result["ok"])
        self.assertEqual(result["matches"][0]["title"], "Pride and Prejudice")
        self.assertEqual(result["matches"][0]["author"], "Jane Austen")
        self.assertTrue(result["matches"][0]["url"].startswith("https://en.wikipedia.org/"))
        self.assertIn("gutenberg.org", result["matches"][0]["gutenberg_search"])

    def test_lookup_across_domains(self):
        cases = {
            "On the Origin of Species": "science",
            "The Republic": "philosophy",
            "The Wealth of Nations": "economics",
            "Euclid's Elements": "mathematics",
            "The Interpretation of Dreams": "psychology",
            "The Art of War": "strategy",
            "The Histories": "history",
            "The Time Machine": "science-fiction",
        }
        for query, domain in cases.items():
            result = books.lookup(query)
            self.assertTrue(result["ok"], query)
            self.assertEqual(result["matches"][0]["domain"], domain, query)

    def test_audit_has_no_missing_books(self):
        report = books.audit()
        self.assertTrue(report["ok"])
        self.assertEqual(report["missing"], [])
        self.assertGreaterEqual(len(report["coverage"]["domains"]), 10)
        self.assertGreaterEqual(report["coverage"]["books"], 50)

    def test_catalog_does_not_bundle_full_texts(self):
        listing = books.text()
        self.assertIn("No full texts are bundled", listing)
        answer = books.text("Moby-Dick")
        self.assertIn("Herman Melville", answer)
        self.assertIn("Gutenberg search:", answer)
        self.assertIn("Copyright and availability vary", answer)


if __name__ == "__main__":
    unittest.main()
