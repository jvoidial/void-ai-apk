"""Tests for the public Hugging Face system Space manifest."""

import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import build_hf_space  # noqa: E402


class HfSpaceTests(unittest.TestCase):
    def setUp(self):
        self.payload = build_hf_space.payload()

    def test_canonical_counts(self):
        counts = self.payload["counts"]
        self.assertEqual(counts["modes"], 11)
        self.assertEqual(counts["layers"], 6)
        self.assertEqual(counts["circuits"], 5)
        self.assertEqual(counts["geometries"], 24)
        self.assertEqual(counts["metric_keys"], 34)
        self.assertGreaterEqual(counts["features"], 80)

    def test_modes_are_complete(self):
        modes = self.payload["modes"]
        self.assertEqual(len({mode["id"] for mode in modes}), len(modes))
        circuits = {item["id"] for item in self.payload["circuits"]}
        for mode in modes:
            self.assertTrue(mode["instruction"])
            self.assertTrue(set(mode["circuits"]).issubset(circuits))
        deep = next(mode for mode in modes if mode["id"] == "deep")
        self.assertIn("think", deep["aliases"])

    def test_geometry_catalog_is_bounded(self):
        geometries = self.payload["geometries"]
        self.assertEqual(len({item["id"] for item in geometries}), len(geometries))
        self.assertEqual({item["dimensions"] for item in geometries}, {0, 1, 2, 3, 4, 5})
        self.assertIn("tesseract", {item["id"] for item in geometries})
        self.assertIn("penteract", {item["id"] for item in geometries})

    def test_symbolic_consciousness_is_included(self):
        sc = self.payload["symbolic_consciousness"]
        self.assertEqual(sc["version"], "0.1")
        self.assertIn("not sentient", sc["disclosure"].lower())
        self.assertEqual(sc["limits"]["veil"], 0.58)
        self.assertGreaterEqual(sc["smoke"]["total"], 10)
        self.assertIn("consciousness", self.payload["assets"]["space"]["note"])

    def test_static_page_has_no_credentials(self):
        paths = [
            os.path.join(ROOT, "hf-space", "index.html"),
            os.path.join(ROOT, "hf-space", "app.js"),
            os.path.join(ROOT, "hf-space", "system.json"),
        ]
        parts = []
        for path in paths:
            with open(path, encoding="utf-8") as handle:
                parts.append(handle.read())
        text = "\n".join(parts)
        for name in ("HF_TOKEN", "SUPABASE_SERVICE_ROLE_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY"):
            self.assertNotIn(name, text)
        self.assertNotIn("Authorization", text)

    def test_manifest_is_current(self):
        with open(os.path.join(ROOT, "hf-space", "system.json"), encoding="utf-8") as handle:
            current = handle.read()
        self.assertEqual(current, build_hf_space.render())
        self.assertEqual(json.loads(current)["name"], "VOIDASI")


if __name__ == "__main__":
    unittest.main()
