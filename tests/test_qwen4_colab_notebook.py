"""The T4 Qwen4 notebook is an inference candidate, not a 60k claim."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "VOIDASI-QWEN4-35B-T4.ipynb"


class Qwen4ColabTests(unittest.TestCase):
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

    def test_diagnoses_and_installs_a_missing_cuda_toolkit(self):
        self.assertIn("find_nvcc", self.text)
        self.assertIn("cuda-toolkit-13-3", self.text)
        self.assertIn("CMAKE_CUDA_COMPILER", self.text)
        self.assertIn("cmake configure failed; see the output", self.text)

    def test_uses_the_sm75_turing_engine(self):
        self.assertIn("ishan-parihar/turing-moe", self.text)
        self.assertIn("CMAKE_CUDA_ARCHITECTURES=75", self.text)
        self.assertIn("run-agent-desktop.sh", self.text)

    def test_asks_for_the_hugging_face_token_before_the_build(self):
        self.assertIn('getpass("Hugging Face access token', self.text)
        self.assertIn('os.environ["HF_TOKEN"] = token', self.text)
        self.assertIn('userdata.get("HF_TOKEN")', self.text)
        self.assertIn('whoami-v2', self.text)
        cells = ["".join(cell["source"]) for cell in self.data["cells"]]
        token_cell = next(i for i, text in enumerate(cells) if "getpass(" in text)
        build_cell = next(i for i, text in enumerate(cells) if "configure = [" in text)
        preflight_cell = next(i for i, text in enumerate(cells) if "run_check" in text)
        self.assertLess(token_cell, preflight_cell)
        self.assertLess(token_cell, build_cell)

    def test_downloads_the_validated_quant(self):
        self.assertIn("unsloth/Qwen4-35B-A3B-GGUF", self.text)
        self.assertIn("UD-IQ4_XS", self.text)

    def test_runs_the_real_gate(self):
        self.assertIn("scripts/eval_openai_model.py", self.text)
        self.assertIn("26-prompt", self.text)
        self.assertIn("production_ready", self.text)

    def test_does_not_claim_sixty_thousand_tokens(self):
        self.assertNotRegex(self.text, r"60,?000\s*(tok|tokens)/s")
        self.assertIn("not a 60k tok/s claim", self.text)
        self.assertIn("60k FPGA number belongs to a 3.16M", self.text)

    def test_has_no_hardcoded_hf_token(self):
        self.assertNotRegex(self.text, r"hf_[A-Za-z0-9]{20,}")


if __name__ == "__main__":
    unittest.main()
