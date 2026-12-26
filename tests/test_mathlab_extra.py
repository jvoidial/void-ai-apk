import unittest

from voidai import mathlab


class MathExtraTests(unittest.TestCase):
    def test_combinatorics(self):
        self.assertEqual(mathlab.combinations(10, 3), 120)
        self.assertEqual(mathlab.permutations(10, 3), 720)

    def test_number_theory(self):
        self.assertTrue(mathlab.is_prime(97))
        self.assertFalse(mathlab.is_prime(1))
        self.assertEqual(mathlab.divisors(36), [1, 2, 3, 4, 6, 9, 12, 18, 36])
        self.assertEqual(mathlab.totient(36), 12)
        self.assertEqual(mathlab.fibonacci(10), 55)

    def test_probability(self):
        self.assertAlmostEqual(mathlab.binomial_pmf(10, 3, 0.5), 0.1171875)
        self.assertAlmostEqual(mathlab.normal_cdf(1.96), 0.9750021048517795)
        result = mathlab.bayes(0.01, 0.99, 0.05)
        self.assertAlmostEqual(result["posterior"], 1 / 6)

    def test_geometry_and_finance(self):
        self.assertAlmostEqual(mathlab.circle_area(1), 3.141592653589793)
        self.assertAlmostEqual(mathlab.triangle_area(3, 4, 5), 6.0)
        self.assertAlmostEqual(mathlab.distance(0, 0, 3, 4), 5.0)
        self.assertAlmostEqual(mathlab.compound_interest(1000, 0.05, 10)["amount"], 1628.894626777442)

    def test_statistics_and_sequences(self):
        self.assertAlmostEqual(mathlab.percentile([1, 2, 3, 4], 75), 3.25)
        self.assertAlmostEqual(mathlab.correlation([1, 2, 3], [2, 4, 6]), 1.0)
        self.assertEqual(mathlab.arithmetic_sum(1, 1, 10), 55.0)
        self.assertEqual(mathlab.geometric_sum(1, 2, 5), 31.0)

    def test_invalid_inputs_are_rejected(self):
        with self.assertRaises(mathlab.MathError):
            mathlab.combinations(3, 4)
        with self.assertRaises(mathlab.MathError):
            mathlab.triangle_area(1, 2, 10)
        with self.assertRaises(mathlab.MathError):
            mathlab.normal_cdf(0, 0, 0)


if __name__ == "__main__":
    unittest.main()
