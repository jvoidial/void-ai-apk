"""Tests for live scholarship connectors and local science catalogs."""

import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import scholarship  # noqa: E402


class ScholarshipTests(unittest.TestCase):
    def test_links_are_https_and_encoded(self):
        for kind in ("papers", "patents"):
            for link in scholarship.links("CRISPR test", kind):
                self.assertTrue(link["url"].startswith("https://"), link)
        self.assertIn("CRISPR+test", scholarship.links("CRISPR test")[0]["url"])

    def test_openalex_parser(self):
        payload = {
            "results": [{
                "id": "https://openalex.org/W1",
                "doi": "https://doi.org/10.1/example",
                "title": "A test paper",
                "publication_year": 2020,
                "cited_by_count": 7,
                "authorships": [{"author": {"display_name": "Ada Lovelace"}}],
                "primary_location": {"source": {"display_name": "Test Journal"}},
                "abstract_inverted_index": {"Hello": [0], "world": [1]},
            }]
        }
        rows = scholarship._parse_openalex(payload)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "A test paper")
        self.assertEqual(rows[0]["authors"], ["Ada Lovelace"])
        self.assertEqual(rows[0]["summary"], "Hello world")
        self.assertEqual(rows[0]["url"], "https://doi.org/10.1/example")

    def test_crossref_parser(self):
        payload = {
            "message": {
                "items": [{
                    "DOI": "10.1/example",
                    "title": ["A crossref paper"],
                    "author": [{"given": "Grace", "family": "Hopper"}],
                    "published": {"date-parts": [[1952]]},
                    "container-title": ["Proceedings"],
                    "URL": "http://doi.org/10.1/example",
                    "abstract": "<jats:p>Short abstract.</jats:p>",
                }]
            }
        }
        rows = scholarship._parse_crossref(payload)
        self.assertEqual(rows[0]["authors"], ["Grace Hopper"])
        self.assertEqual(rows[0]["year"], 1952)
        self.assertEqual(rows[0]["summary"], "Short abstract.")

    def test_arxiv_parser(self):
        xml = """<?xml version="1.0"?>
        <feed xmlns="http://www.w3.org/2005/Atom">
          <entry>
            <id>http://arxiv.org/abs/1234.5678v1</id>
            <title>A preprint</title>
            <summary>An abstract.</summary>
            <published>2024-01-02T00:00:00Z</published>
            <author><name>Ada Lovelace</name></author>
          </entry>
        </feed>"""
        rows = scholarship._parse_arxiv(xml)
        self.assertEqual(rows[0]["title"], "A preprint")
        self.assertEqual(rows[0]["year"], "2024")
        self.assertEqual(rows[0]["url"], "https://arxiv.org/abs/1234.5678v1")

    @unittest.skipUnless(scholarship.XML_HARDENED, "defusedxml is not installed")
    def test_arxiv_rejects_entity_expansion(self):
        xml = '<!DOCTYPE feed [<!ENTITY x "y">]><feed>&x;</feed>'
        with self.assertRaises(scholarship.ScholarshipError):
            scholarship._parse_arxiv(xml)

    def test_pubmed_parsers(self):
        search = {"esearchresult": {"idlist": ["123", "456"]}}
        self.assertEqual(scholarship._pubmed_ids(search), ["123", "456"])
        summary = {
            "result": {
                "123": {
                    "title": "A biomedical paper",
                    "pubdate": "2023 Jan",
                    "source": "Test Journal",
                    "authors": [{"name": "Ada Lovelace"}],
                    "articleids": [{"idtype": "doi", "value": "10.1/example"}],
                }
            }
        }
        rows = scholarship._parse_pubmed_summary(summary, ["123"])
        self.assertEqual(rows[0]["title"], "A biomedical paper")
        self.assertEqual(rows[0]["year"], "2023")
        self.assertEqual(rows[0]["doi"], "10.1/example")
        self.assertEqual(rows[0]["url"], "https://pubmed.ncbi.nlm.nih.gov/123/")

    def test_uspto_odp_parser(self):
        payload = {"patentFileWrapperDataBag": [{
            "applicationNumberText": "17123456",
            "applicationMetaData": {
                "inventionTitle": "Laser widget",
                "inventorBag": [{"inventorNameText": "Ada Lovelace"}],
                "earliestPublicationNumber": "US 2024-0123456 A1",
                "publicationDateBag": ["2024-05-01"],
            },
        }]}
        rows = scholarship._parse_uspto_odp(payload)
        self.assertEqual(rows[0]["title"], "Laser widget")
        self.assertEqual(rows[0]["authors"], ["Ada Lovelace"])
        self.assertEqual(rows[0]["patent_id"], "17123456")
        self.assertEqual(rows[0]["url"], "https://patents.google.com/patent/US20240123456A1/en")

    def test_patents_without_key_use_local_catalog(self):
        with patch.dict(os.environ, {"USPTO_ODP_API_KEY": "", "PATENTSVIEW_API_KEY": ""}, clear=False):
            result = scholarship.search_patents("laser", limit=2)
        self.assertTrue(result["ok"])
        self.assertEqual(result["source"], "local")
        self.assertIn("USPTO_ODP_API_KEY", result["notice"])
        self.assertTrue(result["results"])
        self.assertTrue(result["results"][0]["url"].startswith("https://"))

    def test_science_and_claims_are_local(self):
        science = scholarship.search_science("CODATA", limit=2)
        self.assertTrue(science["ok"])
        self.assertEqual(science["pack"], "science")
        claims = scholarship.search_pseudoscience("homeopathy", limit=2)
        self.assertTrue(claims["ok"])
        self.assertEqual(claims["results"][0]["pack"], "pseudoscience")
        self.assertTrue(claims["results"][0]["boundary"])

    def test_coverage_does_not_expose_key(self):
        with patch.dict(os.environ, {"USPTO_ODP_API_KEY": "secret-value", "PATENTSVIEW_API_KEY": ""}, clear=False):
            payload = scholarship.coverage()
        self.assertTrue(payload["live"]["uspto_odp"]["configured"])
        self.assertNotIn("secret-value", json.dumps(payload))

    def test_json_preserves_transport_errors(self):
        with self.assertRaises(scholarship.ScholarshipError) as ctx:
            scholarship._json("https://example.invalid/works")
        self.assertIn("host is not allowed", str(ctx.exception))

    def test_invalid_source_is_rejected(self):
        with self.assertRaises(scholarship.ScholarshipError):
            scholarship.search_papers("test", source="unknown")

    def test_audit_passes(self):
        report = scholarship.audit()
        self.assertTrue(report["ok"], report["issues"])
        self.assertGreaterEqual(report["packs"], 7)


if __name__ == "__main__":
    unittest.main()
