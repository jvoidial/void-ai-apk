"""Tests for the hosted all-versions verifier."""

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "verify_hosted_versions", ROOT / "scripts" / "verify_hosted_versions.py"
)
VERIFY = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = VERIFY
SPEC.loader.exec_module(VERIFY)


class HostedVersionsTests(unittest.TestCase):
    def test_text_report_marks_pass_and_warning(self):
        report = {
            "ok": True,
            "checks": [{"name": "CLI", "ok": True, "output": "voidai 0.7.13"}],
            "warnings": [{"name": "Android APK", "path": "android-app/app/build"}],
        }
        text = VERIFY.text_report(report)
        self.assertIn("PASS", text)
        self.assertIn("Android APK", text)
        self.assertIn("overall: PASS", text)

    def test_source_checks_find_client_directories(self):
        checks = {item["name"]: item for item in VERIFY.source_checks()}
        self.assertTrue(checks["android source"]["ok"])
        self.assertTrue(checks["ios source"]["ok"])
        self.assertTrue(checks["desktop source"]["ok"])
        self.assertTrue(checks["terminal source"]["ok"])

    def test_endpoint_constants_are_workers(self):
        self.assertTrue(VERIFY.MAIN_WORKER.endswith(".workers.dev"))
        self.assertTrue(VERIFY.ASTRA_WORKER.endswith(".workers.dev"))

    def test_huggingface_profile_constant(self):
        self.assertEqual(VERIFY.HF_PROFILE, "https://huggingface.co/VOIDASI")
        self.assertEqual(
            VERIFY.HF_PROFILE_API,
            "https://huggingface.co/api/users/VOIDASI/overview",
        )


if __name__ == "__main__":
    unittest.main()
