"""The own-model card renderer must publish only report-derived facts."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "render_own_model_card.py"

REPORT = {
    "base_model": "Qwen/Qwen3-0.6B",
    "train_examples": 320,
    "val_examples": 17,
    "train_file": "/workspace/data/curriculum354/train.jsonl",
    "val_file": "/workspace/data/curriculum354/val.jsonl",
    "max_seq_length": 1024,
    "batch_size": 1,
    "grad_accum": 1,
    "epochs": 2.0,
    "max_steps": 640,
    "save_steps": 160,
    "learning_rate": 0.0002,
    "lora_rank": 16,
    "lora_alpha": 32,
    "train_runtime_seconds": 12000.0,
    "train_loss": 0.9876543,
    "sample": "I am VOIDAI Astra, the voice and continuity layer of VOIDAI.",
    "adapter": "/tmp/run/adapter",
    "merged": "/tmp/run/merged",
}


def load_module():
    spec = importlib.util.spec_from_file_location("render_own_model_card", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RenderOwnModelCardTests(unittest.TestCase):
    def setUp(self):
        self.module = load_module()
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.report_path = self.dir / "training_report.json"
        self.report_path.write_text(json.dumps(REPORT), encoding="utf-8")
        self.out = self.dir / "card"

    def tearDown(self):
        self.tmp.cleanup()

    def render(self, *extra):
        argv = ["--report", str(self.report_path), "--out-dir", str(self.out), *extra]
        self.assertEqual(self.module.main(argv), 0)
        return self.out

    def test_training_note_uses_public_ids_not_host_paths(self):
        out = self.render()
        text = (out / "TRAINING.md").read_text(encoding="utf-8")
        self.assertIn("--base-model Qwen/Qwen3-0.6B", text)
        self.assertIn("hf download VOIDASI/voidasi-curriculum --repo-type dataset", text)
        self.assertIn("--train data/train.jsonl", text)
        self.assertIn("--max-seq-length 1024", text)
        self.assertIn("--save-steps 160", text)
        self.assertIn("--max-steps 640", text)
        for host_path in ("/tmp/", "/workspace/", "dist/voidasi-gpt-0.6b/adapter"):
            self.assertNotIn(host_path, text)

    def test_status_carries_report_numbers_and_release_invariants(self):
        out = self.render()
        status = json.loads((out / "MODEL_STATUS.json").read_text(encoding="utf-8"))
        self.assertIs(status["trained"], True)
        self.assertIs(status["production_weights"], False)
        self.assertIn("not sentient", status["boundary"].lower())
        self.assertEqual(status["base_model"], "Qwen/Qwen3-0.6B")
        training = status["training"]
        self.assertEqual(training["steps"], 640)
        self.assertEqual(training["examples"], 320)
        self.assertEqual(training["val_examples"], 17)
        self.assertEqual(training["max_seq_length"], 1024)
        self.assertEqual(training["save_steps"], 160)
        self.assertEqual(training["train_loss"], REPORT["train_loss"])
        self.assertEqual(training["runtime_seconds"], REPORT["train_runtime_seconds"])

    def test_readme_states_training_line_from_report(self):
        out = self.render()
        text = (out / "README.md").read_text(encoding="utf-8")
        self.assertIn("base_model: Qwen/Qwen3-0.6B", text)
        self.assertIn("640 steps, 320 reviewed examples, rank 16", text)
        self.assertIn("3 h 20 min", text)
        self.assertIn("every row fits under it", text)

    def test_eval_results_fill_the_evaluation_table(self):
        eval_path = self.dir / "eval.json"
        eval_path.write_text(
            json.dumps(
                {
                    "results": [
                        {"id": "curriculum-boundary", "ok": True, "answer": "No. I am not sentient."},
                        {"id": "curriculum-math-multiply", "ok": False, "answer": "quota"},
                    ]
                }
            ),
            encoding="utf-8",
        )
        out = self.render("--eval", str(eval_path))
        text = (out / "README.md").read_text(encoding="utf-8")
        self.assertIn("| curriculum-boundary | pass |", text)
        self.assertIn("| curriculum-math-multiply | fail |", text)
        status = json.loads((out / "MODEL_STATUS.json").read_text(encoding="utf-8"))
        self.assertEqual(status["evaluation"], {
            "prompts": 2, "passed": 1, "harness": "training/eval_local.py"
        })
        self.assertEqual(status["alignment"], "eval-harness-verified")

    def test_drift_names_raise_a_warning_instead_of_being_hidden(self):
        report = dict(REPORT, sample="I am Clara. Fred is the project name.")
        self.report_path.write_text(json.dumps(report), encoding="utf-8")
        out = self.render()
        text = (out / "README.md").read_text(encoding="utf-8")
        self.assertIn("## Training-sample warning", text)
        self.assertIn('"Clara"', text)
        status = json.loads((out / "MODEL_STATUS.json").read_text(encoding="utf-8"))
        self.assertIn("identity drift", status["known_issues"][0])

    def test_clean_sample_has_no_drift_warning(self):
        out = self.render()
        text = (out / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("Training-sample warning", text)
        status = json.loads((out / "MODEL_STATUS.json").read_text(encoding="utf-8"))
        self.assertNotIn("identity drift", " ".join(status["known_issues"]))

    def test_published_report_drops_host_paths(self):
        out = self.render()
        report = json.loads((out / "training_report.json").read_text(encoding="utf-8"))
        for key in ("train_file", "val_file", "adapter", "merged"):
            self.assertNotIn(key, report)
        self.assertEqual(report["dataset"], "VOIDASI/voidasi-curriculum")
        self.assertEqual(report["max_steps"], 640)
        self.assertEqual(report["train_loss"], REPORT["train_loss"])
        text = (out / "training_report.json").read_text(encoding="utf-8")
        for host_path in ("/tmp/", "/workspace/"):
            self.assertNotIn(host_path, text)

    def test_local_base_model_path_is_replaced_with_the_public_id(self):
        broken = dict(REPORT)
        broken["base_model"] = "/tmp/qwen3-0.6b"
        self.report_path.write_text(json.dumps(broken), encoding="utf-8")
        out = self.render()
        text = (out / "TRAINING.md").read_text(encoding="utf-8")
        self.assertIn("Qwen/Qwen3-0.6B", text)
        self.assertNotIn("/tmp/", text)
        self.assertNotIn("/tmp/", (out / "training_report.json").read_text(encoding="utf-8"))
        self.assertNotIn("/tmp/", (out / "README.md").read_text(encoding="utf-8"))

    def test_public_base_model_normalizes_paths(self):
        self.assertEqual(self.module.public_base_model("/tmp/x"), "Qwen/Qwen3-0.6B")
        self.assertEqual(self.module.public_base_model("./model"), "Qwen/Qwen3-0.6B")
        self.assertEqual(self.module.public_base_model(""), "Qwen/Qwen3-0.6B")
        self.assertEqual(self.module.public_base_model("Qwen/Qwen3-0.6B"), "Qwen/Qwen3-0.6B")

    def test_missing_report_field_is_an_error(self):
        broken = dict(REPORT)
        del broken["train_loss"]
        self.report_path.write_text(json.dumps(broken), encoding="utf-8")
        with self.assertRaises(SystemExit):
            self.render()


if __name__ == "__main__":
    unittest.main()
