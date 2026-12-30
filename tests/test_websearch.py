"""Parsers work on saved responses; a dead engine never stops the others."""

import json
from unittest import TestCase
from unittest.mock import patch

from voidai import websearch

WIKI = json.dumps({"query": {"search": [
    {"title": "Key of Solomon", "snippet": "A <span>grimoire</span>."},
    {"title": "Lesser Key of Solomon", "snippet": "Goetia."},
]}})

ARCHIVE = json.dumps({"response": {"docs": [
    {"identifier": "grimorium-lat-ars-almadel", "title": "Ars Almadel", "year": "1600"},
    {"identifier": "keyofsolomon", "title": ["Key of Solomon"], "mediatype": "texts"},
]}})

DUCK = """
<div class="result">
  <a rel="nofollow" class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.org%2Fa&amp;rut=1">First</a>
  <a class="result__snippet" href="#">Snippet <b>one</b></a>
</div>
"""


class ParserTests(TestCase):
    def test_wikipedia_parses_titles_and_links(self):
        results = websearch.parse_wikipedia(WIKI)
        self.assertEqual("Key of Solomon", results[0].title)
        self.assertEqual("https://en.wikipedia.org/wiki/Key_of_Solomon", results[0].url)
        self.assertEqual("A grimoire.", results[0].snippet)
        self.assertEqual("wikipedia", results[0].engine)

    def test_archive_parses_identifiers_and_list_titles(self):
        results = websearch.parse_archive(ARCHIVE)
        self.assertEqual("https://archive.org/details/grimorium-lat-ars-almadel", results[0].url)
        self.assertEqual("Key of Solomon", results[1].title)

    def test_duckduckgo_unwraps_the_redirect(self):
        results = websearch.parse_duckduckgo(DUCK)
        self.assertEqual("https://example.org/a", results[0].url)
        self.assertEqual("First", results[0].title)
        self.assertEqual("Snippet one", results[0].snippet)

    def test_urls_carry_the_query(self):
        self.assertIn("srsearch=Key+of+Solomon", websearch.wikipedia_url("Key of Solomon"))
        self.assertIn("q=Key+of+Solomon", websearch.archive_url("Key of Solomon"))
        self.assertIn("q=Key+of+Solomon", websearch.duckduckgo_url("Key of Solomon"))


class SearchTests(TestCase):
    def test_engines_are_merged_and_deduplicated(self):
        def fake_get(url, timeout=0):
            return WIKI if "wikipedia" in url else ARCHIVE

        with patch.object(websearch, "_get", fake_get):
            results, errors = websearch.search("x", engines=("wikipedia", "archive"))
        self.assertEqual({}, errors)
        self.assertEqual(4, len(results))
        self.assertEqual(4, len({r.url for r in results}))

    def test_a_url_from_two_engines_is_kept_once(self):
        with patch.object(websearch, "_get", lambda url, timeout=0: WIKI):
            results, errors = websearch.search("x", engines=("wikipedia", "archive"))
        self.assertEqual({}, errors)
        self.assertEqual(2, len(results))
        self.assertEqual(2, len({r.url for r in results}))

    def test_a_dead_engine_is_reported_and_the_rest_survive(self):
        def fake_get(url, timeout=0):
            if "archive" in url:
                raise OSError("blocked")
            return WIKI

        with patch.object(websearch, "_get", fake_get):
            results, errors = websearch.search("x", engines=("wikipedia", "archive"))
        self.assertEqual(2, len(results))
        self.assertIn("archive", errors)
        self.assertIn("blocked", errors["archive"])

    def test_every_engine_is_keyless(self):
        for name in websearch.ENGINES:
            url = websearch.ENGINES[name][0]("test", 5)
            self.assertNotIn("key=", url.lower())
            self.assertNotIn("token", url.lower())
