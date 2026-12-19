"""Smoke every command the cross-reference audit reports as untested."""

import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CASES = (
    ("academics", ["protein"]),
    ("awaken", []),
    ("mindmap", []),
    ("retrieve", ["test"]),
    ("understand", ["test"]),
    ("virtualise", ["explain"]),
    ("vmap", ["explain"]),
    ("xref", ["audit"]),
)


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "python-src")
    return subprocess.run(
        [sys.executable, "-m", "voidai", *args],
        cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120,
    )


class CommandSmokeTests(unittest.TestCase):
    def test_each_command_runs_offline(self):
        for name, extra in CASES:
            with self.subTest(command=name):
                result = run(name, *extra)
                self.assertEqual(result.returncode, 0, result.stderr[:400])
                self.assertTrue(result.stdout.strip(), "%s printed nothing" % name)


if __name__ == "__main__":
    unittest.main()
