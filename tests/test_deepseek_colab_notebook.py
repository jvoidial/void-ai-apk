"""The DeepSeek Colab notebook is a runnable, non-promoting evaluation path."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = (
    ROOT / "notebooks" / "VOIDASI-DEEPSEEK-PRODUCTION.ipynb",
    ROOT / "notebooks" / "VOIDASI-DEEPSEEK-TRAIN.ipynb",
)


class DeepSeekColabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = [json.loads(path.read_text(encoding="utf-8")) for path in NOTEBOOKS]

    def test_code_cells_compile_after_removing_magics(self):
        for notebook in self.data:
            for index, cell in enumerate(notebook["cells"]):
                if cell["cell_type"] != "code":
                    continue
                source = "".join(cell["source"])
                clean = "\n".join(
                    line for line in source.splitlines()
                    if not line.lstrip().startswith(("!", "%"))
                )
                compile(clean, "cell%d" % index, "exec")

    def test_targets_deepseek_and_skips_base(self):
        text = "\n".join(
            "".join(cell["source"])
            for notebook in self.data
            for cell in notebook["cells"]
        )
        self.assertIn("deepseek-ai/DeepSeek-R1-0528-Qwen3-8B", text)
        self.assertIn("--skip-base", text)
        self.assertIn("--strip-reasoning", text)
        self.assertIn("--max-new-tokens", text)
        self.assertIn("training/train_qlora.py", text)

    def test_all_in_one_notebook_gates_training(self):
        data = json.loads(NOTEBOOKS[0].read_text(encoding="utf-8"))
        text = "\n".join("".join(cell["source"]) for cell in data["cells"])
        self.assertIn("TRAIN = not gate[\"passed\"]", text)
        self.assertIn("if not TRAIN:", text)
        self.assertIn("training/train_qlora.py", text)
        self.assertIn("Gate passed. Skipping training", text)

    def test_stale_notebooks_point_to_the_maintained_lanes(self):
        for name in ("VOIDASI-8B-CLEAN-START.ipynb", "VOIDASI-8B-START-HERE.ipynb",
                     "voidasi-8b-qlora-kaggle.ipynb"):
            text = (ROOT / "notebooks" / name).read_text(encoding="utf-8")
            self.assertIn("Deprecated", text)
            self.assertIn("VOIDASI-DEEPSEEK-PRODUCTION.ipynb", text)

    def test_has_no_hardcoded_hf_token(self):
        text = "\n".join(
            "".join(cell["source"])
            for notebook in self.data
            for cell in notebook["cells"]
        )
        self.assertNotRegex(text, r"hf_[A-Za-z0-9]{20,}")


if __name__ == "__main__":
    unittest.main()
