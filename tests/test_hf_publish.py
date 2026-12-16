"""Tests for the Hugging Face publish helper."""

import contextlib
import io
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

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

    def test_oidc_resource_allows_upload_without_token(self):
        calls = []

        class FakeApi:
            def __init__(self, token=None):
                calls.append(("init", token))

            def repo_exists(self, repo_id, **kwargs):
                calls.append(("exists", repo_id))
                return True

            def create_repo(self, repo_id, **kwargs):
                calls.append(("create", repo_id, kwargs.get("private")))

            def upload_folder(self, repo_id, **kwargs):
                calls.append(("upload", repo_id))

        fake_hub = types.ModuleType("huggingface_hub")
        fake_hub.HfApi = FakeApi
        env = {key: value for key, value in os.environ.items() if key != "HF_TOKEN"}
        env["HF_OIDC_RESOURCE"] = "example/voidai"

        with tempfile.TemporaryDirectory() as tmp:
            model = Path(tmp)
            (model / "config.json").write_text("{}", encoding="utf-8")
            (model / "model.safetensors").write_bytes(b"weights")
            with (
                mock.patch.dict(sys.modules, {"huggingface_hub": fake_hub}),
                mock.patch.dict(os.environ, env, clear=True),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                code = hf_publish.main([
                    "--model-dir", str(model),
                    "--repo-id", "example/voidai",
                ])

        self.assertEqual(code, 0)
        self.assertEqual(calls[0], ("init", None))
        self.assertEqual(calls[1], ("exists", "example/voidai"))
        self.assertEqual(calls[2], ("upload", "example/voidai"))


if __name__ == "__main__":
    unittest.main()
