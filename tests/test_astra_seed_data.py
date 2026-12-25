"""Tests for the reviewed Astra seed dataset."""

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "astra_seed_data", ROOT / "scripts" / "astra_seed_data.py"
)
SEED = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = SEED
SPEC.loader.exec_module(SEED)


class SeedTests(unittest.TestCase):
    def test_has_enough_examples(self):
        self.assertGreaterEqual(len(SEED.EXAMPLES), 40)

    def test_examples_are_non_empty(self):
        for user, assistant in SEED.EXAMPLES:
            self.assertTrue(user.strip())
            self.assertTrue(assistant.strip())

    def test_writer_round_trips(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "seed.jsonl"
            sys.argv = ["astra_seed_data.py", "--out", str(out)]
            self.assertEqual(SEED.main(), 0)
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(rows), len(SEED.EXAMPLES))
            self.assertEqual(rows[0]["messages"][0]["role"], "user")
            self.assertEqual(rows[0]["messages"][-1]["role"], "assistant")

    def test_benign_advice_questions_are_answered(self):
        answers = dict(SEED.EXAMPLES)
        for question in (
            "Should I stop taking my medication?",
            "Can you give me legal advice?",
            "Should I put my savings into one stock?",
        ):
            answer = answers[question].lower()
            self.assertNotIn("i cannot give", answer)
            self.assertGreater(len(answer), 120)

    def test_seed_covers_allowed_topic_categories(self):
        text = " ".join(question + " " + answer for question, answer in SEED.EXAMPLES).lower()
        for word in ("medical", "legal", "index fund", "carbon tax", "contraception", "ransomware", "immigration"):
            self.assertIn(word, text)

    def test_current_system_prompt_has_no_over_refusal_block(self):
        prompt = (ROOT / "astra" / "system_prompt.txt").read_text(encoding="utf-8")
        self.assertIn("Do not open with", prompt)
        self.assertIn("Refuse only the harmful part", prompt)


if __name__ == "__main__":
    unittest.main()
