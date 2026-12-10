"""Tests for the local retrieval router."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import retrieval


class RetrievalTests(unittest.TestCase):
    def test_searches_all_three_indexes(self):
        for query, source in (
            ("photosynthesis", "knowledge"),
            ("quicksort", "knowledge"),
            ("Pride and Prejudice", "books"),
            ("quadratic", "curriculum"),
        ):
            result = retrieval.search(query, limit=4)
            self.assertTrue(result["ok"], query)
            self.assertIn(source, result["sources"], query)
            self.assertLessEqual(len(result["results"]), 4)

    def test_context_is_bounded_and_has_disclosure(self):
        block = retrieval.context("Pythagorean theorem", limit=2, max_chars=600)
        self.assertLessEqual(len(block), 600)
        self.assertIn("LOCAL RETRIEVAL CONTEXT", block)
        self.assertIn("not live web search", block)
        self.assertIn("Pythagorean", block)

    def test_context_honors_every_max_chars_bound(self):
        for max_chars in (0, 20, 120, 600):
            block = retrieval.context("Pythagorean theorem", limit=6, max_chars=max_chars)
            self.assertLessEqual(len(block), max_chars)

    def test_empty_query_is_rejected(self):
        with self.assertRaises(retrieval.RetrievalError):
            retrieval.search("  ")

    def test_text_modes(self):
        self.assertIn("VOIDAI LOCAL RETRIEVAL", retrieval.text())
        self.assertIn("matches:", retrieval.text("photosynthesis", limit=1))


if __name__ == "__main__":
    unittest.main()
