import contextlib
import io
import json
import unittest
from unittest import mock

from voidai import commands, doi


CROSSREF_RETRACTED = json.dumps({
    "message": {
        "DOI": "10.1016/s0140-6736(97)11096-0",
        "title": ["RETRACTED: A study"],
        "author": [{"given": "Andrew", "family": "Wakefield"}],
        "issued": {"date-parts": [[1998, 2, 28]]},
        "container-title": ["The Lancet"],
        "publisher": "Elsevier",
        "type": "journal-article",
        "is-referenced-by-count": 2000,
        "updated-by": [
            {"DOI": "10.1016/s0140-6736(10)60175-4", "type": "retraction", "label": "Retraction", "updated": {"date-time": "2010-02-06T00:00:00Z"}, "source": "retraction-watch"},
        ],
    }
})

OPENALEX_RETRACTED = json.dumps({
    "id": "https://openalex.org/W1",
    "is_retracted": True,
    "cited_by_count": 2000,
    "open_access": {"is_oa": False, "oa_status": "closed", "oa_url": None, "any_repository_has_fulltext": False},
    "best_oa_location": None,
})

CROSSREF_OA = json.dumps({
    "message": {
        "DOI": "10.1371/journal.pone.0000308",
        "title": ["Sharing Detailed Research Data"],
        "author": [{"given": "Heather", "family": "Piwowar"}],
        "issued": {"date-parts": [[2007]]},
        "container-title": ["PLoS ONE"],
        "publisher": "Public Library of Science",
        "type": "journal-article",
        "is-referenced-by-count": 900,
        "updated-by": [],
    }
})

OPENALEX_OA = json.dumps({
    "id": "https://openalex.org/W2",
    "is_retracted": False,
    "cited_by_count": 900,
    "open_access": {"is_oa": True, "oa_status": "gold", "oa_url": "https://doi.org/10.1371/journal.pone.0000308", "any_repository_has_fulltext": True},
    "best_oa_location": {
        "is_oa": True,
        "landing_page_url": "https://doi.org/10.1371/journal.pone.0000308",
        "pdf_url": "https://journals.plos.org/plosone/article/file?id=10.1371/journal.pone.0000308&type=printable",
        "license": "cc-by",
        "version": "publishedVersion",
        "source": {"display_name": "PLoS ONE"},
    },
})


class DoiTests(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(doi.normalize("https://doi.org/10.1000/ABC"), "10.1000/ABC")
        self.assertEqual(doi.normalize("doi: 10.1000/ABC"), "10.1000/ABC")
        with self.assertRaises(doi.DoiError):
            doi.normalize("not-a-doi")

    def test_retracted(self):
        def get(url, timeout):
            return CROSSREF_RETRACTED if "crossref" in url else OPENALEX_RETRACTED

        with mock.patch.object(doi.live, "_get", side_effect=get):
            data = doi.verify("10.1016/S0140-6736(97)11096-0", timeout=2)
        self.assertTrue(data["ok"])
        self.assertEqual(data["retraction"]["status"], "retracted")
        self.assertTrue(data["retraction"]["is_retracted"])
        self.assertEqual(data["retraction"]["notices"][0]["type"], "retraction")
        self.assertFalse(data["open_access"]["is_oa"])
        self.assertEqual(data["cited_by"], 2000)

    def test_open_access(self):
        def get(url, timeout):
            return CROSSREF_OA if "crossref" in url else OPENALEX_OA

        with mock.patch.object(doi.live, "_get", side_effect=get):
            data = doi.verify("10.1371/journal.pone.0000308", timeout=2)
        self.assertEqual(data["retraction"]["status"], "clean")
        self.assertTrue(data["open_access"]["is_oa"])
        self.assertEqual(data["open_access"]["status"], "gold")
        self.assertEqual(data["open_access"]["license"], "cc-by")
        self.assertIn("plos.org", data["open_access"]["pdf_url"])

    def test_correction(self):
        corrected = json.loads(CROSSREF_OA)
        corrected["message"]["updated-by"] = [{"DOI": "10.1/correction", "type": "correction", "label": "Correction"}]
        clean = json.loads(OPENALEX_OA)
        clean["is_retracted"] = False

        def get(url, timeout):
            return json.dumps(corrected) if "crossref" in url else json.dumps(clean)

        with mock.patch.object(doi.live, "_get", side_effect=get):
            data = doi.verify("10.1371/journal.pone.0000308", timeout=2)
        self.assertEqual(data["retraction"]["status"], "corrected")

    def test_unknown_when_sources_fail(self):
        with mock.patch.object(doi.live, "_get", side_effect=RuntimeError("offline")):
            data = doi.verify("10.1000/example", timeout=2)
        self.assertFalse(data["ok"])
        self.assertEqual(data["retraction"]["status"], "unknown")
        self.assertEqual(len(data["errors"]), 2)

    def test_context(self):
        def get(url, timeout):
            return CROSSREF_RETRACTED if "crossref" in url else OPENALEX_RETRACTED

        with mock.patch.object(doi.live, "_get", side_effect=get):
            block = doi.context("10.1016/S0140-6736(97)11096-0", timeout=2)
        self.assertIn("[DOI VERIFICATION]", block)
        self.assertIn("Retraction: retracted", block)
        self.assertIn("Open access: no", block)

    def test_cli_json(self):
        fake = {
            "ok": True,
            "version": doi.VERSION,
            "doi": "10.1000/example",
            "title": "A paper",
            "retraction": {"status": "clean", "is_retracted": False, "notices": []},
            "open_access": {"is_oa": True, "status": "gold", "url": "https://example.org/paper"},
            "errors": [],
            "disclosure": doi.DISCLOSURE,
        }
        buffer = io.StringIO()
        with mock.patch.object(doi, "verify", return_value=fake):
            with contextlib.redirect_stdout(buffer):
                self.assertEqual(commands.cmd_doi(["10.1000/example", "--json"]), 0)
        payload = json.loads(buffer.getvalue())
        self.assertEqual(payload["doi"], "10.1000/example")


if __name__ == "__main__":
    unittest.main()
