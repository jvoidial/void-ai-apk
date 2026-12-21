"""States of matter, isotope, and science discovery indexes."""

import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import discover, isotopes, states_of_matter  # noqa: E402


class StatesOfMatterTests(unittest.TestCase):
    def test_index_is_bounded_and_physical(self):
        data = states_of_matter.scan()
        self.assertGreaterEqual(data["count"], 20)
        self.assertIn("classical", data["categories"])
        self.assertIn("high-energy", data["categories"])
        self.assertEqual(
            data["source"],
            "https://en.wikipedia.org/wiki/List_of_states_of_matter",
        )
        self.assertIn("not a complete list", data["disclosure"].lower())

    def test_lookup_plasma(self):
        data = states_of_matter.lookup("plasma")
        self.assertTrue(any(item["id"] == "plasma" for item in data["matches"]))


class IsotopeTests(unittest.TestCase):
    def test_tritium_and_trithuim(self):
        data = isotopes.scan()
        self.assertGreaterEqual(data["count"], 10)
        tritium = isotopes.lookup("tritium")
        self.assertTrue(any(item["id"] == "tritium" for item in tritium["matches"]))
        alias = isotopes.lookup("trithuim")
        self.assertEqual(alias["resolved"], "tritium")
        self.assertIn("not a standard isotope name", alias["note"])
        self.assertTrue(any(item["id"] == "tritium" for item in alias["matches"]))


class DiscoveryScienceIndexTests(unittest.TestCase):
    def test_indexes_include_science_and_states(self):
        data = discover.indexes()
        by_name = {item["name"]: item for item in data["indexes"]}
        for name in (
            "biology", "chemistry", "genome", "proteins", "clinical",
            "states_of_matter", "isotopes", "curevax",
        ):
            self.assertIn(name, by_name)
        self.assertGreaterEqual(by_name["states_of_matter"]["count"], 20)
        self.assertGreaterEqual(by_name["isotopes"]["count"], 10)
        self.assertEqual(by_name["isotopes"]["tritium"], "3H")
        self.assertEqual(by_name["curevax"]["status"], "not-found")
        self.assertEqual(by_name["curevax"]["hashes"], [])

    def test_full_report_has_science_sections(self):
        data = discover.full()
        self.assertGreaterEqual(data["states_of_matter"]["count"], 20)
        self.assertGreaterEqual(data["isotopes"]["count"], 10)
        self.assertEqual(data["science_indexes"]["curevax"]["hashes"], [])


class ScienceCliTests(unittest.TestCase):
    def test_cli_states_and_isotopes(self):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "python-src")
        for args, marker in (
            (["states"], "STATES OF MATTER"),
            (["states", "plasma"], "STATES OF MATTER: plasma"),
            (["isotopes"], "ISOTOPES"),
            (["isotopes", "trithuim"], "ISOTOPES: trithuim"),
        ):
            result = subprocess.run(
                [sys.executable, "-m", "voidai", *args],
                cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn(marker, result.stdout)


if __name__ == "__main__":
    unittest.main()
