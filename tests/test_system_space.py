"""The VOIDASI System Space renders data derived from the package."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPACE = ROOT / "hf-spaces" / "voidasi-system"
SCRIPT = ROOT / "scripts" / "build_system_space.py"

sys.path.insert(0, str(ROOT / "python-src"))

from voidai import __version__, phb  # noqa: E402


class SystemSpaceTests(unittest.TestCase):
    def test_required_files_exist(self):
        for name in ("README.md", "index.html", "style.css", "app.js", "system.json"):
            self.assertTrue((SPACE / name).is_file(), name)

    def test_data_matches_the_package(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--check"],
            cwd=ROOT, capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_version_matches_the_package(self):
        data = json.loads((SPACE / "system.json").read_text(encoding="utf-8"))
        self.assertEqual(data["version"], __version__)

    def test_every_mode_is_listed(self):
        data = json.loads((SPACE / "system.json").read_text(encoding="utf-8"))
        self.assertEqual([mode["id"] for mode in data["modes"]], list(phb.MODES))
        self.assertEqual(data["counts"]["modes"], len(phb.MODES))

    def test_pages_name_the_mode_count(self):
        count = str(len(phb.MODES))
        for name in ("README.md", "index.html"):
            text = (SPACE / name).read_text(encoding="utf-8")
            self.assertIn("%s modes" % count, text, name)

    def test_check_reports_drift(self):
        stale = json.loads((SPACE / "system.json").read_text(encoding="utf-8"))
        stale["counts"]["modes"] = 1
        stale["modes"] = stale["modes"][:1]
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "space"
            copy.mkdir()
            for name in ("README.md", "index.html", "system.json"):
                (copy / name).write_text((SPACE / name).read_text(encoding="utf-8"), encoding="utf-8")
            (copy / "system.json").write_text(json.dumps(stale), encoding="utf-8")
            script = Path(tmp) / "build.py"
            script.write_text(
                SCRIPT.read_text(encoding="utf-8")
                .replace('SPACE = ROOT / "hf-spaces" / "voidasi-system"', "SPACE = Path(%r)" % str(copy)),
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, str(script), "--check"],
                cwd=ROOT, capture_output=True, text=True, timeout=120,
                env=dict(os.environ, PYTHONPATH=str(ROOT / "python-src")),
            )
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("drift", proc.stdout)


if __name__ == "__main__":
    unittest.main()


BOT = ROOT / "hf-spaces" / "voidasi-bot"
BOT_SCRIPT = ROOT / "scripts" / "build_bot_space.py"


class BotSpaceVersionTests(unittest.TestCase):
    def test_version_matches_the_package(self):
        proc = subprocess.run(
            [sys.executable, str(BOT_SCRIPT), "--check"],
            cwd=ROOT, capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("VOIDASI BOT " + __version__,
                      (BOT / "index.html").read_text(encoding="utf-8"))

    def test_release_index_matches_the_latest_tag(self):
        data = json.loads((BOT / "releases.json").read_text(encoding="utf-8"))
        latest = data["latest"]
        self.assertRegex(latest, r"^v\d+\.\d+\.\d+$")
        self.assertTrue((BOT / "releases" / (latest + ".json")).is_file())
