"""Every mode, index, and read-only command must answer.

The audit lives in scripts/systems_check.py so it can also run by hand against a
release. These tests are the part CI enforces: a mode that stops building its
prompt, an index that returns nothing, or a command that dies is a failure.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from unittest import TestCase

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
