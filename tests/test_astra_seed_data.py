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


if __name__ == "__main__":
    unittest.main()
