import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import ownmodel  # noqa: E402


class OwnModelStatusTests(unittest.TestCase):
    def test_status_reports_base_dataset_and_boundaries(self):
        report = ownmodel.status()
        self.assertTrue(report["ok"])
        self.assertEqual(report["base"], "astra")
        self.assertEqual(report["base_model"]["license"], "Apache-2.0")
        self.assertIn("train", report["dataset"])
        self.assertIn("train", report["ready"])
        self.assertTrue(report["ondevice_bridge"])
        self.assertTrue(any("not sentience" in line for line in report["boundaries"]))

    def test_status_honours_artifact_and_dataset_overrides(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "artifacts" / "adapter").mkdir(parents=True)
            (base / "artifacts" / "merged").mkdir(parents=True)
            (base / "data").mkdir()
            (base / "data" / "train.jsonl").write_text('{"messages": []}\n', encoding="utf-8")
            overrides = {
                "VOIDAI_OWN_MODEL_DIR": str(base / "artifacts"),
                "VOIDAI_DATASET_DIR": str(base / "data"),
            }
            previous = {key: os.environ.get(key) for key in overrides}
            os.environ.update(overrides)
            try:
                report = ownmodel.status(base="qwen3-0.6b")
            finally:
                for key, value in previous.items():
                    if value is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = value
        self.assertEqual(report["adapter"], str(base / "artifacts" / "adapter"))
        self.assertEqual(report["merged"], str(base / "artifacts" / "merged"))
        self.assertEqual(report["dataset"]["train"], 1)

    def test_text_renders_missing_items(self):
        rendered = ownmodel.text(ownmodel.status())
        self.assertIn("VOIDAI OWN MODEL", rendered)
        self.assertIn("Boundaries:", rendered)

    def test_shared_ui_exposes_ondevice_bridge(self):
        html = (ROOT / "android-app" / "app" / "src" / "main" / "assets" / "index.html").read_text(
            encoding="utf-8"
        )
        self.assertIn("voidaiLocalModelAvailable", html)
        self.assertIn("voidaiLocalModelGenerate", html)
        self.assertIn("window.voidaiLocalModel", html)
        self.assertIn("on-device model", html)


class OwnModelDatasetTests(unittest.TestCase):
    def test_dataset_builds_provenance_tagged_splits(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            source = tmp / "conversations.json"
            rows = [
                {
                    "messages": [
                        {"role": "user", "content": "question %d" % index},
                        {"role": "assistant", "content": "answer %d" % index},
                    ]
                }
                for index in range(12)
            ]
            source.write_text(json.dumps(rows), encoding="utf-8")
            out = tmp / "data"
            result = ownmodel.dataset(
                source,
                out,
                source="owned_conversations",
                license="owned",
                consent=True,
                attest_no_closed_model_outputs=True,
            )
            self.assertTrue(result["ok"])
            self.assertEqual(sum(result["counts"].values()), 12)
            self.assertGreater(result["counts"]["train"], 0)
            first = json.loads((out / "train.jsonl").read_text(encoding="utf-8").splitlines()[0])
            self.assertTrue(first["provenance"]["consent"])
            self.assertFalse(first["provenance"]["closed_model_outputs"])


class OwnModelCommandTests(unittest.TestCase):
    def test_train_dry_run_uses_full_base(self):
        result = ownmodel.train(base="astra", dry_run=True)
        command = " ".join(result["command"])
        self.assertIn("training/train_qlora.py", command)
        self.assertIn("Qwen/Qwen3-8B", command)
        self.assertIn("--rank", command)
        self.assertIn("--merge", command)
        self.assertIn("--dry-run", command)

    def test_serve_dry_run_uses_vllm(self):
        result = ownmodel.serve(dry_run=True)
        self.assertEqual(result["command"][:2], ["vllm", "serve"])
        self.assertIn("--served-model-name", result["command"])

    def test_eval_dry_run_uses_local_evaluator(self):
        result = ownmodel.evaluate(dry_run=True)
        self.assertIn("training/eval_local.py", result["command"])
        self.assertIn("--base-url", result["command"])

    def test_ondevice_verifies_file_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "model.litertlm"
            path.write_bytes(b"voidai-on-device-test")
            digest = ownmodel.sha256_file(path)
            result = ownmodel.ondevice("gemma-4-e2b", path, digest)
            self.assertTrue(result["verified"])
            self.assertEqual(result["sha256"], digest)
            self.assertIn("voidaiLocalModel", result["bridge"])

    def test_manifest_writes_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "manifest.json"
            result = ownmodel.manifest(out=out)
            self.assertTrue(out.is_file())
            payload = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(payload["kind"], "own-model-plan")
            self.assertEqual(payload["base"], "astra")
            self.assertTrue(payload["boundaries"])


class OwnModelCliTests(unittest.TestCase):
    def test_cli_status_json(self):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "python-src")
        result = subprocess.run(
            [sys.executable, "-m", "voidai", "own-model", "status", "--json"],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            timeout=90,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["base"], "astra")


if __name__ == "__main__":
    unittest.main()
