"""Cross-surface coherence audit tests."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import atlas, coherence, discover, phb
from voidai.sdk import VoidAIClient


class CoherenceTests(unittest.TestCase):
    def test_report_passes_and_covers_every_requested_term(self):
        data = coherence.report("coherence-test")
        self.assertTrue(data["ok"], [item for item in data["checks"] if not item["ok"]])
        self.assertEqual(data["missing"], [])
        self.assertEqual(set(data["terms"]), set(coherence.REQUIRED_TERMS))
        for term, row in data["terms"].items():
            with self.subTest(term=term):
                self.assertGreater(row["count"], 0, term)
        self.assertEqual(data["counts"]["modes"], len(phb.MODES))
        self.assertGreaterEqual(data["counts"]["atlas_entries"], 1900)
        self.assertEqual(data["counts"]["pack_entries"], 1357)
        self.assertGreater(data["counts"]["word_keys"], 7000)
        self.assertIn("not", data["disclosure"].lower())

    def test_engine_continuity_vitruvian_and_persona_are_connected(self):
        data = coherence.report("coherence-test")
        state = data["state"]
        for key in ("coherence", "stability", "energy", "veil", "portal", "thresholds", "vitruvian"):
            self.assertIn(key, state)
        self.assertIn("gate", state["vitruvian"])
        self.assertIn("persona", data["terms"])
        self.assertIn("alice", data["terms"])
        self.assertIn("voxels", data["terms"])
        self.assertIn("chronovisor", data["terms"])
        self.assertIn("base_model", data["model"])
        self.assertIn("ready", data["model"])
        self.assertIn("production_ready", data["model"])

    def test_sdk_exposes_coherence_and_universe(self):
        client = VoidAIClient(base_url="http://127.0.0.1:1", protocol="openai")
        self.assertTrue(client.coherence.report("coherence-test")["ok"])
        expected = atlas.universe_stats()["entries"]
        self.assertEqual(client.atlas.universe("vitruvian", limit=1)["total"], expected)

    def test_discover_exposes_the_same_universe_counts(self):
        data = discover.indexes()
        by_name = {item["name"]: item for item in data["indexes"]}
        self.assertIn("universe", by_name)
        universe = by_name["universe"]
        self.assertEqual(universe["entries"], atlas.universe_stats()["entries"])
        self.assertEqual(universe["pack_entries"], 1357)
        self.assertGreater(universe["word_keys"], 7000)
        self.assertIn("not live search", universe["boundary"].lower())


if __name__ == "__main__":
    unittest.main()
