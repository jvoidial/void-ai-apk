"""Contamination checks must catch real overlap and ignore unrelated rows."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import contamination  # noqa: E402


def row(user, assistant, system="You are VOIDAI Astra."):
    return {
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
            {"role": "assistant", "content": assistant},
        ]
    }


class ContaminationTests(unittest.TestCase):
    def test_identical_rows_are_flagged(self):
        text = "the golden ratio is about one point six one eight and appears often"
        report = contamination.report([row("what is phi", text)], [row("what is phi", text)])
        self.assertFalse(report["clean"])
        self.assertEqual(report["contaminated"], 1)

    def test_unrelated_rows_pass(self):
        train = [row("what is a virus", "a virus is genetic material in a protein coat")]
        val = [row("what is a capacitor", "a component that stores charge in an electric field")]
        self.assertTrue(contamination.report(train, val)["clean"])

    def test_shared_system_prompt_alone_is_not_contamination(self):
        shared = "You are VOIDAI Astra, a long shared system prompt that repeats often."
        train = [row("what is a virus", "a virus is genetic material in a protein coat", shared)]
        val = [row("what is a capacitor", "a component that stores charge in a field", shared)]
        self.assertTrue(contamination.report(train, val)["clean"])

    def test_short_shared_phrases_trip_a_short_ngram_only(self):
        train = [row("q", "alpha beta gamma delta")]
        val = [row("q", "alpha beta gamma epsilon")]
        self.assertFalse(contamination.report(train, val, n=3)["clean"])
        self.assertTrue(contamination.report(train, val, n=8)["clean"])

    def test_report_counts_rows(self):
        report = contamination.report([row("a", "b")], [row("c", "d")])
        self.assertEqual(report["train_rows"], 1)
        self.assertEqual(report["val_rows"], 1)
        self.assertEqual(report["n"], 8)

    def test_ngrams_of_short_text_is_empty(self):
        self.assertEqual(contamination.ngrams("too short", n=8), set())


if __name__ == "__main__":
    unittest.main()
