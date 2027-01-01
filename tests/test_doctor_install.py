"""Doctor must name a stale installed package instead of hiding it."""

import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import commands  # noqa: E402


class InstallStatusTests(unittest.TestCase):
    def test_running_from_the_checkout_is_ok(self):
        entry = commands._install_status(commands.__file__, ROOT)
        self.assertTrue(entry["ok"], entry)
        self.assertNotIn("hint", entry)

    def test_a_snapshot_elsewhere_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = pathlib.Path(tmp) / "voidai"
            fake.mkdir()
            (fake / "commands.py").write_text("", encoding="utf-8")
            entry = commands._install_status(str(fake / "commands.py"), ROOT)
        self.assertFalse(entry["ok"])
        self.assertIn("pip install -e .", entry["hint"])
        self.assertEqual(sorted(entry["modules_missing"]), ["chemistry", "poly", "virology"])

    def test_no_checkout_is_not_a_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            previous = os.getcwd()
            os.chdir(tmp)
            try:
                entry = commands._install_status("/nowhere/voidai/commands.py", tmp)
            finally:
                os.chdir(previous)
        self.assertTrue(entry["ok"])
        self.assertEqual(entry["note"], "not running from a checkout")


class ReleaseCommandTests(unittest.TestCase):
    def test_release_without_a_subcommand_prints_usage(self):
        result = subprocess.run(
            [sys.executable, "-m", "voidai", "release"],
            cwd=str(ROOT), capture_output=True, text=True, timeout=120,
            env={"PYTHONPATH": str(ROOT / "python-src"),
                 "PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(ROOT)})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("usage: voidai release", result.stdout)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
