"""The public corpus fetcher must produce valid, attributed rows without network."""

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "fetch_public_corpus.py"

sys.path.insert(0, str(ROOT / "python-src"))

from voidai import facets  # noqa: E402

SYSTEM = "You are VOIDAI Astra."

PAYLOAD = {
    "type": "standard",
    "title": "Photosynthesis",
    "extract": (
        "Photosynthesis is a system of biological processes by which photopigments "
        "convert light energy into chemical energy. It is performed by plants, algae "
        "and some bacteria. The process releases oxygen."
    ),
    "content_urls": {"desktop": {"page": "https://en.wikipedia.org/wiki/Photosynthesis"}},
}


def load_module():
    spec = importlib.util.spec_from_file_location("fetch_public_corpus", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PublicCorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module()

    def build(self, payload=PAYLOAD, max_chars=600):
        return self.module.build_row(
            "Photosynthesis", payload, SYSTEM, "wikipedia", max_chars, retrieved="2026-01-01"
        )

    def test_row_validates_under_strict_rules(self):
        row = self.build()
        self.assertIsNotNone(row)
        errors, _ = facets.validate_record(row, strict=True)
        self.assertEqual(errors, [])

    def test_provenance_records_licence_url_and_attribution(self):
        provenance = self.build()["provenance"]
        self.assertEqual(provenance["license"], "cc-by-sa-4.0")
        self.assertEqual(provenance["source"], "wikipedia")
        self.assertIs(provenance["closed_model_outputs"], False)
        self.assertIn("CC BY-SA 4.0", provenance["attribution"])
        self.assertTrue(provenance["url"].startswith("https://en.wikipedia.org/wiki/"))
        self.assertEqual(provenance["retrieved"], "2026-01-01")

    def test_disambiguation_pages_are_rejected(self):
        self.assertIsNone(self.build(dict(PAYLOAD, type="disambiguation")))

    def test_short_extracts_are_rejected(self):
        self.assertIsNone(self.build(dict(PAYLOAD, extract="Too short.")))

    def test_long_extracts_are_trimmed_at_a_sentence(self):
        long_text = " ".join(["This is a sentence about the topic."] * 40)
        answer = self.build(dict(PAYLOAD, extract=long_text), max_chars=200)["messages"][2]["content"]
        self.assertLessEqual(len(answer), 200)
        self.assertTrue(answer.endswith("."), answer[-30:])

    def test_question_names_the_topic(self):
        row = self.build()
        self.assertEqual(row["messages"][1]["content"], "What is Photosynthesis?")
        self.assertEqual(row["messages"][0]["content"], SYSTEM)

    def test_every_allowed_source_declares_a_permitted_licence(self):
        for name, meta in self.module.SOURCES.items():
            self.assertIn(meta["license"], facets.ALLOWED_LICENSES, name)
            self.assertNotIn(name, facets.BLOCKED_SOURCES, name)


if __name__ == "__main__":
    unittest.main()
