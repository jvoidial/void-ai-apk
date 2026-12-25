import unittest

from voidai import markov


class MarkovTests(unittest.TestCase):
    def test_stationary_distribution(self):
        result = markov.stationary("0.9,0.1;0.5,0.5")
        self.assertTrue(result["converged"])
        self.assertAlmostEqual(result["stationary"][0], 5 / 6, places=8)
        self.assertAlmostEqual(result["stationary"][1], 1 / 6, places=8)
        self.assertAlmostEqual(sum(result["stationary"]), 1.0, places=12)

    def test_normalizes_unnormalized_rows(self):
        rows = markov.normalize([[9, 1], [1, 1]])
        self.assertAlmostEqual(sum(rows[0]), 1.0)
        self.assertAlmostEqual(sum(rows[1]), 1.0)

    def test_simulation_is_deterministic_for_a_seed(self):
        matrix = [[0.5, 0.5], [0.5, 0.5]]
        first = markov.simulate(matrix, steps=32, seed=7)
        second = markov.simulate(matrix, steps=32, seed=7)
        self.assertEqual(first["path"], second["path"])
        self.assertEqual(len(first["path"]), 33)
        self.assertEqual(sum(first["visits"]), 33)

    def test_entropy_rate_bounds(self):
        deterministic = markov.entropy_rate([[1.0, 0.0], [0.0, 1.0]])
        self.assertAlmostEqual(deterministic["entropy_rate_bits"], 0.0)
        uniform = markov.entropy_rate([[0.5, 0.5], [0.5, 0.5]])
        self.assertAlmostEqual(uniform["entropy_rate_bits"], 1.0)

    def test_invalid_matrices_are_rejected(self):
        with self.assertRaises(markov.MarkovError):
            markov.parse_matrix([[1, 0], [0]])
        with self.assertRaises(markov.MarkovError):
            markov.parse_matrix([[-1, 2], [1, 1]])
        with self.assertRaises(markov.MarkovError):
            markov.parse_matrix([[0, 0], [1, 1]])

    def test_disclosure_is_present(self):
        self.assertIn("not a forecast", markov.stationary([[1.0]])["disclosure"])


if __name__ == "__main__":
    unittest.main()
