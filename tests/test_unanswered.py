import contextlib
import io
import json
import unittest
from datetime import datetime, timezone
from unittest import mock

from voidai import commands, unanswered


class UnansweredTests(unittest.TestCase):
    def test_audit_aggregates_sources(self):
        data = unanswered.audit()
        self.assertGreaterEqual(data["total"], 100)
        for source in ("discovery", "quest/millennium", "quest/life", "health/frontier", "answers", "nexus"):
            self.assertIn(source, data["by_source"])
        self.assertIn("proof", data["by_answer_type"])

    def test_scan_is_ranked(self):
        data = unanswered.scan(limit=5)
        self.assertEqual(len(data["entries"]), 5)
        scores = [item["score"] for item in data["entries"]]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertIn("what would count", unanswered.text(data).lower())

    def test_lookup_consciousness_and_riemann(self):
        consciousness = unanswered.lookup("consciousness", limit=5)
        self.assertTrue(any("consciousness" in item["question"].lower() for item in consciousness["entries"]))
        riemann = unanswered.lookup("Riemann", limit=5)
        self.assertTrue(any("riemann" in item["question"].lower() for item in riemann["entries"]))

    def test_lookup_bacteria(self):
        data = unanswered.lookup("bacteria", limit=8)
        text = " ".join(item["question"] for item in data["entries"]).lower()
        self.assertTrue("biofilm" in text or "antibiotic" in text or "phage" in text)

    def test_primary_source_links(self):
        riemann = unanswered.lookup("Riemann", limit=5)
        labels = {link["label"] for item in riemann["entries"] for link in item["links"]}
        self.assertTrue({"Clay Mathematics Institute", "arXiv", "Crossref"} & labels)
        bacteria = unanswered.lookup("bacteria", limit=5)
        labels = {link["label"] for item in bacteria["entries"] for link in item["links"]}
        self.assertIn("PubMed", labels)
        consciousness = unanswered.lookup("consciousness", limit=5)
        labels = {link["label"] for item in consciousness["entries"] for link in item["links"]}
        self.assertIn("Stanford Encyclopedia of Philosophy", labels)

    def test_providers_by_domain(self):
        self.assertIn("pubmed", unanswered._providers_for("bacteria"))
        self.assertIn("arxiv", unanswered._providers_for("mathematics"))
        self.assertIn("wikipedia", unanswered._providers_for("life"))

    def test_live_search_attaches_evidence(self):
        fake = {
            "ok": True,
            "results": [{"provider": "crossref", "title": "A paper", "url": "https://doi.org/1", "authors": [], "year": 2024, "venue": "Journal", "abstract": ""}],
            "errors": [],
        }
        with mock.patch.object(unanswered.live, "search", return_value=fake):
            data = unanswered.live_search("Riemann", limit=1, per_entry=1)
        self.assertEqual(data["entries"][0]["evidence"][0]["title"], "A paper")
        self.assertIn("Live public-index retrieval", data["disclosure"])

    def test_new_evidence_keeps_only_the_cutoff_window(self):
        current = datetime.now(timezone.utc).year
        fake = {
            "ok": True,
            "results": [
                {"provider": "crossref", "title": "Recent paper", "url": "https://doi.org/2", "year": current},
                {"provider": "crossref", "title": "Old paper", "url": "https://doi.org/3", "year": 1990},
            ],
            "errors": [],
        }
        with mock.patch.object(unanswered.live, "search", return_value=fake):
            data = unanswered.new_evidence("Riemann", limit=1, per_entry=2, since_years=2)
        self.assertEqual(data["mode"], "new-evidence")
        self.assertEqual([row["title"] for row in data["entries"][0]["new_evidence"]], ["Recent paper"])
        self.assertIn("not a validated answer", data["disclosure"])

    def test_context_for_chat(self):
        block = unanswered.context("consciousness")
        self.assertIn("[OPEN QUESTION LEDGER]", block)
        self.assertIn("unanswered or contested", block)
        self.assertIn("Boundary", block)

    def test_cli_json(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(commands.cmd_unanswered(["audit", "--json"]), 0)
        audit = json.loads(buffer.getvalue())
        self.assertGreaterEqual(audit["total"], 100)

        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(commands.cmd_unanswered(["Riemann", "--json"]), 0)
        payload = json.loads(buffer.getvalue())
        self.assertGreaterEqual(payload["total"], 1)


if __name__ == "__main__":
    unittest.main()
