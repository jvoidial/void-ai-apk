"""The Colab notebook trains an adapter on T4 or CPU; it does not ship weights."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "VOIDASI-COLAB-QLORA.ipynb"


class ColabQloraTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
        cls.text = "\n".join("".join(cell["source"]) for cell in cls.data["cells"])

    def test_code_cells_compile_after_removing_magics(self):
        for index, cell in enumerate(self.data["cells"]):
            if cell["cell_type"] != "code":
                continue
            clean = "\n".join(
                line for line in "".join(cell["source"]).splitlines()
                if not line.lstrip().startswith(("!", "%"))
            )
            compile(clean, "cell%d" % index, "exec")

    def test_picks_the_lane_from_hardware(self):
        self.assertIn('MODE = "gpu" if HAS_CUDA else "cpu"', self.text)
        self.assertIn("BASE_MODEL_GPU = \"Qwen/Qwen3-8B\"", self.text)
        self.assertIn("BASE_MODEL_CPU = \"Qwen/Qwen3-0.6B\"", self.text)

    def test_catches_the_cpu_only_torch_wheel_on_a_gpu_runtime(self):
        self.assertIn("torch.version.cuda is None", self.text)
        self.assertIn("this torch is a CPU build", self.text)

    def test_runs_both_training_paths(self):
        self.assertIn("training/train_qlora.py", self.text)
        self.assertIn("scripts/train_cpu_lora.py", self.text)
        self.assertIn("4-bit QLoRA", self.text)

    def test_keeps_the_dependency_bounds(self):
        self.assertIn("datasets>=2.20,<5.0", self.text)
        self.assertIn("fsspec<=2026.2.0", self.text)

    def test_audits_before_training(self):
        cells = ["".join(cell["source"]) for cell in self.data["cells"]]
        audit = next(i for i, text in enumerate(cells) if "audit_training_data.py" in text)
        train = next(i for i, text in enumerate(cells) if "training/train_qlora.py" in text)
        self.assertLess(audit, train)

    def test_publishes_adapter_and_report(self):
        self.assertIn("upload_folder", self.text)
        self.assertIn("ADAPTER_REPO_GPU", self.text)
        self.assertIn("ADAPTER_REPO_CPU", self.text)
        self.assertIn("voidasi-gpt-0.6b", self.text)
        self.assertIn("training_report.json", self.text)
        self.assertIn('"production_weights": False', self.text)

    def test_syncs_a_branch_not_main(self):
        self.assertIn('branch = "train/colab-"', self.text)
        self.assertIn('git("checkout", "-b", branch)', self.text)

    def test_has_no_hardcoded_token(self):
        self.assertNotRegex(self.text, r"hf_[A-Za-z0-9]{20,}")
        self.assertNotRegex(self.text, r"gh[pousr]_[A-Za-z0-9]{20,}")
        self.assertIn('secret("HF_TOKEN", ask=True)', self.text)
        self.assertIn('secret("GITHUB_TOKEN", ask=True)', self.text)

    def test_asks_for_the_key_when_no_secret_is_set(self):
        self.assertIn("getpass.getpass", self.text)
        self.assertIn('secret("HF_TOKEN", ask=True)', self.text)
        self.assertIn("input hidden", self.text)
        # The typed value must not be echoed back.
        self.assertIn('len(HF_TOKEN)', self.text)
        self.assertNotIn("print(HF_TOKEN", self.text)

    def test_exposes_the_adapter_techniques(self):
        self.assertIn('TECHNIQUE = "dora"', self.text)
        self.assertIn("--use-dora", self.text)
        self.assertIn("--use-rslora", self.text)
        self.assertIn("--packing", self.text)
        self.assertIn('"technique": TECHNIQUE', self.text)

    def test_promotes_a_merged_model_when_one_exists(self):
        self.assertIn("def free_ram_gb", self.text)
        self.assertIn('MERGED = OUT / "merged"', self.text)
        self.assertIn("voidasi-gpt-0.6b", self.text)
        self.assertIn("adapter only on this run", self.text)
        self.assertIn("scripts/build_production_model.py", self.text)

    def test_prints_the_wiring_commands(self):
        self.assertIn("wrangler secret put OWN_MODEL_URL", self.text)
        self.assertIn("deploy/glp-universal/serve.py", self.text)
        self.assertIn("voidai accelerate fit", self.text)

    def test_does_not_promise_merging_on_a_t4(self):
        self.assertIn("cannot be merged on a 16 GB card", self.text)


if __name__ == "__main__":
    unittest.main()
