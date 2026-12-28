"""Hosted 35B notebook asks for the key first and needs no GPU."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "VOIDASI-PRODUCTION-HF.ipynb"


class HostedProductionTests(unittest.TestCase):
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

    def test_asks_for_the_key_first(self):
        first_code = next(cell for cell in self.data["cells"] if cell["cell_type"] == "code")
        text = "".join(first_code["source"])
        self.assertIn('getpass("Hugging Face access token', text)
        self.assertIn("whoami-v2", text)
        self.assertLess(self.text.index("getpass("), self.text.index("router.huggingface.co"))

    def test_uses_the_hosted_qwen4_router(self):
        self.assertIn("https://router.huggingface.co/v1", self.text)
        self.assertIn("Qwen/Qwen4-35B-A3B", self.text)
        self.assertIn(":deepinfra", self.text)
        self.assertIn(":featherless-ai", self.text)

    def test_runs_the_fixed_gate_and_chat(self):
        self.assertIn("scripts/eval_openai_model.py", self.text)
        self.assertIn("voidasi-hf-gate.json", self.text)
        self.assertIn("alice>", self.text)

    def test_does_not_claim_sixty_thousand_tokens(self):
        self.assertNotRegex(self.text, r"60,?000\s*(tok|tokens)/s")

    def test_sends_a_browser_like_user_agent(self):
        self.assertIn("VOIDASI/1.0", self.text)
        self.assertIn('"User-Agent"', self.text)

    def test_has_no_hardcoded_hf_token(self):
        self.assertNotRegex(self.text, r"hf_[A-Za-z0-9]{20,}")


if __name__ == "__main__":
    unittest.main()
