import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import continuity


class CalibrationReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "calibrate_kpi.py"), "--top", "3", "--quick"],
            capture_output=True,
            text=True,
        )
        cls.report = json.loads(cls.result.stdout)

    def test_calibration_passes(self):
        self.assertEqual(self.result.returncode, 0)
        self.assertTrue(self.report["ok"])
        self.assertEqual(self.report["configs"], 18)
        self.assertGreater(self.report["passing"], 0)

    def test_previous_bound_fails_retention(self):
        self.assertFalse(self.report["previous"]["retention"])
        self.assertTrue(self.report["current"]["retention"])

    def test_narrative_is_the_predictor(self):
        correlations = self.report["correlations"]
        self.assertGreater(correlations["narrative_vs_retention"], 0.5)
        self.assertLess(abs(correlations["resonance_vs_retention"]), 0.3)
        self.assertLess(abs(correlations["k_index_vs_update"]), 0.3)

    def test_recommendation_keeps_controller_defaults(self):
        recommended = self.report["recommended"]
        self.assertEqual(recommended["veil"], 0.58)
        self.assertEqual(recommended["energy"], 0.34)
        self.assertEqual(recommended["decay"], 0.82)
        self.assertEqual(recommended["narrative"], 16)


class ContinuityRecallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="voidai-recall-")
        self.previous_home = os.environ.get("VOIDAI_HOME")
        os.environ["VOIDAI_HOME"] = self.temp.name

    def tearDown(self):
        if self.previous_home is None:
            os.environ.pop("VOIDAI_HOME", None)
        else:
            os.environ["VOIDAI_HOME"] = self.previous_home
        self.temp.cleanup()

    def test_seed_survives_fourteen_distractors(self):
        continuity.tick(user="recall", text="My name is Jacob. Remember the blue lantern code: BLUE-7.", reply="Noted.")
        for index in range(14):
            continuity.tick(user="recall", text="Distractor %d about weather." % index, reply="Noted.")
        context = continuity.context("recall", "what do you remember about the blue lantern code?")
        self.assertIn("BLUE-7", context)
        self.assertIn("Jacob", context)

    def test_update_replaces_stale_code(self):
        continuity.tick(user="recall", text="Remember the blue lantern code: BLUE-7.", reply="Noted.")
        for index in range(4):
            continuity.tick(user="recall", text="Distractor %d about weather." % index, reply="Noted.")
        continuity.tick(user="recall", text="Update the blue lantern code to BLUE-9.", reply="Updated.")
        for index in range(4):
            continuity.tick(user="recall", text="Distractor %d about weather." % index, reply="Noted.")
        context = continuity.context("recall", "what is my blue lantern code?")
        self.assertIn("BLUE-9", context)
        self.assertNotIn("BLUE-7", context)

    def test_cold_query_has_no_context(self):
        continuity.tick(user="recall", text="The blue lantern code is BLUE-7.", reply="Noted.")
        self.assertEqual(continuity.context("recall", "tell me a joke"), "")
