"""Epidemic, viral and genetic-code arithmetic against textbook values."""

import math
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import virology  # noqa: E402


class HerdImmunityTests(unittest.TestCase):
    def test_measles_threshold(self):
        self.assertAlmostEqual(virology.herd_immunity(12)["percent"], 91.67, delta=0.01)

    def test_moderate_transmission(self):
        self.assertAlmostEqual(virology.herd_immunity(2.5)["percent"], 60.0, delta=0.001)

    def test_no_threshold_below_one(self):
        self.assertEqual(virology.herd_immunity(1.0)["percent"], 0.0)

    def test_invalid_r0_rejected(self):
        with self.assertRaises(ValueError):
            virology.herd_immunity(0)


class GrowthTests(unittest.TestCase):
    def test_rate_and_doubling_time(self):
        row = virology.growth(2.5, 5.0)
        self.assertAlmostEqual(row["growth_rate_per_day"], 0.18326, delta=1e-4)
        self.assertAlmostEqual(row["doubling_time_days"], 3.782, delta=0.01)

    def test_serial_interval_must_be_positive(self):
        with self.assertRaises(ValueError):
            virology.growth(2.5, 0)


class MultiplicityTests(unittest.TestCase):
    def test_moi_one_infects_about_63_percent(self):
        self.assertAlmostEqual(virology.multiplicity(1)["infected_fraction"], 0.6321, delta=1e-4)

    def test_fractions_sum_to_one(self):
        row = virology.multiplicity(0.7)
        self.assertAlmostEqual(row["infected_fraction"] + row["uninfected_fraction"], 1.0)

    def test_negative_moi_rejected(self):
        with self.assertRaises(ValueError):
            virology.multiplicity(-1)


class DecayTests(unittest.TestCase):
    def test_five_half_lives(self):
        row = virology.load_decay(1.0e6, 1.2, 6.0)
        self.assertAlmostEqual(row["remaining"], 31250.0, delta=0.5)
        self.assertAlmostEqual(row["log10_reduction"], math.log10(32), delta=1e-9)

    def test_negative_time_rejected(self):
        with self.assertRaises(ValueError):
            virology.load_decay(1.0, 1.0, -1.0)



class GeneticCodeTests(unittest.TestCase):
    def test_code_shape(self):
        table = virology.codon_table()
        self.assertEqual(table["codon_count"], 64)
        self.assertEqual(table["amino_acid_count"], 20)
        self.assertEqual(table["stop_codons"], ["UAA", "UAG", "UGA"])
        self.assertEqual(table["start_codon"], "AUG")

    def test_translation_of_a_short_reading_frame(self):
        self.assertEqual(virology.translate("AUGGCUUAA")["protein"], "MA*")

    def test_translation_stops_when_asked(self):
        self.assertEqual(
            virology.translate("AUGGCUUAAGGG", stop_at_stop=True)["protein"], "MA*")

    def test_leftover_bases_are_reported(self):
        self.assertEqual(virology.translate("AUGGC")["leftover"], 2)

    def test_dna_is_accepted(self):
        self.assertEqual(virology.translate("ATGGCU")["protein"], "MA")

    def test_reverse_complement(self):
        self.assertEqual(virology.reverse_complement("AUGGC")["reverse_complement"], "GCCAU")

    def test_bad_nucleotide_rejected(self):
        with self.assertRaises(ValueError):
            virology.translate("AUGX")


if __name__ == "__main__":
    unittest.main()
