"""Prompt surfaces must keep the benign-topic permission block aligned."""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SURFACES = (
    "android-app/app/src/main/assets/index.html",
    "cloudflare-worker/worker.js",
    "cloudflare-worker/voidai-gpt-worker.js",
    "python-src/voidai/phb.py",
    "python-src/voidai/astra.py",
    "astra/system_prompt.txt",
    "astra/Modelfile",
    "hf-spaces/voidasi-gpt/index.html",
)


class PromptAlignmentTests(unittest.TestCase):
    def test_all_prompt_surfaces_allow_benign_questions(self):
        for relative in SURFACES:
            text = (ROOT / relative).read_text(encoding="utf-8")
            self.assertIn("does not ask for operational help with serious harm", text, relative)


    def test_prompt_surfaces_keep_core_reference_rules(self):
        for relative in (
            "cloudflare-worker/worker.js",
            "cloudflare-worker/voidai-gpt-worker.js",
            "python-src/voidai/phb.py",
            "astra/system_prompt.txt",
            "astra/Modelfile",
            "hf-spaces/voidasi-gpt/index.html",
        ):
            text = (ROOT / relative).read_text(encoding="utf-8")
            self.assertIn("Math and equations", text, relative)
            self.assertIn("Markov chains", text, relative)
            self.assertIn("CRISPR", text, relative)

    def test_workers_recover_from_canned_refusals(self):
        worker = (ROOT / "cloudflare-worker" / "worker.js").read_text(encoding="utf-8")
        gpt = (ROOT / "cloudflare-worker" / "voidai-gpt-worker.js").read_text(encoding="utf-8")
        for text, relative in ((worker, "worker.js"), (gpt, "voidai-gpt-worker.js")):
            self.assertIn("looksLikeCannedRefusal", text, relative)
        self.assertIn("allowsRefusalRetry", worker)
        self.assertIn("RECOVERY PASS", worker)
        self.assertIn("allowsRefusalRetry(messages)", gpt)
        self.assertIn("if (upstream && !looksLikeCannedRefusal(upstream.text))", gpt)

    def test_no_surface_keeps_the_blanket_certainty_refusal(self):
        for relative in SURFACES:
            text = (ROOT / relative).read_text(encoding="utf-8")
            self.assertNotIn("Never claim medical, legal, or financial certainty", text, relative)


if __name__ == "__main__":
    unittest.main()
