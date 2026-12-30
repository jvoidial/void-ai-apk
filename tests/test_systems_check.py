"""Every mode, index, and read-only command must answer.

The audit lives in scripts/systems_check.py so it can also run by hand against a
release. These tests are the part CI enforces: a mode that stops building its
prompt, an index that returns nothing, or a command that dies is a failure.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from voidai import phb

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("systems_check", ROOT / "scripts" / "systems_check.py")
systems_check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(systems_check)


class SystemsCheckTests(TestCase):
    def test_every_mode_builds_its_own_prompt(self):
        rows = systems_check.check_modes()
        failed = [row for row in rows if not row["ok"]]
        self.assertEqual([], failed)
        self.assertEqual(len(rows), len(phb.MODES))

    def test_every_index_returns_rows(self):
        rows = systems_check.check_indexes()
        failed = [row for row in rows if not row["ok"]]
        self.assertEqual([], failed)
        self.assertGreaterEqual(len(rows), 25)

    def test_every_read_only_command_answers(self):
        rows = systems_check.check_commands()
        failed = [row for row in rows if not row["ok"]]
        self.assertEqual([], failed)
        self.assertGreaterEqual(len(rows), 30)

    def test_the_free_energy_boundary_is_not_science(self):
        data = systems_check._boundary()
        self.assertEqual(1, data["total"])

    def test_a_sidecar_covers_an_artifact(self):
        self.assertTrue(systems_check._needs_checksum("VOID-AI-1.8.64-release.apk"))
        self.assertTrue(systems_check._needs_checksum("voidasi-gpt-0.6b-Q4_K_M.gguf"))

    def test_prose_and_keys_need_no_sidecar(self):
        for name in ("LICENSE", "LICENSE-GPL-3.0.txt", "README.md",
                     "THIRD_PARTY_NOTICES.md", "ml-dsa-65-public.pem",
                     "release-manifest.json", "release-manifest.json.mldsa65.sig",
                     "SHA256SUMS"):
            self.assertFalse(systems_check._needs_checksum(name), name)

    def test_a_manifest_entry_covers_an_artifact(self):
        assets = [
            {"name": "voidasi-gpt-0.6b-Q4_K_M.gguf", "url": "u1", "size": 396706304},
            {"name": "MANIFEST.json", "url": "u2", "size": 900},
            {"name": "BARE.gguf", "url": "u3", "size": 10},
        ]
        manifest = {"artifacts": [{"file": "voidasi-gpt-0.6b-Q4_K_M.gguf", "sha256": "ab"}]}

        def fake_gh(args):
            if args[:2] == ["release", "list"]:
                return [{"tagName": "v9.9.9"}]
            if args[:2] == ["release", "view"]:
                return {"assets": assets}
            return manifest

        with patch.object(systems_check, "_gh", side_effect=fake_gh):
            rows = systems_check.check_releases(1)
        self.assertEqual(["release:v9.9.9"], [row["name"] for row in rows])
        self.assertFalse(rows[0]["ok"])
        self.assertIn("BARE.gguf", rows[0]["detail"])
        self.assertNotIn("Q4_K_M", rows[0]["detail"])
