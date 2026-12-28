"""The free hosted lane asks for a key first and needs no GPU."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "VOIDASI-PRODUCTION-FREE.ipynb"


class FreeProductionTests(unittest.TestCase):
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
        self.assertIn('getpass("Free API key', text)
        self.assertIn("GROQ_API_KEY", text)
        self.assertIn("OPENROUTER_API_KEY", text)
        self.assertLess(self.text.index("getpass("), self.text.index("api.groq.com"))

    def test_supports_groq_and_openrouter(self):
        self.assertIn("https://api.groq.com/openai/v1", self.text)
        self.assertIn("https://openrouter.ai/api/v1", self.text)
        self.assertIn("openai/gpt-oss-120b", self.text)
        self.assertIn("nvidia/nemotron-3.5-lightning:free", self.text)

    def test_runs_the_gate_and_chat(self):
        self.assertIn("scripts/eval_openai_model.py", self.text)
        self.assertIn("voidasi-free-gate.json", self.text)
        self.assertIn("alice>", self.text)

    def test_sends_a_browser_like_user_agent(self):
        self.assertIn("VOIDASI/1.0", self.text)
        self.assertIn('"User-Agent"', self.text)

    def test_has_no_hardcoded_key(self):
        self.assertNotRegex(self.text, r"gsk_[A-Za-z0-9]{20,}")
        self.assertNotRegex(self.text, r"sk-or-v1-[A-Za-z0-9]{20,}")


if __name__ == "__main__":
    unittest.main()
