import contextlib
import io
import json
import unittest
from unittest import mock

from voidai import commands, doi, live


CROSSREF = json.dumps({
    "message": {
        "items": [
            {
                "DOI": "10.1000/example",
                "title": ["A primary result on antibiotic resistance"],
                "author": [{"given": "Ada", "family": "Lovelace"}],
                "issued": {"date-parts": [[2024, 5, 1]]},
                "URL": "https://doi.org/10.1000/example",
                "abstract": "<jats:p>Resistance rises under selection.</jats:p>",
                "type": "journal-article",
                "container-title": ["Journal of Tests"],
            }
        ]
    }
})


class LiveTests(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(live._clean("<p>Hello&nbsp; world</p>"), "Hello world")

    def test_crossref_parses_primary_record(self):
        with mock.patch.object(live, "_get", return_value=CROSSREF):
            rows = live._crossref("antibiotic resistance", 1, 2)
        self.assertEqual(len(rows), 1)
        item = rows[0]
        self.assertEqual(item["provider"], "crossref")
        self.assertEqual(item["title"], "A primary result on antibiotic resistance")
        self.assertEqual(item["authors"], ["Ada Lovelace"])
        self.assertEqual(item["year"], 2024)
        self.assertEqual(item["doi"], "10.1000/example")
        self.assertIn("selection", item["abstract"])

    def test_search_dedupes_and_reports_provider_errors(self):
        def good(query, limit, timeout, sort):
            return [
                {"provider": "crossref", "title": "Same paper", "url": "https://doi.org/1", "doi": "1", "authors": [], "year": 2024, "venue": "", "abstract": ""},
                {"provider": "crossref", "title": "Same paper again", "url": "https://doi.org/1", "doi": "1", "authors": [], "year": 2024, "venue": "", "abstract": ""},
            ]

        def broken(query, limit, timeout, sort):
            raise RuntimeError("offline")

        with mock.patch.dict(live._FETCHERS, {"crossref": good, "arxiv": broken}):
            data = live.search("test", limit=5, providers="crossref,arxiv", timeout=2)
        self.assertEqual(len(data["results"]), 1)
        self.assertEqual(data["errors"][0]["provider"], "arxiv")
        self.assertIn("offline", data["errors"][0]["error"])

    def test_unknown_provider(self):
        with self.assertRaises(live.LiveError):
            live.search("test", providers="unknown")

    def test_empty_query(self):
        with self.assertRaises(live.LiveError):
            live.search(" ")

    def test_context_has_citation_and_boundary(self):
        def good(query, limit, timeout, sort):
            return [{"provider": "pubmed", "title": "A trial", "url": "https://pubmed.ncbi.nlm.nih.gov/1/", "doi": None, "authors": ["A. Author"], "year": "2024", "venue": "Lancet", "abstract": "Result."}]

        with mock.patch.dict(live._FETCHERS, {"pubmed": good}):
            block = live.context("trial", providers="pubmed", timeout=2)
        self.assertIn("LIVE RETRIEVAL CONTEXT", block)
        self.assertIn("https://pubmed.ncbi.nlm.nih.gov/1/", block)
        self.assertIn("lead rather than an answer", block)

    def test_search_verify_attaches_status(self):
        def good(query, limit, timeout, sort):
            return [{"provider": "crossref", "title": "A paper", "url": "https://doi.org/1", "doi": "10.1000/1", "authors": [], "year": 2024, "venue": "", "abstract": ""}]

        fake = {"retraction": {"status": "clean"}, "open_access": {"is_oa": True, "status": "gold", "url": "https://example.org"}}
        with mock.patch.dict(live._FETCHERS, {"crossref": good}):
            with mock.patch.object(doi, "verify", return_value=fake):
                data = live.search("test", providers="crossref", verify=True)
        self.assertEqual(data["results"][0]["verification"]["retraction"]["status"], "clean")

    def test_search_recent_uses_recent_order(self):
        seen = []

        def good(query, limit, timeout, sort):
            seen.append(sort)
            return [{"provider": "crossref", "title": "A paper", "url": "https://doi.org/1", "doi": "10.1000/1", "authors": [], "year": 2024, "venue": "", "abstract": ""}]

        with mock.patch.dict(live._FETCHERS, {"crossref": good}):
            data = live.search("test", providers="crossref", sort="recent")
        self.assertEqual(seen, ["recent"])
        self.assertEqual(data["sort"], "recent")

    def test_cli_json(self):
        fake = {
            "ok": True,
            "version": live.VERSION,
            "query": "test",
            "providers": ["crossref"],
            "results": [{"provider": "crossref", "title": "A paper", "url": "https://doi.org/1", "authors": [], "year": 2024, "venue": "Journal", "abstract": ""}],
            "errors": [],
            "disclosure": live.DISCLOSURE,
        }
        buffer = io.StringIO()
        with mock.patch.object(live, "search", return_value=fake):
            with contextlib.redirect_stdout(buffer):
                self.assertEqual(commands.cmd_live(["test", "--json"]), 0)
        payload = json.loads(buffer.getvalue())
        self.assertEqual(payload["results"][0]["title"], "A paper")


if __name__ == "__main__":
    unittest.main()
