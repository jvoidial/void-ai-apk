"""The training command must refuse to run on bad hardware or dirty data."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import trainer  # noqa: E402

V2_TRAIN = "training/data/v2/train.jsonl"
V2_VAL = "training/data/v2/val.jsonl"


class EnvironmentTests(unittest.TestCase):
    def test_reports_every_field_the_report_needs(self):
        info = trainer.environment()
        for key in ("python", "executable", "platform", "cuda", "devices",
                    "disk_free_gb", "missing", "ready_for_gpu_training"):
            self.assertIn(key, info)

    def test_missing_packages_are_listed_not_crashed_on(self):
        info = trainer.environment()
        self.assertIsInstance(info["missing"], list)
        self.assertEqual(
            info["ready_for_gpu_training"],
            bool(info["cuda"] and not info["missing"] and info["disk_free_gb"] > 20),
        )

    def test_text_rendering_mentions_readiness(self):
        self.assertIn("ready:", trainer.text_environment(trainer.environment()))


class DataCheckTests(unittest.TestCase):
    def test_v2_dataset_is_clean(self):
        report = trainer.data_check(V2_TRAIN, V2_VAL)
        self.assertTrue(report["train_strict"])
        self.assertTrue(report["val_strict"])
        self.assertEqual(report["contaminated_val_rows"], 0)
        self.assertTrue(report["ok"])

    def test_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            trainer.data_check("nope/train.jsonl", V2_VAL)

    def test_contaminated_rows_fail_the_check(self):
        row = {
            "messages": [
                {"role": "system", "content": "sys"},
                {"role": "user", "content": "what is a virus"},
                {"role": "assistant", "content": "a virus is genetic material in a protein coat"},
            ]
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "same.jsonl"
            path.write_text(json.dumps(row) + "\n", encoding="utf-8")
            report = trainer.data_check(path, path)
        self.assertFalse(report["ok"])
        self.assertGreater(report["contaminated_val_rows"], 0)

    def test_text_rendering_states_the_verdict(self):
        text = trainer.text_data_check(trainer.data_check(V2_TRAIN, V2_VAL))
        self.assertIn("ready to train", text)


class PlanTests(unittest.TestCase):
    def test_defaults_to_chinchilla_budget(self):
        row = trainer.plan(0.6e9, None, "a100", 8)
        self.assertAlmostEqual(row["tokens"], 12e9)
        self.assertTrue(row["chinchilla"])

    def test_explicit_token_budget_is_flagged_as_such(self):
        row = trainer.plan(0.6e9, 120e9, "h100", 8)
        self.assertFalse(row["chinchilla"])
        self.assertGreater(row["cost_usd"], 0)

    def test_text_rendering_includes_cost(self):
        self.assertIn("cost:", trainer.text_plan(trainer.plan(0.6e9, None, "h100", 8)))


class RunTests(unittest.TestCase):
    def test_training_command_targets_the_script(self):
        command = trainer.training_command("a.jsonl", "b.jsonl", "out")
        self.assertIn(str(trainer.TRAIN_SCRIPT), command)
        self.assertIn("--train", command)

    def test_dry_run_does_not_start(self):
        result = trainer.run_training(V2_TRAIN, V2_VAL, "/tmp/voidasi-dry", dry_run=True)
        self.assertFalse(result["started"])
        self.assertEqual(result["reason"], "dry run")
        self.assertIn("--val", result["command"])

    def test_dirty_data_blocks_the_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dirty.jsonl"
            path.write_text('{"messages": []}\n', encoding="utf-8")
            result = trainer.run_training(path, path, "/tmp/voidasi-dirty", dry_run=True)
        self.assertFalse(result["started"])
        self.assertEqual(result["reason"], "data check failed")


MINIMAL_REPORT = {
    "base_model": "/tmp/qwen3-0.6b",
    "train_examples": 629,
    "val_examples": 31,
    "max_steps": 640,
    "epochs": 2.0,
    "max_seq_length": 1024,
    "batch_size": 1,
    "grad_accum": 1,
    "learning_rate": 0.0002,
    "lora_rank": 16,
    "lora_alpha": 32,
    "train_runtime_seconds": 5000.0,
    "train_loss": 1.23,
}


class PublishTests(unittest.TestCase):
    def _report(self, tmp):
        path = Path(tmp) / "training_report.json"
        path.write_text(json.dumps(MINIMAL_REPORT), encoding="utf-8")
        return path

    def test_scan_finds_host_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "card.md").write_text("weights at /tmp/x\nclean\n", encoding="utf-8")
            leaks = trainer.scan_host_paths(tmp)
        self.assertEqual(len(leaks), 1)
        self.assertEqual(leaks[0]["file"], "card.md")

    def test_scan_ignores_relative_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "card.md").write_text("--output dist/voidasi-gpt-0.6b\n", encoding="utf-8")
            self.assertEqual(trainer.scan_host_paths(tmp), [])

    def test_publish_renders_clean_card(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = trainer.publish(str(self._report(tmp)), str(Path(tmp) / "card"))
        self.assertTrue(result["rendered"])
        self.assertEqual(result["host_path_leaks"], [])
        self.assertFalse(result["uploaded"])

    def test_publish_refuses_when_host_paths_appear(self):
        original = trainer.scan_host_paths
        trainer.scan_host_paths = lambda directory: [{"file": "README.md", "line": 1, "text": "/tmp/x"}]
        try:
            with tempfile.TemporaryDirectory() as tmp:
                result = trainer.publish(str(self._report(tmp)), str(Path(tmp) / "card"), upload=True)
        finally:
            trainer.scan_host_paths = original
        self.assertFalse(result["uploaded"])
        self.assertIn("refusing", result["error"])

    def test_publish_reports_a_broken_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = trainer.publish(str(Path(tmp) / "missing.json"), str(Path(tmp) / "card"))
        self.assertFalse(result["rendered"])
        self.assertIn("error", result)


if __name__ == "__main__":
    unittest.main()
