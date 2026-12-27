"""Checks the Colab 8B evaluation notebook stays runnable and aligned."""

import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTEBOOK = os.path.join(ROOT, "notebooks", "VOIDASI-8B-EVAL.ipynb")


class EvalNotebookTests(unittest.TestCase):
    def setUp(self):
        with open(NOTEBOOK, encoding="utf-8") as handle:
            self.notebook = json.load(handle)

    def test_code_cells_compile(self):
        for index, cell in enumerate(self.notebook["cells"]):
            if cell["cell_type"] != "code":
                continue
            source = "".join(cell["source"])
            compile(source, "cell-%d" % index, "exec")

    def test_targets_merged_model_and_all_modes(self):
        text = "\n".join("".join(cell["source"]) for cell in self.notebook["cells"])
        self.assertIn("scripts/eval_8b_models.py", text)
        self.assertNotIn("voidasi-gpt-8b-adapter", text)
        with open(os.path.join(ROOT, "scripts", "eval_8b_models.py"), encoding="utf-8") as handle:
            script = handle.read()
        self.assertIn("VOIDASI/voidasi-gpt-8b", script)
        for mode in (
            "fast", "deep", "research", "companion", "ultra", "coder", "mini",
            "github", "predict", "protein", "builder", "geometric", "mythic",
        ):
            self.assertIn('("%s"' % mode, script)

    def test_targets_deepseek_candidate(self):
        text = "\n".join("".join(cell["source"]) for cell in self.notebook["cells"])
        self.assertIn("deepseek-ai/DeepSeek-R1-0528-Qwen3-8B", text)
        self.assertIn("--max-new-tokens", text)

    def test_runs_code_path_audits(self):
        text = "\n".join("".join(cell["source"]) for cell in self.notebook["cells"])
        for name in ("test_engine.py", "test_geometry.py", "test_scan.py",
                     "test_mode_capabilities.py", "test_8b_eval_models.py",
                     "eval_modes.py", "eval_consciousness.py",
                     "eval_placestate.py", "CODE-PATH AUDIT COMPLETE"):
            self.assertIn(name, text)
        self.assertNotIn("tests.test_engine", text)
        self.assertIn('"discover"', text)


if __name__ == "__main__":
    unittest.main()
