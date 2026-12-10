"""Tests for the local Wikipedia-linked knowledge index."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import knowledge


class KnowledgeTests(unittest.TestCase):
    def test_lookup_across_requested_domains(self):
        cases = {
            "photosynthesis": "biology",
            "latitude": "geography",
            "Pythagorean theorem": "geometry",
            "forecast": "prediction",
            "stage magic": "magic",
            "black hole": "astronomy",
            "gravity": "physics",
            "atom": "chemistry",
        }
        for query, domain in cases.items():
            result = knowledge.lookup(query)
            self.assertTrue(result["ok"], query)
            self.assertEqual(result["matches"][0]["domain"], domain, query)
            self.assertTrue(result["matches"][0]["url"].startswith("https://en.wikipedia.org/"))

    def test_natural_language_queries_rank_the_expected_entry(self):
        cases = {
            "What is entropy?": "physics-thermodynamics",
            "How do vaccines work?": "biology-immune",
            "How do I make a forecast?": "prediction-forecasting",
            "What is a derivative?": "mathematics-calculus",
            "What is a matrix?": "mathematics-linear-algebra",
        }
        for query, expected in cases.items():
            result = knowledge.lookup(query, limit=3)
            self.assertTrue(result["ok"], query)
            self.assertEqual(result["matches"][0]["id"], expected, query)

    def test_mathematics_domain_is_indexed_and_grouped(self):
        self.assertIn("mathematics", knowledge.DOMAINS)
        report = knowledge.tree()
        self.assertTrue(report["ok"])
        self.assertIn("mathematics", {
            branch["domain"]
            for group in report["groups"]
            for branch in group["domains"]
        })
        self.assertEqual(knowledge.coverage()["counts"]["mathematics"], 5)

    def test_magic_is_labeled_as_culture_or_performance(self):
        result = knowledge.lookup("spell")
        self.assertTrue(result["ok"])
        self.assertEqual(result["matches"][0]["domain"], "magic")
        self.assertIn("not verified empirical", result["matches"][0]["summary"])
        text = knowledge.text("stage magic")
        self.assertIn("performance art", text)
        self.assertIn("not as supernatural power", text)

    def test_audit_covers_all_domains(self):
        report = knowledge.audit()
        self.assertTrue(report["ok"])
        self.assertEqual(report["missing"], [])
        self.assertGreaterEqual(len(report["coverage"]["domains"]), 8)
        self.assertGreater(report["coverage"]["entries"], 30)

    def test_tree_covers_every_domain(self):
        report = knowledge.tree()
        self.assertTrue(report["ok"])
        self.assertEqual(report["unmapped"], [])
        self.assertEqual(report["total"], knowledge.coverage()["entries"])
        domains = {
            branch["domain"]
            for group in report["groups"]
            for branch in group["domains"]
        }
        self.assertEqual(domains, set(knowledge.DOMAINS))
        self.assertGreaterEqual(len(report["groups"]), 5)
        text = knowledge.tree_text(report)
        self.assertIn("VOIDAI KNOWLEDGE TREE", text)
        self.assertIn("knowledge/biology/biology-photosynthesis", text)

    def test_text_lists_domains_and_sources(self):
        listing = knowledge.text()
        self.assertIn("VOIDAI KNOWLEDGE INDEX", listing)
        self.assertIn("geography", listing)
        answer = knowledge.text("Pythagorean theorem")
        self.assertIn("a^2 + b^2 = c^2", answer)
        self.assertIn("Source: https://en.wikipedia.org/wiki/Pythagorean_theorem", answer)


if __name__ == "__main__":
    unittest.main()
