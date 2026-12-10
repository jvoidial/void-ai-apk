"""Tests for the QAOA Max-Cut benchmark and best-sampled selection."""

import importlib.util
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import quantum


def load_benchmark():
    path = os.path.join(ROOT, "scripts", "eval_quantum.py")
    spec = importlib.util.spec_from_file_location("eval_quantum", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class QuantumBenchmarkTests(unittest.TestCase):
    def test_maxcut_reports_best_sampled_cut_not_most_likely(self):
        result = quantum.maxcut(
            [(0, 1), (1, 2), (2, 0)], layers=2, shots=4096, seed="bench:triangle:2"
        )
        self.assertEqual(result["optimal_cut"], 2)
        self.assertEqual(result["most_likely_cut"], 0)
        self.assertEqual(result["best_cut"], 2)
        self.assertEqual(result["approximation_ratio"], 1.0)
        self.assertGreater(result["best_count"], 0)

    def test_benchmark_meets_thresholds(self):
        data = load_benchmark().evaluate()
        self.assertGreaterEqual(min(row["best_ratio"] for row in data["rows"]), 0.9)
        self.assertGreaterEqual(min(row["expected_ratio"] for row in data["rows"]), 0.4)

    def test_benchmark_is_deterministic(self):
        module = load_benchmark()
        self.assertEqual(module.evaluate(), module.evaluate())


if __name__ == "__main__":
    unittest.main()
