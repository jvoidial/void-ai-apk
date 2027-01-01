"""Tests for the local knowledge packs and their boundary labels."""

import importlib.util
import json
import os
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import knowledge_packs, pseudoscience  # noqa: E402


def load_builder():
    path = ROOT / "scripts" / "build_knowledge_packs.py"
    spec = importlib.util.spec_from_file_location("build_knowledge_packs", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


builder = load_builder()


class KnowledgePackTests(unittest.TestCase):
    def test_magic_query_finds_boundary_entries(self):
        result = knowledge_packs.search("magic", limit=5, pack="pseudoscience")
        self.assertTrue(result["ok"])
        self.assertTrue(any(item["title"] in ("Alchemy", "Astrology") for item in result["results"]))

    def test_builder_rejects_plain_http_redirect(self):
        with self.assertRaises(ValueError):
            builder._HttpRedirectHandler().redirect_request(
                None, None, 302, "Found", {}, "ftp://example.invalid/data"
            )

    def test_pack_counts(self):
        coverage = knowledge_packs.coverage()
        packs = {item["id"]: item for item in coverage["packs"]}
        self.assertEqual(packs["openai-math"]["counts"]["results"], 379)
        self.assertEqual(packs["openai-math"]["counts"]["manuscripts"], 748)
        self.assertGreaterEqual(packs["ossu-cs"]["counts"]["courses"], 50)
        self.assertEqual(packs["science"]["counts"]["entries"], 64)
        self.assertEqual(packs["papers"]["counts"]["entries"], 40)
        self.assertEqual(packs["patents"]["counts"]["entries"], 14)
        self.assertEqual(packs["pseudoscience"]["counts"]["entries"], 26)
        self.assertEqual(packs["symbolic-research"]["counts"]["entries"], 6)
        self.assertEqual(coverage["entries"], 1357)

    def test_math_search_has_source_and_license(self):
        result = knowledge_packs.search("matrix multiplication exponent", limit=3)
        self.assertTrue(result["ok"])
        self.assertIn("openai-math", result["packs"])
        first = result["results"][0]
        self.assertEqual(first["license"], "Apache-2.0")
        self.assertTrue(first["url"].startswith("https://github.com/openai/math/"))

    def test_ossu_search_has_course_link(self):
        result = knowledge_packs.search("operating systems", limit=3)
        self.assertTrue(result["ok"])
        self.assertIn("ossu-cs", result["packs"])
        self.assertTrue(any(item["kind"] in ("course", "course-page") for item in result["results"]))
        self.assertTrue(all(item["url"].startswith("https://") for item in result["results"]))

    def test_symbolic_pack_is_labeled(self):
        result = knowledge_packs.search("bio-resonator zero boundary work", limit=3)
        self.assertTrue(result["ok"])
        item = result["results"][0]
        self.assertEqual(item["pack"], "symbolic-research")
        self.assertEqual(item["status"], "unverified speculative proposal")
        self.assertIn("not physics", item["boundary"])

    def test_context_is_bounded_and_disclosed(self):
        block = knowledge_packs.context("abc conjecture", limit=1, max_chars=3000)
        self.assertLessEqual(len(block), 3000)
        self.assertIn("Local catalog retrieval only", block)
        self.assertIn("https://github.com/openai/math/", block)

    def test_audit_passes(self):
        report = knowledge_packs.audit()
        self.assertTrue(report["ok"], report["issues"])
        self.assertEqual(report["entries"], 1357)

    def test_pseudoscience_classifies_bio_resonator(self):
        report = pseudoscience.classify("bio-resonator zero boundary work and newman's law")
        self.assertEqual(report["category"], "bio_resonator")
        self.assertEqual(report["label"], "not science")
        self.assertIn("Landauer", report["reason"])

    def test_license_texts_are_present(self):
        licenses = ROOT / "python-src" / "voidai" / "data" / "licenses"
        apache = (licenses / "openai-math-LICENSE.txt").read_text(encoding="utf-8")
        mit = (licenses / "ossu-computer-science-LICENSE.txt").read_text(encoding="utf-8")
        self.assertIn("Apache License", apache)
        self.assertIn("MIT License", mit)

    def test_pyproject_ships_pack_data(self):
        text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn("data/*.json", text)
        self.assertIn("data/licenses/*.txt", text)

    def test_web_index_embeds_compact_packs(self):
        text = (ROOT / "android-app" / "app" / "src" / "main" / "assets" / "index.html").read_text(encoding="utf-8")
        match = re.search(
            r'<script id="voidai-pack-index" type="application/json">(.*?)</script>',
            text,
            re.S,
        )
        self.assertIsNotNone(match)
        rows = json.loads(match.group(1).replace("<\\/", "</"))
        self.assertEqual(len(rows), 1357)
        self.assertIn("voidaiPackSearch", text)
        for command in ("/packs QUERY", "/papers QUERY", "/patents QUERY", "/science QUERY", "/claims QUERY"):
            self.assertIn(command, text)

    def test_science_papers_patents_and_claims_are_searchable(self):
        for query, pack, expected in (
            ("CODATA", "science", "NIST CODATA"),
            ("CRISPR", "papers", "programmable"),
            ("laser", "patents", "Ruby laser"),
            ("homeopathy", "pseudoscience", "Homeopathy"),
        ):
            result = knowledge_packs.search(query, limit=3, pack=pack)
            self.assertTrue(result["ok"], (query, pack))
            self.assertEqual(result["results"][0]["pack"], pack)
            self.assertIn(expected.lower(), result["results"][0]["title"].lower())

    def test_claims_have_boundaries(self):
        result = knowledge_packs.search("homeopathy", limit=5, pack="pseudoscience")
        self.assertTrue(result["results"])
        for item in result["results"]:
            self.assertTrue(item["boundary"])
            self.assertEqual(item["status"], "pseudoscience or rejected claim")

    def test_math_parser_handles_links_with_angle_brackets(self):
        contents = """
        <tbody><tr><td>
        **001. A result.**
        </td></tr></tbody>
        <tbody><tr><td>
        &emsp;[A title with 1 <= q < 4](preprints/example/paper.pdf)

        An abstract.
        </td></tr></tbody>
        """
        results, manuscripts, _ = builder.parse_math(contents, "")
        self.assertEqual(len(results), 1)
        self.assertEqual(len(manuscripts), 1)
        self.assertIn("1 <= q < 4", manuscripts[0]["title"])

    def test_ossu_parser_reads_courses(self):
        readme = """
        ## Core systems
        **Topics covered**:
        `memory`
        `compilers`

        Courses | Duration | Effort | Prerequisites
        :-- | :--: | :--: | :--:
        [Operating Systems](coursepages/ostep/README.md) | 10 weeks | 6 hours/week | none
        """
        rows = builder.parse_ossu(readme)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "Operating Systems")
        self.assertTrue(rows[0]["url"].startswith("https://github.com/ossu/computer-science/"))


if __name__ == "__main__":
    unittest.main()
