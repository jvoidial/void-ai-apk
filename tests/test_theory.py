"""Tests for the bounded symbolic theory audit."""

import os
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import theory


class TheoryAuditTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="voidai-theory-")
        self.env = patch.dict(os.environ, {"VOIDAI_HOME": self.home})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.home, ignore_errors=True)

    def test_local_metrics_are_bounded_and_consistent(self):
        report = theory.audit(user="theory")
        self.assertTrue(report["ok"])
        self.assertFalse(report["theory_supported"])
        metrics = report["metrics"]
        self.assertGreaterEqual(metrics["k_index"], 0.0)
        self.assertLessEqual(metrics["k_index"], 1.0)
        self.assertGreaterEqual(metrics["geometry_k_index"], 0.0)
        self.assertLessEqual(metrics["geometry_k_index"], 1.0)
        self.assertGreaterEqual(metrics["symmetry"], 0.0)
        self.assertLessEqual(metrics["symmetry"], 1.0)
        self.assertGreater(metrics["decay"], 0.0)
        self.assertLess(metrics["decay"], 1.0)
        self.assertTrue(all(item["ok"] for item in report["checks"]))

    def test_unverified_claims_are_labeled_not_confirmed(self):
        report = theory.audit(user="theory")
        claims = {item["id"]: item for item in report["claims"]}
        for claim_id in ("shroud_metrics", "jesus_detrium", "tesla_resonance"):
            self.assertEqual(claims[claim_id]["status"], "unsupported")
            self.assertEqual(claims[claim_id]["testable"], "no")
        self.assertIn("not testable as stated", report["verdict"])
        self.assertEqual(report["tesla_boundary"]["category"], "tesla_legend")

    def test_text_reports_metrics_claims_and_upgrades(self):
        text = theory.text(user="theory")
        self.assertIn("VOIDAI THEORY AUDIT", text)
        self.assertIn("k_index=", text)
        self.assertIn("Shroud of Turin", text)
        self.assertIn("Detrium decay", text)
        self.assertIn("upgrades:", text)
        self.assertIn("stored forecasts only", text)


if __name__ == "__main__":
    unittest.main()
