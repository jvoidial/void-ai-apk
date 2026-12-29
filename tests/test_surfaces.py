"""Every product surface has to answer: modes, bot, terminal, brains, API, SDK.

scripts/surfaces_check.py holds the checks so they can also be run by hand
against a release. The API and SDK checks start a real server on loopback with a
stub upstream, so they cover the request path without a model or a network.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from unittest import TestCase

from voidai import phb

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("surfaces_check", ROOT / "scripts" / "surfaces_check.py")
surfaces = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(surfaces)


def _failed(rows):
    return [row for row in rows if not row["ok"]]


class SurfaceTests(TestCase):
    def test_all_thirteen_modes_build_a_prompt_a_chat_block_and_a_lens(self):
        rows = surfaces.check_modes()
        self.assertEqual([], _failed(rows))
        self.assertEqual(13, len(rows))
        self.assertEqual(set(phb.MODES), {row["name"].split(":", 1)[1] for row in rows})

    def test_terminal_lists_every_mode_and_prints_each_prompt(self):
        rows = {row["name"]: row for row in surfaces.check_terminal()}
        self.assertTrue(rows["terminal:modes"]["ok"], rows["terminal:modes"])
        self.assertTrue(rows["terminal:mode-prompts"]["ok"], rows["terminal:mode-prompts"])
        self.assertTrue(rows["terminal:bot-cli"]["ok"], rows["terminal:bot-cli"])

    def test_bot_answers_and_round_trips_a_session(self):
        rows = {row["name"]: row for row in surfaces.check_bot()}
        self.assertTrue(rows["bot:ask"]["ok"], rows["bot:ask"])
        self.assertTrue(rows["bot:session"]["ok"], rows["bot:session"])
        self.assertTrue(rows["bot:attach"]["ok"], rows["bot:attach"])

    def test_every_brain_answers(self):
        rows = surfaces.check_brains()
        self.assertEqual([], _failed(rows))
        self.assertGreaterEqual(len(rows), 11)

    def test_virtual_machine_lenses_and_routes(self):
        rows = {row["name"]: row for row in surfaces.check_vm_and_notebook()}
        self.assertTrue(rows["vm:route"]["ok"], rows["vm:route"])

    def test_the_ml_api_and_the_sdk_speak_to_each_other(self):
        rows = {row["name"]: row for row in surfaces.check_api_and_sdk()}
        for name in ("api:GET /health", "api:POST /v1/chat/completions",
                     "api:POST /api/chat", "api:POST /api/astra/chat",
                     "sdk:chat", "sdk:astra_status"):
            self.assertTrue(rows[name]["ok"], rows[name])
