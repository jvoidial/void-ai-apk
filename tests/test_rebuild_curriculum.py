"""The published corpus must be rebuildable from committed inputs."""

import json
import os
import subprocess
import sys
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "rebuild_curriculum.sh"
REVIEWED = ROOT / "training" / "data" / "reviewed" / "corpus.jsonl"
BUILDER = ROOT / "scripts" / "build_v2_dataset.py"


class RebuildCurriculumTests(TestCase):
    def test_the_rebuild_script_exists_and_names_its_inputs(self):
        self.assertTrue(SCRIPT.is_file())
        self.assertTrue(os.access(SCRIPT, os.X_OK), "the rebuild script should be executable")
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("training/data/reviewed/corpus.jsonl", text)
        self.assertIn("scripts/build_curriculum.py", text)
        self.assertIn("scripts/build_v2_dataset.py", text)
        self.assertIn("--publish", text)
        self.assertIn("--check", text)

    def test_the_reviewed_corpus_is_committed_and_readable(self):
        self.assertTrue(REVIEWED.is_file(), "the reviewed corpus is an input, not a build artifact")
        rows = [json.loads(line) for line in REVIEWED.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertGreater(len(rows), 500)
        for row in rows[:50]:
            self.assertIn("messages", row)
            self.assertTrue(any(m["role"] == "user" for m in row["messages"]))

    def test_the_builder_refuses_to_build_nothing(self):
        result = subprocess.run(
            [sys.executable, str(BUILDER), "--source", str(ROOT / "no-such-file.jsonl"),
             "--out-dir", "/tmp/voidai-empty-build"],
            capture_output=True, text=True,
        )
        self.assertNotEqual(0, result.returncode)
        self.assertIn("missing source", result.stderr + result.stdout)

    def test_docs_point_at_the_rebuild_script(self):
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("scripts/rebuild_curriculum.sh", agents)
