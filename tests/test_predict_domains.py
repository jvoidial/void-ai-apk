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
