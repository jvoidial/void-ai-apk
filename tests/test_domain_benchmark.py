"""Offline tests for the live domain benchmark checkers."""

import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_benchmark():
    path = os.path.join(ROOT, "scripts", "eval_domains.py")
    spec = importlib.util.spec_from_file_location("eval_domains", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DomainBenchmarkTests(unittest.TestCase):
    def test_case_set_covers_four_domains(self):
        bench = load_benchmark()
        self.assertEqual(len(bench.CASES), 24)
        domains = {case["domain"] for case in bench.CASES}
        self.assertEqual(domains, {"geometry", "science", "maths", "coding"})
        for domain in domains:
            self.assertEqual(
                sum(1 for case in bench.CASES if case["domain"] == domain), 6
            )

    def test_numeric_check_uses_the_final_value(self):
        bench = load_benchmark()
        case = next(item for item in bench.CASES if item["domain"] == "geometry")
        self.assertEqual(bench.check(case, "legs 3 and 4, hypotenuse 5")[0], True)
        self.assertEqual(bench.check(case, "hypotenuse 6")[0], False)

    def test_symbolic_and_unicode_answers_pass(self):
        bench = load_benchmark()
        hexagon = next(item for item in bench.CASES if "hexagon" in item["prompt"])
        self.assertTrue(bench.check(hexagon, "6√3")[0])
        self.assertTrue(bench.check(hexagon, "\\(6\\sqrt{3}\\)")[0])
        derivative = next(item for item in bench.CASES if "derivative" in item["prompt"])
        self.assertTrue(bench.check(derivative, "3x²")[0])
        self.assertTrue(bench.check(derivative, "\\(3x^{2}\\)")[0])
        complexity = next(item for item in bench.CASES if "binary search" in item["prompt"])
        self.assertTrue(bench.check(complexity, "O(log\u00a0n)")[0])


if __name__ == "__main__":
    unittest.main()
