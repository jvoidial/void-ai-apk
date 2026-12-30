"""Every version string in the tree, and whether the tracks agree."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import versions  # noqa: E402


class VersionAuditTests(unittest.TestCase):
    def setUp(self):
        self.data = versions.audit()
        self.values = {entry["label"]: entry["version"] for entry in self.data["entries"]}

    def test_every_source_is_read(self):
        self.assertGreaterEqual(len(self.data["entries"]), 6)
        for entry in self.data["entries"]:
            self.assertTrue(entry["found"], entry["path"])
            self.assertTrue(entry["version"], entry["label"])

    def test_package_track_matches(self):
        self.assertEqual(self.values["python"], self.values["pyproject"])

    def test_release_track_matches(self):
        # The index is derived from a published release, so a version bump is
        # legitimately one ahead of it until the index commit lands. Anything
        # wider than one patch release, or a lag without release notes, is drift.
        app = self.values["app"]
        index = self.values["releases"]
        if app == index:
            return
        self.assertTrue(versions._one_ahead(app, index), "%s vs %s" % (app, index))
        self.assertEqual(self.values["changelog"], app)

    def test_changelog_is_current_or_one_ahead(self):
        app = versions._numbers(self.values["app"])
        log = versions._numbers(self.values["changelog"])
        self.assertIn(log, (app, (app[0], app[1], app[2] + 1)))

    def test_all_checks_pass(self):
        failures = [item for item in self.data["checks"] if not item["ok"]]
        self.assertEqual(failures, [])
        self.assertTrue(self.data["consistent"])


class OutsideSourceTreeTests(unittest.TestCase):
    def test_a_wheel_install_reports_nothing_to_compare(self):
        original = versions.ROOT
        versions.ROOT = Path(tempfile.mkdtemp())
        try:
            data = versions.audit()
            text = versions.text(data)
        finally:
            versions.ROOT = original
        self.assertTrue(data["consistent"])
        self.assertEqual(data["checks"], [])
        self.assertIn("no source tree", data["note"])
        self.assertNotIn("FAIL", text)
        self.assertNotIn("drift found", text)


class VersionCliTests(unittest.TestCase):
    def test_cli_json_exits_zero_when_consistent(self):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "python-src")
        result = subprocess.run(
            [sys.executable, "-m", "voidai", "versions", "--json"],
            cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["consistent"])


if __name__ == "__main__":
    unittest.main()
