"""Tests for the China/Japan Astra source scanner."""

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "astra_source_scan", ROOT / "scripts" / "astra_source_scan.py"
)
SCAN = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = SCAN
SPEC.loader.exec_module(SCAN)


class LicenseTests(unittest.TestCase):
    def test_permissive(self):
        self.assertEqual(SCAN.classify_license("apache-2.0"), "permissive")
        self.assertEqual(SCAN.classify_license("mit"), "permissive")

    def test_conditional(self):
        self.assertEqual(SCAN.classify_license("llama3.1"), "conditional")
        self.assertEqual(SCAN.classify_license("other"), "conditional")

    def test_noncommercial(self):
        self.assertEqual(SCAN.classify_license("cc-by-nc-4.0"), "noncommercial")

    def test_unknown_requires_review(self):
        self.assertEqual(SCAN.classify_license("unknown"), "review")
        self.assertEqual(SCAN.classify_license(""), "review")


class SizeTests(unittest.TestCase):
    def test_dense_size(self):
        self.assertEqual(SCAN.parse_size_b("RakutenAI-7B-chat"), "7B")

    def test_moe_size(self):
        self.assertEqual(SCAN.parse_size_b("Qwen3-235B-A22B"), "235B")

    def test_no_size(self):
        self.assertEqual(SCAN.parse_size_b("llm-jp-3"), "")


class ScanTests(unittest.TestCase):
    def test_scan_org_normalizes_metadata(self):
        org = SCAN.Org("China", "Qwen", "Alibaba")

        def fake_fetch(url, timeout):
            self.assertIn("author=Qwen", url)
            return [
                {
                    "id": "Qwen/Qwen3-4B-Instruct",
                    "downloads": 100,
                    "likes": 10,
                    "tags": ["license:apache-2.0", "text-generation"],
                    "pipeline_tag": "text-generation",
                },
                {"id": "Qwen/private-model", "private": True, "tags": []},
            ]

        models, error = SCAN.scan_org(org, 8, 1, 0, fetcher=fake_fetch)
        self.assertIsNone(error)
        self.assertEqual(len(models), 1)
        self.assertEqual(models[0]["id"], "Qwen/Qwen3-4B-Instruct")
        self.assertEqual(models[0]["license_status"], "permissive")
        self.assertEqual(models[0]["size"], "4B")

    def test_filter_terms_apply(self):
        org = SCAN.Org("Japan", "stabilityai", "Stability AI Japan", ("japanese",))
        self.assertFalse(SCAN.is_candidate({"id": "stabilityai/sdxl"}, org))
        self.assertTrue(SCAN.is_candidate({"id": "stabilityai/japanese-stablelm"}, org))

    def test_non_generative_pipelines_are_skipped(self):
        org = SCAN.Org("China", "Qwen", "Alibaba")
        self.assertFalse(
            SCAN.is_candidate({"id": "Qwen/Qwen3-Embedding", "pipeline_tag": "feature-extraction"}, org)
        )
        self.assertTrue(
            SCAN.is_candidate({"id": "Qwen/Qwen3-8B", "pipeline_tag": "text-generation"}, org)
        )

    def test_report_contains_boundaries(self):
        document = {
            "generated_at": "2026-12-06T00:00:00+00:00",
            "models": [
                {
                    "id": "Qwen/Qwen3-4B",
                    "url": "https://huggingface.co/Qwen/Qwen3-4B",
                    "region": "China",
                    "company": "Alibaba",
                    "size": "4B",
                    "downloads": 1,
                    "likes": 1,
                    "license": "apache-2.0",
                    "license_status": "permissive",
                    "pipeline_tag": "text-generation",
                }
            ],
            "errors": [],
        }
        report = SCAN.build_report(document)
        self.assertIn("China", report)
        self.assertIn("Japan", report)
        self.assertIn("does not download", report)
        self.assertIn("Training and compute vendors", report)
        self.assertIn("NVIDIA NeMo", report)
        self.assertIn("not sentient", report)


if __name__ == "__main__":
    unittest.main()
