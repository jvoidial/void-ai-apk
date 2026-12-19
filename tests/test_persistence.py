"""Dwell times, peak prominence, band entropy, and threshold shares."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import consciousness, persistence  # noqa: E402

USER = "persistence-test"


class ProminenceTests(unittest.TestCase):
    def test_two_peaks_pair_with_their_basins(self):
        peaks = persistence.prominence([0, 1, 0, 2, 0])["peaks"]
        self.assertEqual([(row["index"], row["value"], row["prominence"]) for row in peaks],
                         [(3, 2, 2), (1, 1, 1)])

    def test_a_monotonic_series_has_no_peaks(self):
        self.assertEqual(persistence.prominence([0, 1, 2, 3, 4])["total"], 0)

    def test_a_plateau_yields_one_peak(self):
        peaks = persistence.prominence([0, 1, 1, 0])["peaks"]
        self.assertEqual(len(peaks), 1)
        self.assertEqual(peaks[0]["prominence"], 1.0)

    def test_prominence_is_never_negative(self):
        for row in persistence.prominence([3, 1, 2, 1, 3, 0, 2])["peaks"]:
            self.assertGreaterEqual(row["prominence"], 0.0)


class DwellTests(unittest.TestCase):
    def test_runs_above_the_threshold(self):
        data = persistence.dwell([1, 1, 0, 1], 0.5)
        self.assertEqual(data["above"]["runs"], [2, 1])
        self.assertEqual(data["above"]["mean"], 1.5)
        self.assertEqual(data["above"]["max"], 2)
        self.assertEqual(data["below"]["runs"], [1])

    def test_all_above_is_one_run(self):
        data = persistence.dwell([1, 1, 1], 0.5)
        self.assertEqual(data["above"]["count"], 1)
        self.assertEqual(data["below"]["count"], 0)


class EntropyTests(unittest.TestCase):
    def test_uniform_bins_are_maximal(self):
        data = persistence.entropy([0, 1, 2, 3, 4, 5, 6, 7], 8)
        self.assertAlmostEqual(data["entropy_bits"], 3.0, places=6)
        self.assertAlmostEqual(data["normalized"], 1.0, places=6)

    def test_a_constant_series_has_zero_entropy(self):
        data = persistence.entropy([0.5] * 8, 8)
        self.assertEqual(data["entropy_bits"], 0.0)


class SeriesTests(unittest.TestCase):
    def test_series_length_matches_the_span(self):
        state = consciousness.load(USER)
        state["cycle"] = 40
        consciousness.save(state, USER)
        data = persistence.series(USER, "coherence", 12)
        self.assertEqual(len(data["values"]), 12)
        self.assertEqual(data["ticks"], sorted(data["ticks"]))

    def test_unknown_field_is_rejected(self):
        with self.assertRaises(ValueError):
            persistence.series(USER, "vibes", 8)

    def test_veil_shares_sum_to_one(self):
        observed = persistence.thresholds(USER, 24)["observed"]
        total = observed["veil_thin"] + observed["veil_translucent"] + observed["veil_opaque"]
        self.assertAlmostEqual(total, 1.0, places=3)
        for value in observed.values():
            self.assertGreaterEqual(value, 0.0)
            self.assertLessEqual(value, 1.0)


class PersistenceCliTests(unittest.TestCase):
    def test_cli_report_json(self):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "python-src")
        result = subprocess.run(
            [sys.executable, "-m", "voidai", "persistence", "report", "16", "--json", "-u", USER],
            cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertIn("peaks", payload)
        self.assertIn("entropy", payload)


if __name__ == "__main__":
    unittest.main()
