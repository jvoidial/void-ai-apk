"""Tests for the read-only dependency upgrade scanner."""

import importlib.util
import os
import tempfile
import unittest
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = importlib.util.spec_from_file_location(
    "upgrade_scan", os.path.join(ROOT, "scripts", "upgrade_scan.py")
)
upgrade_scan = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(upgrade_scan)


class UpgradeScanTests(unittest.TestCase):
    def test_parses_requirements_and_skips_options(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "requirements.txt"
            path.write_text(
                "# comment\n"
                "requests>=2.0  # inline\n"
                "torch\n"
                "flask[async]>=3.0; python_version >= '3.9'\n"
                "-r other.txt\n"
                "git+https://example.invalid/pkg.git\n",
                encoding="utf-8",
            )
            rows = upgrade_scan.parse_requirements(path)
        self.assertEqual(rows, [
            ("requests", ">=2.0"),
            ("torch", ""),
            ("flask", ">=3.0"),
        ])

    def test_classifies_latest_versions(self):
        self.assertEqual(upgrade_scan.classify("==1.2.3", "1.2.4"), "behind")
        self.assertEqual(upgrade_scan.classify(">=1.0", "1.5"), "newer")
        self.assertEqual(upgrade_scan.classify("==1.2.3", "1.2.3"), "current")
        self.assertEqual(upgrade_scan.classify("", "9.9"), "unbounded")

    def test_classifies_without_packaging(self):
        old_version = upgrade_scan.Version
        old_specifier = upgrade_scan.SpecifierSet
        upgrade_scan.Version = None
        upgrade_scan.SpecifierSet = None
        try:
            self.assertEqual(upgrade_scan.classify("==1.2.3", "1.2.4"), "behind")
            self.assertEqual(upgrade_scan.classify(">=1.0", "1.5"), "newer")
            self.assertEqual(upgrade_scan.classify("==1.2.3", "1.2.3"), "current")
            self.assertEqual(upgrade_scan.classify("", "9.9"), "unbounded")
        finally:
            upgrade_scan.Version = old_version
            upgrade_scan.SpecifierSet = old_specifier

    def test_repository_requirements_are_bounded(self):
        for relative in upgrade_scan.REQUIREMENT_FILES:
            path = Path(ROOT) / relative
            for package, spec in upgrade_scan.parse_requirements(path):
                self.assertTrue(spec, "%s in %s has no version bound" % (package, relative))

    def test_markdown_puts_pinned_behind_first(self):
        rows = [
            {"file": "a.txt", "package": "alpha", "spec": ">=1", "latest": "2", "status": "newer", "error": ""},
            {"file": "b.txt", "package": "beta", "spec": "==1", "latest": "2", "status": "behind", "error": ""},
        ]
        report = upgrade_scan.markdown(rows)
        self.assertLess(report.index("beta"), report.index("alpha"))
        self.assertIn("Pinned behind", report)


if __name__ == "__main__":
    unittest.main()
