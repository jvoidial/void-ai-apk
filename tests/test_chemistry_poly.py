"""Chemistry and exact-polynomial arithmetic against handbook values."""

import json
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import chemistry, poly  # noqa: E402


class FormulaTests(unittest.TestCase):
    def test_molar_masses(self):
        cases = {
            "H2O": 18.015,
            "NaCl": 58.44,
            "C6H12O6": 180.156,
            "Ca(OH)2": 74.093,
            "CuSO4.5H2O": 249.685,
            "H2SO4": 98.079,
        }
        for formula, expected in cases.items():
            self.assertAlmostEqual(
                chemistry.molar_mass(formula)["molar_mass_g_mol"],
                expected, delta=0.05, msg=formula)

    def test_hydrogen_mass_percent_in_water(self):
        self.assertAlmostEqual(
            chemistry.molar_mass("H2O")["mass_percent"]["H"], 11.19, delta=0.02)

    def test_unknown_element_is_rejected(self):
        with self.assertRaises(ValueError):
            chemistry.molar_mass("Xx2")

    def test_empty_formula_is_rejected(self):
        with self.assertRaises(ValueError):
            chemistry.composition("")


class BalanceTests(unittest.TestCase):
    def test_methane_combustion(self):
        self.assertEqual(
            chemistry.balance("CH4 + O2 -> CO2 + H2O")["coefficients"], [1, 2, 1, 2])

    def test_iron_oxide(self):
        self.assertEqual(
            chemistry.balance("Fe + O2 -> Fe2O3")["coefficients"], [4, 3, 2])

    def test_propane(self):
        self.assertEqual(
            chemistry.balance("C3H8 + O2 -> CO2 + H2O")["coefficients"], [1, 5, 3, 4])

    def test_ammonia(self):
        self.assertEqual(
            chemistry.balance("N2 + H2 -> NH3")["coefficients"], [1, 3, 2])

    def test_missing_arrow_is_rejected(self):
        with self.assertRaises(ValueError):
            chemistry.balance("CH4 + O2")


class GasAndSolutionTests(unittest.TestCase):
    def test_stp_molar_volume(self):
        row = chemistry.ideal_gas(pressure_atm=1.0, moles_n=1.0, temperature_k=273.15)
        self.assertAlmostEqual(row["volume_l"], 22.414, delta=0.01)

    def test_solving_for_moles(self):
        row = chemistry.ideal_gas(pressure_atm=1.0, volume_l=22.414, temperature_k=273.15)
        self.assertEqual(row["solved_for"], "moles")
        self.assertAlmostEqual(row["moles"], 1.0, delta=0.001)

    def test_two_unknowns_are_rejected(self):
        with self.assertRaises(ValueError):
            chemistry.ideal_gas(pressure_atm=1.0, volume_l=2.0)

    def test_strong_acid_ph(self):
        self.assertAlmostEqual(chemistry.ph(0.01)["ph"], 2.0, delta=0.001)

    def test_weak_acid_ph(self):
        self.assertAlmostEqual(chemistry.ph(0.1, ka=1.8e-5)["ph"], 2.87, delta=0.02)

    def test_methane_free_energy(self):
        row = chemistry.gibbs(-890.3, -0.242, 298.15)
        self.assertAlmostEqual(row["delta_g_kj"], -818.1, delta=0.5)
        self.assertTrue(row["spontaneous"])

    def test_nernst_potential(self):
        self.assertAlmostEqual(chemistry.nernst(1.10, 2, 1e-6)["e_v"], 1.2775, delta=0.001)


class PolyTests(unittest.TestCase):
    def test_square_of_a_binomial(self):
        self.assertEqual(poly.format_poly(poly.mul("x+1", "x+1")), "x^2 + 2x + 1")

    def test_product(self):
        self.assertEqual(poly.format_poly(poly.mul("2x-3", "x+4")), "2x^2 + 5x - 12")

    def test_exact_division(self):
        row = poly.divide("x^2-1", "x-1")
        self.assertEqual(row["quotient"], "x + 1")
        self.assertTrue(row["exact"])

    def test_division_with_remainder(self):
        self.assertEqual(poly.divide("x^2+1", "x-1")["remainder"], "2")

    def test_gcd(self):
        self.assertEqual(poly.gcd("x^2-1", "x^2-2x+1")["gcd"], "x - 1")

    def test_gcd_absorbs_a_factor(self):
        self.assertEqual(poly.gcd("x^3-x", "x^2-1")["gcd"], "x^2 - 1")

    def test_derivative_and_integral(self):
        self.assertEqual(poly.format_poly(poly.derivative("x^3+2x")), "3x^2 + 2")
        self.assertEqual(poly.format_poly(poly.integral("3x^2+2")), "x^3 + 2x")

    def test_evaluation(self):
        self.assertEqual(poly.evaluate("x^2-3x+2", 4)["value"], "6")

    def test_exact_roots(self):
        self.assertEqual(poly.roots("x^2-3x+2")["roots"], ["1", "2"])

    def test_irrational_roots(self):
        values = poly.roots("x^2-2")["roots"]
        self.assertAlmostEqual(values[1], 1.414213562, delta=1e-6)

    def test_fraction_coefficients_are_exact(self):
        self.assertEqual(poly.evaluate("1/2x^2+x", 2)["value"], "4")

    def test_high_degree_roots_are_rejected(self):
        with self.assertRaises(poly.PolyError):
            poly.roots("x^3-1")

    def test_division_by_zero_is_rejected(self):
        with self.assertRaises(poly.PolyError):
            poly.divide("x^2", "0")

    def test_repeat_calls_are_identical(self):
        self.assertEqual(json.dumps(poly.scan(), sort_keys=True),
                         json.dumps(poly.scan(), sort_keys=True))


class CommandTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "voidai"] + list(args),
            cwd=str(ROOT), capture_output=True, text=True, timeout=120,
            env={"PYTHONPATH": str(ROOT / "python-src"),
                 "PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(ROOT)})

    def test_chemistry_balance(self):
        result = self.run_cli("chemistry", "balance", "Fe + O2 -> Fe2O3")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("4 Fe + 3 O2 -> 2 Fe2O3", result.stdout)

    def test_poly_scan(self):
        result = self.run_cli("poly", "scan", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["gcd"], "x - 1")


if __name__ == "__main__":
    unittest.main()
