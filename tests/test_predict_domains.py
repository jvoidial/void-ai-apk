"""Forecast domains: what each field can calculate, and what it refuses."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import predict  # noqa: E402

USER = "predict-domain-test"


class DomainTests(unittest.TestCase):
    def test_every_domain_names_what_it_cannot_do(self):
        data = predict.domains()
        self.assertEqual(len(data), len(predict.DOMAINS))
        for item in data:
            self.assertTrue(item["calculable"])
            self.assertTrue(item["not_calculable"])

    def test_history_refuses_scene_recovery(self):
        data = predict.domain("history")
        joined = " ".join(data["not_calculable"])
        self.assertIn("past scene", joined)
        self.assertIn("provenance", data["method"])

    def test_dna_lists_sequence_calculations(self):
        data = predict.domain("dna")
        names = [item["name"] for item in data["calculable"]]
        self.assertIn("GC content", names)
        self.assertIn("reverse complement", names)

    def test_math_lists_polyhedra(self):
        data = predict.domain("math")
        names = [item["name"] for item in data["calculable"]]
        self.assertIn("polyhedron volume", names)
        self.assertIn("maze path length", names)

    def test_unknown_domain_is_rejected(self):
        with self.assertRaises(predict.PredictError):
            predict.domain("alchemy")

    def test_template_uses_the_domain_defaults(self):
        data = predict.template("Will the archive digitize?", "history")
        self.assertEqual(data["domain"], "history")
        self.assertEqual(data["indicators"], predict.domain("history")["indicators"])
        self.assertTrue(data["not_calculable"])

    def test_template_without_a_domain_is_unchanged(self):
        data = predict.template("plain question")
        self.assertIsNone(data["domain"])
        self.assertEqual(data["not_calculable"], [])

    def test_a_forecast_remembers_its_domain(self):
        result = predict.new("Will the sequence assemble?", domain_name="dna", user=USER)
        forecast = result["forecast"]
        self.assertEqual(forecast["domain"], "dna")
        self.assertTrue(forecast["not_calculable"])

    def test_brief_covers_life_space_physics_and_consciousness(self):
        data = predict.brief("Predict consciousness, energy, matter, antimatter, human life, space, and microscopic states")
        self.assertIn("consciousness", data["domains"])
        self.assertIn("physics", data["domains"])
        self.assertIn("human", data["domains"])
        self.assertIn("space", data["domains"])
        self.assertIn("neural correlates", data["calculable"])
        self.assertIn("annihilation", data["calculable"])
        combined = " ".join(data["not_calculable"])
        self.assertIn("first-person experience", combined)
        self.assertIn("free energy", combined)

    def test_brief_keeps_symbolic_terms_symbolic(self):
        data = predict.brief("Predict keys, veils, states, and chronovisor")
        self.assertEqual(data["primary"], "symbolic")
        combined = " ".join(data["not_calculable"])
        self.assertIn("past scene", combined)
        self.assertIn("real unlock", combined)
        self.assertIn("precognition", combined)

    def test_brief_detects_dna_sequence(self):
        data = predict.brief("Predict GC content for ACGTACGTACGT")
        self.assertEqual(data["primary"], "dna")
        self.assertIn("GC content", data["calculable"])

    def test_brief_covers_kabbalah_and_magic_history(self):
        data = predict.brief("Explain Kabbalah, the Sefirot, the Zohar, and regional magic history")
        self.assertIn("magic", data["domains"])
        self.assertIn("magic", predict.brief("all magics and entries")["domains"])
        self.assertIn("Kabbalah and text history", data["calculable"])
        combined = " ".join(data["not_calculable"])
        self.assertIn("supernatural", combined)
        self.assertIn("magical text", combined)

    def test_magic_timeline_is_bounded_and_labels_claims(self):
        data = predict.magic_timeline("Kabbalah")
        self.assertEqual(data["total"], len(predict.MAGIC_TIMELINE))
        ids = [item["id"] for item in data["entries"]]
        self.assertIn("kabbalah", ids)
        for item in data["entries"]:
            self.assertIn(item["claim"], ("history", "belief", "legend", "fiction", "science", "culture"))
            self.assertTrue(item["region"])
            self.assertTrue(item["period"])
        self.assertIn("not a complete atlas", data["disclosure"])
        self.assertIn("not as a magic device", data["disclosure"])

    def test_brief_covers_the_full_domain_map(self):
        data = predict.brief(
            "Predict science and pseudo science, poly maths, space-time dilations, "
            "books, layers, atlas, geometry, geometric families, magic, and knowledge"
        )
        for name in ("science", "pseudoscience", "math", "physics", "books",
                     "layers", "atlas", "geometry", "geometric", "magic", "knowledge"):
            self.assertIn(name, data["domains"])
        self.assertEqual(data["in_bound"], data["calculable"])
        self.assertEqual(data["out_of_bound"], data["not_calculable"])
        self.assertIn("time dilation", data["calculable"])
        self.assertIn("a new law of nature", data["not_calculable"])


class DomainCliTests(unittest.TestCase):
    def test_cli_domains_json(self):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "python-src")
        result = subprocess.run(
            [sys.executable, "-m", "voidai", "predict", "domains", "--json"],
            cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(len(payload), len(predict.DOMAINS))


if __name__ == "__main__":
    unittest.main()
