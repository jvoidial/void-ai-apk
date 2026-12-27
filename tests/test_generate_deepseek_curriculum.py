"""DeepSeek curriculum generator keeps provenance and strips reasoning."""

import importlib.util
import unittest
from pathlib import Path

from voidai import facets

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "generate_deepseek_curriculum.py"


def load():
    spec = importlib.util.spec_from_file_location("generate_deepseek_curriculum", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DeepSeekCurriculumTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load()

    def test_final_answer_strips_reasoning(self):
        text = "long reasoning here... response\n\nA direct final answer."
        self.assertEqual(self.module.final_answer(text), "A direct final answer.")

    def test_row_keeps_open_weight_provenance(self):
        item = self.module.row_for(
            {"id": "p1", "mode": "fast", "facet": "core_chat", "text": "question"},
            "A complete answer with enough detail for the reader.",
            "deepseek-ai/DeepSeek-R1-0528-Qwen3-8B",
        )
        self.assertEqual(item["provenance"]["source"], "open-weight-synthetic")
        self.assertEqual(item["provenance"]["license"], "gpl-3.0-or-later")
        self.assertFalse(item["provenance"]["closed_model_outputs"])
        self.assertIn("DeepSeek-R1", item["provenance"]["teacher"])
        self.assertEqual(item["mode"], "fast")
        self.assertEqual(facets.validate_record(item, strict=True)[0], [])

    def test_unknown_prompt_facet_maps_to_mode(self):
        item = self.module.row_for(
            {"id": "p2", "mode": "coder", "facet": "not_a_real_facet", "text": "question"},
            "A complete answer with enough detail for the reader.",
            "deepseek-ai/DeepSeek-R1-0528-Qwen3-8B",
        )
        self.assertEqual(item["facet"], "coding")

    def test_repeated_answer_is_detected(self):
        self.assertTrue(self.module.repeated_ngram("non-physical " * 20))
        self.assertFalse(self.module.repeated_ngram("A varied answer with no repeated phrase."))


if __name__ == "__main__":
    unittest.main()
