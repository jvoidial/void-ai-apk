"""Tests for the safety-first medical triage helper."""

import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import medical


class MedicalTests(unittest.TestCase):
    def test_chest_pain_is_emergency(self):
        result = medical.triage("crushing chest pain and shortness of breath", region="US")
        self.assertEqual(result["urgency"], "emergency")
        self.assertTrue(result["seek_care"])
        self.assertIn("911", result["action"])
        self.assertTrue(result["not_diagnosis"])
        self.assertIn("Not medical advice", result["disclosure"])

    def test_stroke_suicide_and_anaphylaxis_are_emergency(self):
        for text in ("face droop and slurred speech", "I am suicidal", "anaphylaxis with throat swelling"):
            self.assertEqual(medical.triage(text)["urgency"], "emergency", text)

    def test_infant_fever_is_emergency(self):
        result = medical.triage("fever", age=0.1, temperature_c=38.2)
        self.assertEqual(result["urgency"], "emergency")
        self.assertIn("infant", " ".join(result["red_flags"]))

    def test_high_temperature(self):
        self.assertEqual(medical.triage("feeling unwell", temperature_c=40.2)["urgency"], "emergency")
        self.assertEqual(medical.triage("feeling unwell", temperature_c=39.6)["urgency"], "urgent")

    def test_urgent_and_routine(self):
        self.assertEqual(medical.triage("fever and vomiting")["urgency"], "urgent")
        self.assertEqual(medical.triage("mild sore throat")["urgency"], "routine")
        self.assertFalse(medical.triage("mild sore throat")["seek_care"])

    def test_region_number(self):
        self.assertEqual(medical.triage("chest pain", region="UK")["emergency_number"], "999")
        self.assertEqual(
            medical.triage("chest pain", region="ZZ")["emergency_number"],
            medical.EMERGENCY_NUMBERS["DEFAULT"],
        )

    def test_diagnosis_refusal(self):
        result = medical.triage("diagnose me: what disease do i have?")
        self.assertTrue(result["diagnosis_refused"])
        self.assertIn("cannot diagnose", result["diagnosis_note"])

    def test_bmi_and_bsa(self):
        bmi = medical.bmi(70, 1.75)
        self.assertAlmostEqual(bmi["bmi"], 22.86, places=2)
        self.assertEqual(bmi["category"], "healthy range")
        bsa = medical.bsa(70, 175)
        self.assertAlmostEqual(bsa["bsa_m2"], 1.845, places=3)
        with self.assertRaises(medical.MedicalError):
            medical.bmi(0, 1.75)

    def test_text_disclosure(self):
        self.assertIn("not a clinically validated triage system", medical.text())


class MedicalCliTests(unittest.TestCase):
    def _run(self, *args):
        env = dict(os.environ)
        env["PYTHONPATH"] = os.path.join(ROOT, "python-src")
        return subprocess.run(
            [sys.executable, "-m", "voidai", *args],
            cwd=ROOT, env=env, text=True, capture_output=True,
        )

    def test_cli_triage(self):
        proc = self._run("medical", "triage", "crushing chest pain", "--region", "UK")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("EMERGENCY", proc.stdout)
        self.assertIn("999", proc.stdout)

    def test_sdk_triage(self):
        from voidai.sdk import VoidAIClient
        client = VoidAIClient(base_url="http://127.0.0.1:9", api_key="test", protocol="openai")
        self.assertEqual(client.medical.triage("fever and vomiting")["urgency"], "urgent")
        self.assertEqual(client.medical.triage("chest pain")["urgency"], "emergency")


if __name__ == "__main__":
    unittest.main()
