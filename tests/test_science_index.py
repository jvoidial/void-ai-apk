"""The science index must be internally consistent and recomputable."""

import unittest

from voidai import atlas, science


class VerifyTests(unittest.TestCase):
    def test_every_numeric_entry_recomputes(self):
        self.assertEqual(science.verify_index(), [])

    def test_numeric_entries_exist(self):
        numeric = [entry for entry in science.INDEX if "compute" in entry]
        self.assertGreaterEqual(len(numeric), 25)

    def test_entries_are_complete(self):
        for entry in science.INDEX:
            for field in ("id", "title", "category", "claim", "summary", "source", "url"):
                self.assertTrue(entry.get(field), "%s missing %s" % (entry.get("id"), field))

    def test_ids_are_unique(self):
        ids = [entry["id"] for entry in science.INDEX]
        self.assertEqual(len(ids), len(set(ids)))

    def test_non_numeric_entries_carry_a_status(self):
        for entry in science.INDEX:
            if "compute" not in entry:
                self.assertTrue(entry.get("status"), "%s has no status" % entry["id"])


class ValueTests(unittest.TestCase):
    def test_tsirelson_is_two_root_two(self):
        self.assertAlmostEqual(science.index_by_id("tsirelson")["value"], 2.8284271247461903)

    def test_pair_production_threshold(self):
        self.assertAlmostEqual(science.index_by_id("pair-production")["value"], 1.021997, places=6)

    def test_bohr_radius(self):
        self.assertAlmostEqual(science.index_by_id("bohr-radius")["value"], 5.29177210903e-11,
                               places=22)

    def test_rydberg_energy(self):
        self.assertAlmostEqual(science.index_by_id("rydberg-energy")["value"], 13.605693122994,
                               places=9)

    def test_inverse_fine_structure(self):
        self.assertAlmostEqual(science.index_by_id("fine-structure-inverse")["value"],
                               137.035999084, places=9)


class OpenProblemTests(unittest.TestCase):
    def test_millennium_has_seven(self):
        self.assertEqual(len(science.millennium()), 7)

    def test_only_poincare_is_solved(self):
        solved = [entry["id"] for entry in science.millennium()
                  if str(entry["status"]).startswith("solved")]
        self.assertEqual(solved, ["poincare"])

    def test_open_problems_are_labelled_open(self):
        self.assertGreaterEqual(len(science.open_problems()), 6)
        for entry in science.open_problems():
            self.assertEqual(entry["status"], "open")

    def test_solved_problems_name_a_solver(self):
        for entry in science.solved_problems():
            self.assertIn(":", entry["status"])


class AtlasTests(unittest.TestCase):
    def test_science_rows_reach_the_atlas(self):
        rows = [entry for entry in atlas.ENTRIES if entry["source"] == "science"]
        self.assertEqual(len(rows), len(science.INDEX))

    def test_lookup_finds_a_constant(self):
        hits = atlas.lookup("fine structure constant", limit=5)
        self.assertTrue(hits)
        self.assertIn("science", {hit["source"] for hit in hits})


if __name__ == "__main__":
    unittest.main()
