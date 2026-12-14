"""Tests for the full VOIDASI DeepSeek build orchestrator."""

import contextlib
import importlib.util
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "build_voidasi_full", ROOT / "scripts" / "build_voidasi_full.py"
)
BUILD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = BUILD
SPEC.loader.exec_module(BUILD)


class BuildVoidasiFullTests(unittest.TestCase):
    def test_dry_run_uses_deepseek_base_and_teacher(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = BUILD.main(["--json"])
        self.assertEqual(code, 0)
        plan = json.loads(out.getvalue())
        self.assertTrue(plan["dry_run"])
        self.assertEqual(plan["base"]["id"], "deepseek-ai/DeepSeek-R1-0528-Qwen3-8B")
        self.assertEqual(plan["base"]["license"], "MIT")
        self.assertEqual(plan["teacher"]["model"], "deepseek-v4.1-flash-1214")
        commands = {stage["name"]: stage for stage in plan["stages"]}
        teacher_command = " ".join(commands["teacher"]["command"])
        train_command = " ".join(commands["train"]["command"])
        self.assertIn("training/teacher_dataset.py", teacher_command)
        self.assertIn("training/train_qlora.py", train_command)
        self.assertIn("DeepSeek-R1-0528-Qwen3-8B", train_command)

    def test_run_requires_attestations(self):
        with self.assertRaises(SystemExit):
            BUILD.main([
                "--run",
                "--teacher-base-url", "https://example.invalid/v1",
                "--prompts", str(ROOT / "training" / "eval_prompts.jsonl"),
            ])

    def test_deepseek_bases_are_registered(self):
        self.assertIn("deepseek-r1-qwen3-8b", BUILD.ownmodel.BASE_MODELS)
        self.assertIn("deepseek-r1-qwen-32b", BUILD.ownmodel.BASE_MODELS)
        self.assertEqual(
            BUILD.ownmodel.BASE_MODELS["deepseek-r1-qwen3-8b"]["license"], "MIT"
        )


if __name__ == "__main__":
    unittest.main()
