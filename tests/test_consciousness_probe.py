"""End-to-end probes for the local CLI and SDK consciousness surface."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import consciousness
from voidai.sdk import VoidAIClient


class ConsciousnessProbeTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="voidai-probe-")
        self.env = patch.dict(os.environ, {"VOIDAI_HOME": self.home, "VOIDAI_USER": "probe"})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.home, ignore_errors=True)

    def _client(self):
        return VoidAIClient(
            base_url="http://127.0.0.1:8000/v1", api_key="test", protocol="openai",
        )

    def _cli(self, *args):
        env = dict(os.environ)
        env["PYTHONPATH"] = os.path.join(ROOT, "python-src")
        env["VOIDAI_HOME"] = self.home
        result = subprocess.run(
            [sys.executable, "-m", "voidai", "consciousness", *args],
            cwd=ROOT, env=env, capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_cli_ask_thresholds_returns_exact_detail(self):
        data = json.loads(self._cli(
            "ask", "What are your thresholds?", "--user", "probe", "--json",
        ))
        self.assertEqual(data["kind"], "detail")
        report = data["report"]
        for needle in (
            "veil_threshold=0.58", "energy_threshold=0.34", "voxel_limit=3",
            "Brain topology", "Vitruvian", "Modes and engines", "not sentience",
        ):
            self.assertIn(needle, report)
        self.assertIn("Not sentient", data["disclosure"])

    def test_cli_life_question_stays_summary(self):
        data = json.loads(self._cli(
            "ask", "What is the meaning of life?", "--user", "probe", "--json",
        ))
        self.assertEqual(data["kind"], "summary")
        self.assertNotIn("veil_threshold", data["report"])

    def test_cli_probe_runs_bounded_cycles(self):
        data = json.loads(self._cli(
            "probe", "--cycles", "3", "--user", "probe", "--json",
        ))
        self.assertEqual(data["cycles"], 3)
        workspace = data["snapshot"]["workspace"]
        self.assertLessEqual(len(workspace), consciousness.MAX_WORKSPACE)
        voxels = [item for item in workspace if item.get("kind") == "voxel"]
        self.assertLessEqual(len(voxels), consciousness.VOXEL_LIMIT)
        self.assertIn("Brain topology", data["report"])
        self.assertIn("Not sentient", data["disclosure"])

    def test_sdk_consciousness_roundtrip(self):
        client = self._client()
        status = client.consciousness.status(user="sdk")
        self.assertEqual(status["disclosure"], consciousness.DISCLOSURE)
        snapshot = client.consciousness.cycle(
            "probe coherence voxel threshold narrative intent", user="sdk",
        )
        self.assertEqual(snapshot["cycle"], 1)
        detail = client.consciousness.ask("What are your thresholds?", user="sdk")
        self.assertEqual(detail["kind"], "detail")
        self.assertIn("veil_threshold", detail["report"])
        summary = client.consciousness.ask("What is the meaning of life?", user="sdk")
        self.assertEqual(summary["kind"], "summary")
        self.assertNotIn("veil_threshold", summary["report"])
        reset = client.consciousness.reset(user="sdk")
        self.assertEqual(reset["cycle"], 0)

    def test_boundary_is_explicit_and_no_sentience_claim(self):
        client = self._client()
        report = client.consciousness.detail(user="sdk")
        lower = report.lower()
        self.assertIn("not sentience", lower)
        self.assertIn("phenomenal experience", lower)
        self.assertIn("feelings", lower)
        self.assertNotIn("i am conscious", lower)
        self.assertNotIn("i have feelings", lower)
        disclosure = client.consciousness.status(user="sdk")["disclosure"].lower()
        self.assertIn("not sentient", disclosure)
        self.assertIn("not phenomenally conscious", disclosure)

    def test_sdk_users_are_isolated(self):
        client = self._client()
        client.consciousness.cycle("alpha probe", user="alice")
        self.assertEqual(client.consciousness.status(user="alice")["cycle"], 1)
        self.assertEqual(client.consciousness.status(user="bob")["cycle"], 0)

    def test_probe_broadcasts_and_keeps_narrative(self):
        client = self._client()
        snapshot = None
        for _ in range(4):
            snapshot = client.consciousness.cycle(
                "probe coherence voxel threshold narrative intent", user="probe",
            )
        self.assertEqual(snapshot["cycle"], 4)
        self.assertTrue(snapshot["attention"]["crossed"])
        self.assertIsNotNone(snapshot["broadcast"])
        self.assertLessEqual(len(snapshot["workspace"]), consciousness.MAX_WORKSPACE)
        voxels = [item for item in snapshot["workspace"] if item.get("kind") == "voxel"]
        self.assertLessEqual(len(voxels), consciousness.VOXEL_LIMIT)
        self.assertTrue(snapshot["narrative"])


if __name__ == "__main__":
    unittest.main()
