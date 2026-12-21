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

    def test_bb84_default_bits_detect_eavesdropper(self):
        dirty = quantum.bb84(eavesdropper=True, seed="eve-demo")
        self.assertEqual(dirty["bits"], 128)
        self.assertGreater(dirty["error_rate"], dirty["threshold"])
        self.assertEqual(dirty["status"], "compromised")
        self.assertEqual(dirty["key"], [])
        self.assertEqual(dirty["warning"], "")

    def test_bb84_small_sample_warns(self):
        text = quantum.command("bb84 32 eve", user="alice")
        self.assertIn("warning", text.lower())

    def test_shared_ui_bb84_uses_eve_measurement_and_128_default(self):
        path = os.path.join(ROOT, "android-app", "app", "src", "main", "assets", "index.html")
        with open(path, encoding="utf-8") as handle:
            html = handle.read()
        self.assertIn("eveBits.push", html)
        self.assertIn("bobBases[j] === eveBases[j] ? eveBits[j] : bit()", html)
        self.assertIn("qkdBits: 128", html)
        self.assertIn(
            'id="qm-qkd-bits" class="qm-input" type="number" min="16" max="256" value="128"',
            html,
        )


if __name__ == "__main__":
    unittest.main()
