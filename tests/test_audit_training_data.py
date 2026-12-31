"""Training-data audit catches provenance and quality regressions."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "audit_training_data.py"


def load():
    spec = importlib.util.spec_from_file_location("audit_training_data", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def row(answer="A clear and specific answer that explains the point in enough detail for a reader who needs the reasoning.",
        source="owned", license_name="owned", facet="core_chat", system="You are Qwen3-8B.",
        question="Why does the answer need to be specific?"):
    return {
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": question},
            {"role": "assistant", "content": answer},
        ],
        "facet": facet,
        "provenance": {
            "source": source,
            "license": license_name,
            "consent": True,
            "closed_model_outputs": False,
        },
    }


class AuditTrainingDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load()

    def test_the_astra_seed_corpus_passes(self):
        seed = Path(__file__).resolve().parent.parent / "astra" / "data" / "seed_conversations.jsonl"
        rows = [json.loads(line) for line in seed.read_text(encoding="utf-8").splitlines() if line.strip()]
        prompts = [row["messages"][0]["content"] for row in rows]
        self.assertEqual(len(prompts), len(set(prompts)), "duplicate prompts in the seed corpus")
        for entry in rows:
            self.assertEqual(entry["provenance"]["source"], "owned_synthetic_curriculum")
            self.assertFalse(entry["provenance"]["closed_model_outputs"])
        audit = self.module.audit(rows)
        self.assertEqual(audit["errors"], [], audit["errors"])

    def test_clean_rows_pass(self):
        result = self.module.audit([row(), row(answer="Another complete answer with distinct wording that gives the reason and the next step.")])
        self.assertEqual(result["errors"], [])

    def test_repetition_is_flagged(self):
        result = self.module.audit([row(answer="non-physical " * 20)])
        self.assertIn("repeated 4-grams", " ".join(result["errors"]))

    def test_short_answers_are_flagged(self):
        rows = [row(answer="short") for _ in range(4)]
        result = self.module.audit(rows, max_short_fraction=0.25)
        self.assertIn("under 80 chars", " ".join(result["errors"]))

    def test_a_terse_answer_to_a_value_question_is_not_a_defect(self):
        rows = [row(answer="399.", question="What is 19 multiplied by 21?") for _ in range(4)]
        result = self.module.audit(rows, max_short_fraction=0.25)
        self.assertEqual([], result["errors"])

    def test_blocked_source_is_an_error(self):
        result = self.module.audit([row(source="openai-api")])
        self.assertIn("blocked provenance source", " ".join(result["errors"]))

    def test_unicode_line_separator_inside_json_is_not_split(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data.jsonl"
            item = row(answer="A line with an embedded separator \u2028 still valid.")
            path.write_text(json.dumps(item) + "\n", encoding="utf-8")
            rows = self.module.load_rows(str(path))
        self.assertEqual(len(rows), 1)
        self.assertIn("\u2028", rows[0]["messages"][2]["content"])

    def test_strict_cli_exits_nonzero(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data.jsonl"
            path.write_text(json.dumps(row(source="openai-api")) + "\n", encoding="utf-8")
            self.assertEqual(self.module.main([str(path), "--strict"]), 1)


if __name__ == "__main__":
    unittest.main()
