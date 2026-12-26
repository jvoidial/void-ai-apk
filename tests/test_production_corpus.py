import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("build_production_corpus", ROOT / "scripts" / "build_production_corpus.py")
corpus = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(corpus)


class ProductionCorpusTests(unittest.TestCase):
    def test_split_is_deterministic(self):
        self.assertEqual(corpus.split_for("example"), corpus.split_for("example"))
        self.assertIn(corpus.split_for("example"), ("train", "val", "test"))

    def test_rows_scrub_secrets(self):
        item = corpus.row("system", "my key is sk-abcdefghijklmnopqrstuvwx", "ok")
        self.assertNotIn("sk-abcdefghijklmnopqrstuvwx", item["messages"][1]["content"])

    def test_fingerprint_is_stable(self):
        item = corpus.row("system", "question", "answer")
        self.assertEqual(corpus.fingerprint(item), corpus.fingerprint(item))

    def test_sources_have_licenses(self):
        for source in corpus.SOURCES:
            self.assertTrue(source["license"])
            self.assertIn(source["name"], corpus.BUILDERS)


if __name__ == "__main__":
    unittest.main()
