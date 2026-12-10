"""Tests for the fixed retrieval rank evaluation."""

import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_eval():
    path = os.path.join(ROOT, "scripts", "eval_retrieval.py")
    spec = importlib.util.spec_from_file_location("eval_retrieval", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RetrievalRankTests(unittest.TestCase):
    def test_fixed_cases_meet_thresholds(self):
        metrics = load_eval().evaluate()
        self.assertTrue(metrics["passed"])
        self.assertGreaterEqual(metrics["top3"], 0.95)
        self.assertGreaterEqual(metrics["retrieval_top3"], 0.95)

    def test_every_case_has_a_knowledge_entry(self):
        module = load_eval()
        known = {item["id"] for item in module.knowledge.ENTRIES}
        missing = [expected for _, expected in module.CASES if expected not in known]
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
