import contextlib
import io
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import science


def capture_stdout():
    stream = io.StringIO()
    return contextlib.redirect_stdout(stream), stream


class ScienceTests(unittest.TestCase):
    def test_constants(self):
        result = science.constants()
        self.assertEqual(result["constants"]["c"], 299792458.0)
        self.assertAlmostEqual(result["constants"]["G"], 6.67430e-11)
        self.assertIn("not a laboratory", result["disclosure"])

    def test_convert(self):
        self.assertAlmostEqual(science.convert(1, "km", "m")["result"], 1000.0)
        self.assertAlmostEqual(science.convert(0, "C", "F")["result"], 32.0)
        self.assertAlmostEqual(science.convert(100, "C", "K")["result"], 373.15)
        self.assertAlmostEqual(science.convert(1, "kWh", "J")["result"], 3.6e6)
        self.assertAlmostEqual(science.convert(1, "mile", "km")["result"], 1.609344)
        with self.assertRaises(science.ScienceError):
            science.convert(1, "kg", "m")

    def test_molar_mass(self):
        self.assertAlmostEqual(science.molar_mass("H2O")["molar_mass_g_mol"], 18.015)
        self.assertAlmostEqual(science.molar_mass("C6H12O6")["molar_mass_g_mol"], 180.156)
        self.assertAlmostEqual(science.molar_mass("Ca(OH)2")["molar_mass_g_mol"], 74.092)
        self.assertEqual(science.molar_mass("NaCl")["composition"], {"Na": 1, "Cl": 1})
        with self.assertRaises(science.ScienceError):
            science.molar_mass("Xx2")
        with self.assertRaises(science.ScienceError):
            science.molar_mass("Ca(OH2")

    def test_ph_and_dilution(self):
        self.assertAlmostEqual(science.ph(0.001)["ph"], 3.0)
        result = science.dilution(c1=1.0, v1=1.0, c2=None, v2=10.0)
        self.assertEqual(result["solved"], "c2")
        self.assertAlmostEqual(result["value"], 0.1)
        with self.assertRaises(science.ScienceError):
            science.dilution(c1=1.0, v1=1.0, c2=1.0, v2=1.0)

    def test_astronomy(self):
        orbit = science.orbital_period(1.496e11, 1.989e30)
        self.assertAlmostEqual(orbit["period_days"], 365.2, delta=0.5)
        escape = science.escape_velocity(5.972e24, 6.371e6)
        self.assertGreater(escape["escape_velocity_m_s"], 11000)
        radius = science.schwarzschild_radius(1.989e30)
        self.assertAlmostEqual(radius["schwarzschild_radius_m"], 2953.0, delta=5.0)

    def test_genetics(self):
        self.assertEqual(science.dna_complement("ACGT")["complement"], "TGCA")
        self.assertEqual(science.transcribe("ACGT")["mrna"], "ACGU")
        self.assertEqual(science.translate("AUGUUU")["protein"], "MF")
        self.assertEqual(science.translate("AUGUAA")["protein"], "M")
        self.assertEqual(science.gc_content("GGCCAT")["gc"], 4)
        binary = science.dna_binary("ACGT")
        self.assertEqual(binary["binary"], "00011011")
        self.assertEqual(binary["bits"], 8)
        self.assertEqual(binary["bytes"], 1)
        self.assertEqual(science.binary_dna(binary["binary"])["dna"], "ACGT")
        with self.assertRaises(science.ScienceError):
            science.dna_complement("ACGU")
        with self.assertRaises(science.ScienceError):
            science.binary_dna("000")

    def test_rf_and_uv(self):
        self.assertAlmostEqual(science.rf_wavelength(3.5e9)["wavelength_m"], 0.0857, places=3)
        self.assertAlmostEqual(science.rf_frequency(0.0857)["frequency_hz"], 3.5e9, delta=1e7)
        photon = science.photon_energy(280)
        self.assertGreater(photon["energy_ev"], 4.0)
        self.assertEqual(science.uv_band(365)["band"], "UVA")
        self.assertEqual(science.uv_band(300)["band"], "UVB")
        self.assertEqual(science.uv_band(254)["band"], "UVC")
        self.assertEqual(science.uv_index_category(2)["category"], "low")
        self.assertEqual(science.uv_index_category(11)["category"], "extreme")
        loss = science.friis_path_loss(3.5e9, 100)
        self.assertGreater(loss["path_loss_db"], 80)
        self.assertAlmostEqual(science.dbm_to_watts(0)["watts"], 0.001)
        self.assertAlmostEqual(science.watts_to_dbm(1)["dbm"], 30)
        self.assertAlmostEqual(science.power_density(1, 10)["power_density_w_m2"], 1 / (400 * math.pi), places=6)

    def test_microbiology(self):
        self.assertAlmostEqual(science.bacterial_growth(100, 30, 60)["population"], 400)
        self.assertAlmostEqual(science.cfu_per_ml(50, 1e-6, 0.1)["cfu_per_ml"], 5e8)
        self.assertEqual(science.reverse_complement("ATGC")["reverse_complement"], "GCAT")
        orfs = science.find_orfs("ATGAAATAG", min_aa=1)
        self.assertEqual(orfs["count"], 1)
        self.assertEqual(orfs["orfs"][0]["protein"], "MK")

    def test_cli(self):
        from voidai.commands import cmd_science

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_science(["convert", "1", "km", "m"])
        self.assertEqual(code, 0)
        self.assertIn("1000.0", stream.getvalue())

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_science(["molar", "H2O"])
        self.assertEqual(code, 0)
        self.assertIn("18.015", stream.getvalue())

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_science(["binary", "ACGT"])
        self.assertEqual(code, 0)
        self.assertIn("00011011", stream.getvalue())


if __name__ == "__main__":
    unittest.main()
