import json
import unittest
from contextlib import redirect_stdout
from io import StringIO

from voidai import atlas, atlas_expand, symbolic
from voidai.cli import main


class SymbolicTests(unittest.TestCase):
    def test_catalog(self):
        report = symbolic.describe()
        self.assertEqual(report["protocol"], "voidai-symbolic")
        self.assertGreaterEqual(len(report["commands"]), 8)

    def test_vortex_deterministic(self):
        first = symbolic.execute("VORTEX", {"seed": "voidai"})
        second = symbolic.execute("VORTEX", {"seed": "voidai"})
        self.assertTrue(first["ok"])
        self.assertEqual(first["sequence"], second["sequence"])

    def test_boundary(self):
        result = symbolic.execute("CLASSIFY", {"text": "quantum healing"})
        self.assertEqual(result["label"], "not science")

    def test_cli_describe(self):
        output = StringIO()
        with redirect_stdout(output):
            code = main(["symbolic", "describe", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["protocol"], "voidai-symbolic")

    def test_bot_command(self):
        text = symbolic.command("vortex", user="test")
        self.assertIn("PHB God-Code Vortex", text)
        self.assertIn("symbolic", text.lower())

    def test_open_all_engines_reports_every_gate(self):
        result = symbolic.execute("OPEN", {"user": "test"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["command"], "OPEN")
        self.assertGreaterEqual(len(result["engines"]), 20)
        self.assertEqual(len(result["gates"]), 10)
        self.assertEqual(
            sorted(result["open_families"] + result["closed_families"]),
            sorted(row["family"] for row in result["gates"]),
        )
        self.assertEqual(result["counts"]["modes"], 13)
        self.assertEqual(result["counts"]["geometry_entries"], 24)
        self.assertGreaterEqual(result["counts"]["atlas_entries"], 570)
        self.assertIn("not omniscience", result["disclosure"])

    def test_find_searches_atlas_magic_and_geometry(self):
        result = symbolic.execute("FIND", {"text": "kabbalah geometry", "user": "test"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["command"], "FIND")
        self.assertTrue(result["atlas"])
        self.assertTrue(result["magic"])
        self.assertTrue(result["geometry"] or result["families"])

    def test_find_all_returns_every_engine_index(self):
        result = symbolic.execute("FIND", {"text": "all", "user": "test"})
        self.assertTrue(result["ok"])
        self.assertGreaterEqual(len(result["atlas"]), 570)
        self.assertEqual(len(result["magic"]), 17)
        self.assertEqual(len(result["geometry"]), 24)
        self.assertEqual(len(result["families"]), 10)
        self.assertEqual(len(result["modes"]), 13)
        self.assertEqual(len(result["layers"]), 6)

    def test_predict_routes_to_forecast_domains(self):
        result = symbolic.execute("PREDICT", {
            "text": "Will a hydrogen collider find dark matter?",
        })
        self.assertTrue(result["ok"])
        self.assertIn("physics", result["domains"])
        self.assertIn("matter", result["domains"])
        self.assertTrue(result["in_bound"])
        self.assertTrue(result["out_of_bound"])
        text = symbolic.command("predict will a collider find dark matter", user="test")
        self.assertIn("VOIDAI SYMBOLIC PREDICT", text)
        self.assertIn("out of bound", text)

    def test_define_works_like_a_dictionary(self):
        result = symbolic.execute("DEFINE", {"text": "hydrogen", "user": "test"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["command"], "DEFINE")
        self.assertTrue(result["word_key"]["ok"])
        self.assertEqual(result["word"], "hydrogen")
        self.assertTrue(result["definition"])
        self.assertTrue(result["definitions"])
        text = symbolic.command("define kabbalah", user="test")
        self.assertIn("VOIDAI SYMBOLIC DEFINE", text)
        self.assertIn("Kabbalah", text)
        self.assertIn("word:kabbalah", text)

    def test_find_covers_requested_domains(self):
        terms = (
            "atlas", "magic", "geometries", "decay", "chaos",
            "consciousness", "veil", "resonance", "rf", "frequency",
            "schumann", "phb", "vitruvian", "systems", "space",
            "answers", "decode",
        )
        for term in terms:
            with self.subTest(term=term):
                result = symbolic.execute("FIND", {"text": term, "user": "test"})
                self.assertTrue(result["ok"], term)
                self.assertGreater(result["total"], 0, term)

    def test_atlas_read_is_full_and_bounded(self):
        result = symbolic.execute("ATLAS", {"text": "kabbalah", "user": "test"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["command"], "ATLAS")
        self.assertEqual(result["total"], len(atlas.ENTRIES) + len(atlas_expand.EXPANSION_ENTRIES))
        self.assertTrue(result["entries"])


if __name__ == "__main__":
    unittest.main()
