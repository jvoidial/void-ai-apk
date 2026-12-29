import importlib.util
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


def _load_renderer():
    path = ROOT / "scripts" / "render_own_model_card.py"
    spec = importlib.util.spec_from_file_location("render_own_model_card_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class OwnModelCardSampleTests(unittest.TestCase):
    def test_strip_thinking_removes_complete_block(self):
        module = _load_renderer()
        self.assertEqual(module.strip_thinking("<think>why</think>Hello"), "Hello")

    def test_strip_thinking_drops_unterminated_block(self):
        module = _load_renderer()
        self.assertEqual(module.strip_thinking("<think>why and no close"), "")

    def test_strip_thinking_keeps_plain_text(self):
        module = _load_renderer()
        self.assertEqual(module.strip_thinking("Hello"), "Hello")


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


class OwnModelArtifactTests(unittest.TestCase):
    """Artifact discovery must follow the base, not just the newest directory."""

    def _run(self, root, name, base, stamp=1_700_000_000):
        run = Path(root) / "dist" / name
        (run / "adapter").mkdir(parents=True, exist_ok=True)
        (run / "merged").mkdir(exist_ok=True)
        report = run / "training_report.json"
        report.write_text(json.dumps({"base_model": base}), encoding="utf-8")
        os.utime(report, (stamp, stamp))
        return run

    def test_a_preview_never_stands_in_for_a_production_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._run(tmp, "voidasi-gpt-0.6b", "Qwen/Qwen3-0.6B")
            report = ownmodel.status(root=Path(tmp), base="astra")
        self.assertIsNone(report["adapter"])
        self.assertIsNone(report["merged"])
        self.assertFalse(report["ready"]["serve"])

    def test_the_newest_preview_wins_and_its_base_is_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = self._run(tmp, "voidasi-gpt-0.6b", "Qwen/Qwen3-0.6B", stamp=1_700_000_000)
            new = self._run(tmp, "voidasi-gpt-0.6b-v3", "Qwen/Qwen3-0.6B", stamp=1_700_009_000)
            report = ownmodel.status(root=Path(tmp), base="qwen3-0.6b")
        self.assertEqual(Path(report["adapter"]).parent, new)
        self.assertNotEqual(Path(report["adapter"]).parent, old)
        self.assertTrue(report["artifacts"]["adapter"]["matches_base"])

    def test_a_mismatched_artifact_is_reported_as_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = self._run(tmp, "elsewhere", "Qwen/Qwen3-0.6B")
            previous = os.environ.get("VOIDAI_OWN_MODEL_DIR")
            os.environ["VOIDAI_OWN_MODEL_DIR"] = str(run)
            try:
                report = ownmodel.status(root=Path(tmp), base="astra")
            finally:
                if previous is None:
                    os.environ.pop("VOIDAI_OWN_MODEL_DIR", None)
                else:
                    os.environ["VOIDAI_OWN_MODEL_DIR"] = previous
        self.assertFalse(report["artifacts"]["adapter"]["matches_base"])
        self.assertFalse(report["ready"]["serve"])
        self.assertTrue(any("built from Qwen/Qwen3-0.6B" in item for item in report["missing"]))

    def test_train_defaults_follow_the_base(self):
        result = ownmodel.train(base="deepseek-r1-7b", dry_run=True)
        command = " ".join(result["command"])
        self.assertIn("training/data/train.jsonl", command)
        self.assertNotIn("astra/data", command)

    def test_missing_splits_warn(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = ownmodel.train(
                base="deepseek-r1-7b", dry_run=True,
                train_path=Path(tmp) / "absent-train.jsonl",
                val_path=Path(tmp) / "absent-val.jsonl")
        self.assertEqual(len(result["warnings"]), 2)

    def test_train_defaults_use_the_resolved_split_directory(self):
        # Whichever directory holds the splits is the one train() must name.
        # Splits are gitignored, so a clean checkout resolves to the per-base
        # directory while a built tree resolves to training/data.
        resolved = ownmodel._dataset_dir(ownmodel.ROOT, "astra")
        command = " ".join(ownmodel.train(base="astra", dry_run=True)["command"])
        self.assertIn(str(resolved / "train.jsonl"), command)

    def test_ondevice_warns_when_the_file_is_not_the_declared_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "requirements.txt"
            path.write_text("x", encoding="utf-8")
            result = ownmodel.ondevice("qwen3-0.6b", path)
        self.assertTrue(result["verified"])
        self.assertFalse(result["declared_file_match"])
        self.assertTrue(any("registry expects" in item for item in result["warnings"]))

    def test_ondevice_accepts_a_matching_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "gemma-4-e2b.litertlm"
            path.write_bytes(b"stub")
            result = ownmodel.ondevice("gemma-4-e2b", path)
        self.assertTrue(result["declared_file_match"])
        self.assertTrue(any("GB" in item for item in result["warnings"]))  # size still off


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


class OwnModelServingTests(unittest.TestCase):
    def test_serving_and_training_disable_qwen3_thinking(self):
        for relative in (
            "scripts/serve_hf_model.py",
            "scripts/train_cpu_lora.py",
            "training/train_qlora.py",
            "scripts/check_models.py",
        ):
            text = (ROOT / relative).read_text(encoding="utf-8")
            self.assertIn("enable_thinking=False", text, relative)

    def test_server_strips_thinking_output(self):
        text = (ROOT / "scripts" / "serve_hf_model.py").read_text(encoding="utf-8")
        self.assertIn("def strip_thinking", text)
        self.assertIn("strip_thinking(TOKENIZER.decode", text)

    def test_server_has_a_real_answer_budget(self):
        text = (ROOT / "scripts/serve_hf_model.py").read_text(encoding="utf-8")
        self.assertIn("default=512", text)
        self.assertNotIn("default=256", text)

    def test_model_card_documents_non_thinking_usage(self):
        text = (ROOT / "scripts/render_own_model_card.py").read_text(encoding="utf-8")
        self.assertIn("enable_thinking=False", text)
        self.assertIn("spend the whole token budget", text)


if __name__ == "__main__":
    unittest.main()
