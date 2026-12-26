import unittest

from voidai import readiness


class ReadinessTests(unittest.TestCase):
    def test_report_has_checks_and_boundary(self):
        report = readiness.audit()
        self.assertTrue(report["ok"])
        self.assertIn("checks", report)
        self.assertIn("blockers", report)
        self.assertFalse(report["production_ready"])
        self.assertIn("does not claim superintelligence", report["disclosure"])

    @unittest.skipUnless(
        (readiness.ROOT / readiness.PREVIEW_DIR).is_dir(),
        "preview artifacts are local build outputs, not tracked files",
    )
    def test_preview_is_complete(self):
        report = readiness.audit()
        preview = [item for item in report["checks"] if item["name"] == "preview artifacts"][0]
        self.assertTrue(preview["ok"])

    def test_text_reports_not_ready(self):
        rendered = readiness.text(readiness.audit())
        self.assertIn("production model: NOT READY", rendered)
        blockers = " ".join(readiness.audit()["blockers"])
        self.assertIn("CUDA GPU", blockers)
        self.assertIn("production artifacts", blockers)


if __name__ == "__main__":
    unittest.main()
