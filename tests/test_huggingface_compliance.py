"""Hugging Face model-card and hosting compliance checks."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from check_hf_model_card import check, parse_front_matter  # noqa: E402


class HuggingFaceModelCardTests(unittest.TestCase):
    def setUp(self):
        self.path = ROOT / "astra" / "MODEL_CARD.md"
        self.text = self.path.read_text(encoding="utf-8")

    def test_front_matter_has_hf_metadata(self):
        front = parse_front_matter(self.text)
        self.assertEqual(front["license"], "apache-2.0")
        self.assertEqual(front["base_model"], "openai/gpt-oss-20b")
        self.assertEqual(front["library_name"], "transformers")
        self.assertEqual(front["pipeline_tag"], "text-generation")

    def test_checker_accepts_current_model_card(self):
        self.assertEqual(check(self.path), [])

    def test_model_card_states_hosting_limits(self):
        for phrase in (
            "Hugging Face hosting is optional",
            "may restrict",
            "Inference Endpoints run in selected North America and Europe",
            "Do not upload private conversations",
            "Apache 2.0",
        ):
            self.assertIn(phrase, self.text)

    def test_hf_guide_covers_terms_and_availability(self):
        guide = " ".join(
            (ROOT / "docs" / "HUGGING_FACE.md").read_text(encoding="utf-8").split()
        )
        for phrase in (
            "https://huggingface.co/terms-of-service",
            "https://huggingface.co/acceptable-use-policy",
            "no country allowlist",
            "cannot promise",
            "HF_TOKEN",
            "private",
            "Apache 2.0",
        ):
            self.assertIn(phrase, guide)

    def test_app_assets_do_not_embed_hf_tokens(self):
        for path in (
            ROOT / "android-app" / "app" / "src" / "main" / "assets" / "index.html",
            ROOT / "ios-app" / "VOIDAI" / "Info.plist",
        ):
            if path.is_file():
                self.assertNotIn("HF_TOKEN", path.read_text(encoding="utf-8", errors="ignore"))


if __name__ == "__main__":
    unittest.main()
