"""Free-tier 8B QLoRA plumbing: resume, checkpoints, and safe defaults."""

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "train_qlora", ROOT / "training" / "train_qlora.py"
)
TRAIN = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(TRAIN)

PUBLISH_SPEC = importlib.util.spec_from_file_location(
    "hf_publish", ROOT / "scripts" / "hf_publish.py"
)
PUBLISH = importlib.util.module_from_spec(PUBLISH_SPEC)
PUBLISH_SPEC.loader.exec_module(PUBLISH)


class QLoRAArgumentTests(unittest.TestCase):
    def test_resume_and_checkpoint_options_exist(self):
        argv = [
            "train_qlora.py",
            "--resume-from-checkpoint",
            "auto",
            "--max-steps",
            "300",
            "--save-steps",
            "25",
            "--eval-steps",
            "50",
            "--hub-model-id",
            "VOIDASI/voidasi-astra-adapter",
        ]
        with mock.patch.object(sys, "argv", argv):
            args = TRAIN.parse_args()
        self.assertEqual(args.resume_from_checkpoint, "auto")
        self.assertEqual(args.max_steps, 300)
        self.assertEqual(args.save_steps, 25)
        self.assertEqual(args.eval_steps, 50)
        self.assertEqual(args.hub_model_id, "VOIDASI/voidasi-astra-adapter")
        self.assertTrue(args.hub_private)

    def test_latest_checkpoint_uses_numeric_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("checkpoint-9", "checkpoint-100", "checkpoint-20"):
                (Path(tmp) / name).mkdir()
            found = TRAIN.latest_checkpoint(tmp)
        self.assertEqual(found.name, "checkpoint-100")


class FreeRunTests(unittest.TestCase):
    def test_shell_script_defaults_to_adapter_only(self):
        text = (ROOT / "scripts" / "free_8b_qlora.sh").read_text(encoding="utf-8")
        self.assertIn("RESUME=\"${RESUME:-auto}\"", text)
        self.assertIn("--save-steps", text)
        self.assertIn("--resume-from-checkpoint", text)
        self.assertIn("--hub-model-id", text)
        self.assertIn("MERGE:-0", text)
        self.assertNotRegex(text, r"hf_[A-Za-z0-9]{20,}")

    def test_server_accepts_an_adapter(self):
        text = (ROOT / "scripts" / "serve_hf_model.py").read_text(encoding="utf-8")
        self.assertIn('--adapter', text)
        self.assertIn("PeftModel.from_pretrained", text)

    def test_publish_accepts_adapter_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "adapter_config.json").write_text("{}", encoding="utf-8")
            (path / "adapter_model.safetensors").write_bytes(b"stub")
            files = PUBLISH.validate_model_dir(path)
        self.assertEqual({item.name for item in files}, {"adapter_config.json", "adapter_model.safetensors"})

    def test_publish_ignores_checkpoint_directories_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "adapter_config.json").write_text("{}", encoding="utf-8")
            (path / "adapter_model.safetensors").write_bytes(b"stub")
            checkpoint = path / "checkpoint-25"
            checkpoint.mkdir()
            (checkpoint / "adapter_model.safetensors").write_bytes(b"stub")
            files = PUBLISH.validate_model_dir(path)
            with_checks = PUBLISH.validate_model_dir(path, include_checkpoints=True)
        self.assertEqual({item.name for item in files}, {"adapter_config.json", "adapter_model.safetensors"})
        self.assertEqual(len(with_checks), 3)

    def test_hub_checkpoint_restore_script_is_present(self):
        text = (ROOT / "scripts" / "sync_hf_checkpoints.py").read_text(encoding="utf-8")
        self.assertIn("snapshot_download", text)
        self.assertIn('allow_patterns=["checkpoint-*/**"]', text)


if __name__ == "__main__":
    unittest.main()
