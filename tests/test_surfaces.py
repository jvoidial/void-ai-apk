"""Every product surface has to answer: modes, bot, terminal, brains, API, SDK.

scripts/surfaces_check.py holds the checks so they can also be run by hand
against a release. The API and SDK checks start a real server on loopback with a
stub upstream, so they cover the request path without a model or a network.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import TestCase

from voidai import metrics, phb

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

    def test_the_alice_stack_is_present_and_wired(self):
        rows = surfaces.check_core_alice_stack()
        self.assertEqual([], _failed(rows))
        self.assertEqual(
            {"core:persona", "core:phb", "core:continuity", "core:engine",
             "core:vitruvian", "core:voxels", "core:energy-thresholds",
             "core:chronovisor", "core:godcode-vortex", "core:prompt-wiring",
             "core:cli-commands", "core:indexes",
             "core:domains"},
            {row["name"] for row in rows})

    def test_every_new_index_answers_from_the_cli(self):
        for command in (("atlas", "index"), ("metrics", "index"),
                        ("brain", "parts"), ("isotopes", "weights")):
            result = subprocess.run(
                [sys.executable, "-m", "voidai", *command],
                capture_output=True, text=True, timeout=180,
                env=dict(os.environ, PYTHONPATH=str(ROOT / "python-src")),
                cwd=tempfile.gettempdir())
            self.assertEqual(0, result.returncode, result.stderr[-400:])
            self.assertGreater(len(result.stdout.strip()), 100, command)

    def test_metric_keys_cover_the_indexed_systems(self):
        keys = {item["key"] for item in metrics.KEYS}
        for key in ("metric:atomic_weights", "metric:markov_links",
                    "metric:deterministic_energy", "metric:mode_geometry",
                    "metric:atlas_index", "metric:shadow_triangle",
                    "metric:light_ratio", "metric:temporal_decay",
                    "metric:coherence_persistence", "metric:voxel"):
            self.assertIn(key, keys)

    def test_worker_commands_fall_back_to_local_engines(self):
        for command in ("brain", "vortex"):
            result = subprocess.run([sys.executable, "-m", "voidai", command, "--json"],
                                    capture_output=True, text=True, timeout=120,
                                    env=dict(os.environ, PYTHONPATH=str(ROOT / "python-src")),
                                    cwd=tempfile.gettempdir())
            self.assertEqual(0, result.returncode, result.stderr[-400:])
            self.assertTrue(json.loads(result.stdout), command)

    def test_virtual_machine_lenses_and_routes(self):
        rows = {row["name"]: row for row in surfaces.check_vm_and_notebook()}
        self.assertTrue(rows["vm:route"]["ok"], rows["vm:route"])

    def test_the_ml_api_and_the_sdk_speak_to_each_other(self):
        rows = {row["name"]: row for row in surfaces.check_api_and_sdk()}
        for name in ("api:GET /health", "api:POST /v1/chat/completions",
                     "api:POST /api/chat", "api:POST /api/astra/chat",
                     "sdk:chat", "sdk:astra_status"):
            self.assertTrue(rows[name]["ok"], rows[name])
