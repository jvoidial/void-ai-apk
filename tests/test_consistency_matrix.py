"""Cross-surface consistency for state, geometry, forecast, and magic."""

import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import (  # noqa: E402
    atlas,
    chronovisor,
    codex,
    consciousness,
    engine,
    geometry,
    knowledge_packs,
    metrics,
    predict,
    sacred,
    thresholds,
)


class ConsistencyMatrixTests(unittest.TestCase):
    def setUp(self):
        self.old_home = os.environ.get("VOIDAI_HOME")
        self.tmp = tempfile.TemporaryDirectory(prefix="voidai-consistency-")
        os.environ["VOIDAI_HOME"] = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()
        if self.old_home is None:
            os.environ.pop("VOIDAI_HOME", None)
        else:
            os.environ["VOIDAI_HOME"] = self.old_home

    def test_thresholds_and_decay_constants_match(self):
        self.assertEqual(thresholds.VEIL_THRESHOLD, 0.58)
        self.assertEqual(thresholds.ENERGY_THRESHOLD, 0.34)
        self.assertEqual(thresholds.TEMPORAL_DECAY, 0.82)
        self.assertEqual(engine.VEIL_THRESHOLD, consciousness.VEIL_THRESHOLD)
        self.assertEqual(engine.ENERGY_THRESHOLD, consciousness.ENERGY_THRESHOLD)
        self.assertEqual(consciousness.TEMPORAL_DECAY, consciousness.DETRIUM_DECAY)
        self.assertEqual(engine.VOXEL_LIMIT, consciousness.VOXEL_LIMIT)

    def test_engine_worker_decay_matches_python(self):
        snapshot = engine.snapshot()
        self.assertEqual(snapshot["thresholds"]["worker_temporal_decay"], 0.82)
        self.assertEqual(
            snapshot["thresholds"]["worker_temporal_decay"],
            snapshot["thresholds"]["python_temporal_decay"],
        )
        self.assertEqual(snapshot["decay"]["worker_per_tick"], 0.82)
        self.assertEqual(snapshot["decay"]["python_per_cycle"], 0.82)

    def test_metrics_registry_covers_the_state_surface(self):
        keys = {item["key"] for item in metrics.KEYS}
        expected = {
            "metric:coherence_persistence",
            "metric:energy",
            "metric:energy_threshold",
            "metric:voxel",
            "metric:voxel_limit",
            "metric:active_voxels",
            "metric:mean_voxel_energy",
            "metric:temporal_decay",
            "metric:detrium_decay",
            "metric:temporal_resonance",
            "metric:resonance",
            "metric:resonance_persistence",
            "metric:vitruvian",
            "metric:vitruvian_threshold",
            "metric:shadow_triangle",
            "metric:light_ratio",
            "metric:light_ratio_decay",
            "metric:schumann",
            "metric:geometry",
            "metric:scan_geometry",
        }
        self.assertEqual(expected - keys, set())
        by_key = {item["key"]: item for item in metrics.KEYS}
        self.assertIn("0.34", by_key["metric:energy_threshold"]["formula"])
        self.assertIn("3", by_key["metric:voxel_limit"]["formula"])
        self.assertIn("0.82", by_key["metric:detrium_decay"]["formula"])
        self.assertIn("7.83", by_key["metric:schumann"]["formula"])
        self.assertIn("24", by_key["metric:geometry"]["formula"])

    def test_geometry_and_schumann_match(self):
        scan = geometry.scan()
        self.assertEqual(scan["count"], 24)
        self.assertEqual(len(scan["scan_geometries"]), 18)
        schumann = geometry.schumann()
        self.assertEqual(
            [mode["hz"] for mode in schumann["modes"]],
            [7.83, 14.3, 20.8, 27.3, 33.8],
        )
        self.assertIn("not brainwaves", schumann["disclosure"])

    def test_engine_state_matches_constants(self):
        state = engine.snapshot("consistency", tick=7)
        self.assertEqual(state["thresholds"]["veil_threshold"], thresholds.VEIL_THRESHOLD)
        self.assertEqual(state["thresholds"]["energy_threshold"], thresholds.ENERGY_THRESHOLD)
        self.assertEqual(state["thresholds"]["python_temporal_decay"], thresholds.TEMPORAL_DECAY)
        self.assertEqual(state["thresholds"]["voxel_limit"], engine.VOXEL_LIMIT)
        self.assertEqual(state["persistence"]["mean_layer_amplitude"], state["coherence"])
        self.assertEqual(state["vitruvian_gate"], {"coherence": 0.93, "stability": 0.80})
        self.assertEqual(
            state["vitruvian_crossed"],
            engine.threshold(state["coherence"], state["stability"]),
        )

    def test_consciousness_report_contains_state_links(self):
        detail = consciousness.detail()
        for marker in (
            "Coherence persistence",
            "Voxels",
            "energy_threshold",
            "Geometry",
            "Vitruvian",
            "Detrium-style decay",
            "temporal",
        ):
            self.assertIn(marker, detail)

    def test_prediction_and_chronovisor_are_consistent(self):
        self.assertIn("technology", predict.DOMAINS)
        for name, domain in predict.DOMAINS.items():
            self.assertTrue(domain["not_calculable"], name)
            self.assertTrue(domain["calculable"], name)
        predict.new(
            "Will the consistency test pass?",
            user="consistency",
            domain_name="technology",
        )
        scenarios = chronovisor.scenarios("Will the consistency test pass?", user="consistency")
        self.assertGreaterEqual(len(scenarios["scenarios"]), 3)
        self.assertTrue(scenarios["indicators"])
        self.assertTrue(scenarios["falsifiers"])
        geo = chronovisor.geometry("Will the consistency test pass?", user="consistency")["geometry"]
        self.assertEqual(geo["dimensions"], 3)
        self.assertAlmostEqual(sum(v["probability"] for v in geo["vertices"]), 1.0, places=9)
        self.assertIn(geo["dominant_branch"], {v["name"] for v in geo["vertices"]})
        self.assertEqual(geo["kind"], "probability_simplex")

    def test_magic_surfaces_keep_boundary_labels(self):
        sacred_rows = sacred.lookup("magic", limit=4)["matches"]
        codex_rows = codex.scan("magic")["rows"]
        pack_rows = knowledge_packs.search("magic", limit=4)["results"]
        atlas_rows = atlas.lookup("magic", limit=4)
        self.assertTrue(sacred_rows)
        self.assertTrue(codex_rows)
        self.assertTrue(pack_rows)
        self.assertTrue(atlas_rows)
        self.assertTrue(all(row.get("claim") for row in sacred_rows))
        self.assertTrue(all(row.get("claim") for row in codex_rows))
        status_rows = [row for row in pack_rows if row.get("pack") == "pseudoscience"]
        self.assertTrue(status_rows)
        self.assertTrue(all(row.get("status") and row.get("boundary") for row in status_rows))

    def test_worker_constants_match_python(self):
        worker = (ROOT / "cloudflare-worker" / "worker.js").read_text(encoding="utf-8")
        self.assertIn("const WORKER_VEIL_THRESHOLD = 0.58;", worker)
        self.assertIn("const WORKER_ENERGY_THRESHOLD = 0.34;", worker)
        self.assertIn("const WORKER_TEMPORAL_DECAY = 0.82;", worker)
        self.assertIn("const PY_TEMPORAL_DECAY = 0.82;", worker)
        self.assertIn("const WORKER_VOXEL_LIMIT = 3;", worker)


if __name__ == "__main__":
    unittest.main()
