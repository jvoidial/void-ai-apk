"""Tests for the Hugging Face publish helper."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import hf_publish


class HuggingFacePublishTests(unittest.TestCase):
    def test_dry_run_reports_files_without_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = Path(tmp)
            (model / "config.json").write_text("{}", encoding="utf-8")
            (model / "model.safetensors").write_bytes(b"weights")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = hf_publish.main([
                    "--model-dir", str(model),
                    "--repo-id", "example/voidai",
                    "--dry-run",
                ])
            self.assertEqual(code, 0)
            plan = json.loads(out.getvalue())
            self.assertTrue(plan["dry_run"])
            self.assertTrue(plan["private"])
            self.assertIn("model.safetensors", plan["files"])

    def test_missing_config_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = Path(tmp)
            (model / "model.safetensors").write_bytes(b"weights")
            with self.assertRaises(SystemExit):
                hf_publish.main([
                    "--model-dir", str(model),
                    "--repo-id", "example/voidai",
                    "--dry-run",
                ])

    def test_missing_weights_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = Path(tmp)
            (model / "config.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(SystemExit):
                hf_publish.main([
                    "--model-dir", str(model),
                    "--repo-id", "example/voidai",
                    "--dry-run",
                ])


if __name__ == "__main__":
    unittest.main()
