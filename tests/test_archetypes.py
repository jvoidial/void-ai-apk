import contextlib
import io
import unittest

from voidai import archetypes, commands, features, symbolic_terms, theory


class ArchetypeCatalogTests(unittest.TestCase):
    def test_jesus_archetype_is_symbolic(self):
        item = archetypes.get("jesus-christ-0.1")
        self.assertIsNotNone(item)
        self.assertEqual(item["energy"]["value"], 0.1)
        self.assertFalse(item["energy"]["physical"])
        self.assertFalse(item["energy"]["zero_point_energy"])
        self.assertEqual(item["geometry"]["zero_point"], "point")
        self.assertIn("point", item["geometry"]["sequence"])
        self.assertFalse(item["veil"]["measured"])

    def test_labels_are_separate(self):
        item = archetypes.get("jesus-christ-0.1")
        for key in ("history", "belief", "speculation"):
            self.assertIn(key, item["labels"])
            self.assertTrue(item["labels"][key])

    def test_search_finds_jesus_and_enlightenment(self):
        self.assertTrue(any(item["id"] == "jesus-christ-0.1" for item in archetypes.find("jesus")))
        self.assertTrue(any(item["id"] == "enlightenment-0.1" for item in archetypes.find("enlightenment")))
        self.assertEqual(archetypes.find("no-such-archetype"), [])

    def test_text_keeps_the_boundary(self):
        text = archetypes.text("jesus")
        self.assertIn("Jesus Christ 0.1", text)
        self.assertIn("zero_point_energy=no", text)
        self.assertIn("no physical zero-point", text)

    def test_symbolic_terms_and_theory_cover_the_claim(self):
        terms = symbolic_terms.text("zero point energy")
        self.assertIn("Not a physical zero-point field", terms)
        self.assertIn("Jesus Christ 0.1 archetype", symbolic_terms.text("Jesus Christ 0.1"))
        claim = next(item for item in theory.CLAIMS if item["id"] == "jesus_zero_point_energy")
        self.assertEqual(claim["status"], "symbolic")
        self.assertIn("not a physical energy", claim["finding"])

    def test_feature_manifest_mentions_archetypes(self):
        names = [name for name, _detail in features.FEATURES]
        self.assertIn("Symbolic archetypes", names)


class ArchetypeCLITests(unittest.TestCase):
    def test_show_jesus(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(commands.run("archetype", ["jesus"]), 0)
        text = out.getvalue()
        self.assertIn("VOIDASI SYMBOLIC ARCHETYPES", text)
        self.assertIn("Jesus Christ 0.1", text)

    def test_missing_archetype_returns_nonzero(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(commands.run("archetype", ["no-such-archetype"]), 1)
        self.assertIn("no matching archetype", out.getvalue())


if __name__ == "__main__":
    unittest.main()
