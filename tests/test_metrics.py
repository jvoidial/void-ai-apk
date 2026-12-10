"""Tests for the bounded symbolic metric key registry."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import atlas, metrics


class MetricTests(unittest.TestCase):
    def test_registry_covers_requested_keys(self):
        keys = {item["key"] for item in metrics.KEYS}
        self.assertEqual(len(metrics.KEYS), 34)
        for expected in (
            "metric:coherence", "metric:coherence_persistence", "metric:energy",
            "metric:energy_threshold", "metric:veil", "metric:veil_state",
            "metric:state", "metric:voxel", "metric:voxel_limit",
            "metric:active_voxels", "metric:mean_voxel_energy",
            "metric:temporal_decay", "metric:detrium_decay", "metric:k_index",
            "metric:k_space", "metric:attention", "metric:broadcast",
            "metric:narrative", "metric:self_model", "metric:metacognition",
            "metric:resonance", "metric:resonance_persistence", "metric:vitruvian",
            "metric:symmetry", "metric:vitruvian_threshold", "metric:threshold",
            "metric:temporal_resonance", "metric:mode",
            "metric:shadow_triangle", "metric:light_ratio",
            "metric:light_ratio_decay", "metric:schumann",
            "metric:geometry", "metric:scan_geometry",
        ):
            self.assertIn(expected, keys)

    def test_audit_passes(self):
        report = metrics.audit()
        self.assertTrue(report["ok"], report)
        self.assertEqual(report["invalid"], [])
        self.assertEqual(report["keys"], 34)

    def test_live_values_are_bounded(self):
        live = metrics.scan()["live"]
        for name in (
            "energy", "coherence", "narrative", "k_index", "resonance",
            "symmetry", "vitruvian_k_index", "mean_voxel_energy",
            "shadow_triangle_area", "shadow_ratio", "light", "light_ratio",
            "light_ratio_decay",
        ):
            self.assertGreaterEqual(live[name], 0.0, name)
            self.assertLessEqual(live[name], 1.0, name)
        self.assertEqual(live["veil_threshold"], 0.58)
        self.assertEqual(live["energy_threshold"], 0.34)
        self.assertEqual(live["temporal_decay"], 0.82)
        self.assertEqual(live["voxel_limit"], 3)
        self.assertEqual(live["schumann_fundamental_hz"], 7.83)
        self.assertEqual(live["geometry_count"], 24)
        self.assertEqual(live["scan_geometries"], 18)

    def test_context_keeps_boundary_and_live_values(self):
        text = metrics.context(
            "find coherence persistence energy veil states voxels thresholds keys"
        )
        self.assertIn("[METRICS]", text)
        for key in (
            "metric:coherence", "metric:coherence_persistence", "metric:energy",
            "metric:veil", "metric:voxel", "metric:threshold",
        ):
            self.assertIn(key, text)
        self.assertIn("live: energy=", text)
        self.assertIn("None of this is physical energy", text)
        self.assertEqual(metrics.context("plain unrelated question"), "")

    def test_text_reports_thresholds(self):
        text = metrics.text()
        self.assertIn("VOIDAI METRIC KEYS", text)
        self.assertIn("metric:coherence_persistence", text)
        self.assertIn("veil threshold: 0.58", text)
        self.assertIn("energy threshold: 0.34", text)
        self.assertIn("temporal decay: 0.82", text)
        self.assertIn("voxels:", text)
        self.assertIn("k-index:", text)
        self.assertIn("shadow triangle:", text)
        self.assertIn("light_ratio:", text)
        self.assertIn("Schumann: 7.83", text)
        self.assertIn("geometry: 24 shapes", text)
        self.assertIn("None of this is physical energy", text)

    def test_atlas_includes_metrics_and_word_keys(self):
        report = atlas.scan()
        self.assertIn("metrics", report["sources"])
        for word in ("coherence", "persistence", "energy", "veil", "voxel", "threshold"):
            self.assertTrue(atlas.word_key(word)["ok"], word)

    def test_bot_prompt_includes_metrics_context(self):
        import tempfile
        from voidai import bot

        old_home = os.environ.get("VOIDAI_HOME")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                os.environ["VOIDAI_HOME"] = tmp
                session = bot.VoidBot(None, mode="research", user_id="metrics-test")
                prompt = session._compose_prompt(
                    "Show coherence persistence energy veil states voxels thresholds.",
                    [],
                )
                self.assertIn("[METRICS]", prompt)
                self.assertIn("metric:coherence_persistence", prompt)
                self.assertIn("None of this is physical energy", prompt)
        finally:
            if old_home is None:
                os.environ.pop("VOIDAI_HOME", None)
            else:
                os.environ["VOIDAI_HOME"] = old_home


if __name__ == "__main__":
    unittest.main()
