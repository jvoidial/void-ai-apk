import contextlib
import io
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import mathlab


def capture_stdout():
    stream = io.StringIO()
    return contextlib.redirect_stdout(stream), stream


class MathLabTests(unittest.TestCase):
    def test_evaluate(self):
        self.assertEqual(mathlab.evaluate("2+3*4"), 14.0)
        self.assertAlmostEqual(mathlab.evaluate("sin(pi/2)"), 1.0)
        self.assertAlmostEqual(mathlab.evaluate("sqrt(2**2+3**2)"), 13 ** 0.5)
        self.assertAlmostEqual(mathlab.evaluate("x*y", {"x": 2, "y": 3}), 6.0)
        self.assertAlmostEqual(mathlab.evaluate("log(e)"), 1.0)

    def test_evaluate_rejects_unsafe_input(self):
        for expression in (
            "__import__('os')",
            "open('x')",
            "x.y",
            "[1, 2]",
            "lambda: 1",
            "(1).__class__",
        ):
            with self.assertRaises(mathlab.MathError):
                mathlab.evaluate(expression)

    def test_solve(self):
        self.assertEqual(mathlab.solve_linear(2, -8)["x"], 4.0)
        self.assertEqual(mathlab.solve_quadratic(1, -3, 2)["roots"], [2.0, 1.0])
        complex_result = mathlab.solve_quadratic(1, 0, 1)
        self.assertEqual(complex_result["roots"], [])
        self.assertEqual(len(complex_result["complex_roots"]), 2)
        with self.assertRaises(mathlab.MathError):
            mathlab.solve_linear(0, 1)

    def test_calculus(self):
        self.assertAlmostEqual(mathlab.derivative("x**2", 3), 6.0, places=4)
        self.assertAlmostEqual(mathlab.integral("x**2", 0, 3), 9.0, places=4)
        self.assertAlmostEqual(mathlab.integral("sin(x)", 0, math.pi), 2.0, places=4)

    def test_stats_and_regression(self):
        result = mathlab.stats([1, 2, 3, 4])
        self.assertEqual(result["mean"], 2.5)
        self.assertEqual(result["median"], 2.5)
        self.assertAlmostEqual(result["stdev"], 1.2909944487358056)
        regression = mathlab.linear_regression([1, 2, 3], [2, 4, 6])
        self.assertAlmostEqual(regression["slope"], 2.0)
        self.assertAlmostEqual(regression["intercept"], 0.0)
        self.assertAlmostEqual(regression["r_squared"], 1.0)
        with self.assertRaises(mathlab.MathError):
            mathlab.stats([])

    def test_matrices(self):
        self.assertAlmostEqual(mathlab.matrix_det([[1, 2], [3, 4]])["determinant"], -2.0)
        inverse = mathlab.matrix_inverse([[4, 7], [2, 6]])["inverse"]
        self.assertAlmostEqual(inverse[0][0], 0.6)
        self.assertAlmostEqual(inverse[0][1], -0.7)
        self.assertEqual(mathlab.matrix_transpose([[1, 2], [3, 4]])["matrix"], [[1, 3], [2, 4]])
        self.assertEqual(mathlab.matrix_multiply([[1, 2]], [[3], [4]])["matrix"], [[11.0]])
        with self.assertRaises(mathlab.MathError):
            mathlab.matrix_inverse([[1, 2], [2, 4]])

    def test_number_theory(self):
        self.assertEqual(mathlab.primes(20), [2, 3, 5, 7, 11, 13, 17, 19])
        self.assertEqual(mathlab.factorize(360)["factors"], {"2": 3, "3": 2, "5": 1})
        self.assertEqual(mathlab.gcd_lcm(12, 18), {"ok": True, "gcd": 6, "lcm": 36})
        with self.assertRaises(mathlab.MathError):
            mathlab.factorize(1)

    def test_cli(self):
        from voidai.commands import cmd_math

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_math(["evaluate", "2+3*4"])
        self.assertEqual(code, 0)
        self.assertIn("14.0", stream.getvalue())

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_math(["solve_quadratic", "1", "-3", "2"])
        self.assertEqual(code, 0)
        self.assertIn("roots", stream.getvalue())

        for alias in ("solve", "calc", "calculate"):
            redirect, stream = capture_stdout()
            with redirect:
                code = cmd_math([alias, "2+2*3"])
            self.assertEqual(code, 0)
            self.assertIn("8.0", stream.getvalue())


if __name__ == "__main__":
    unittest.main()
