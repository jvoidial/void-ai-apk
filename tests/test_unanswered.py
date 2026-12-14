import contextlib
import io
import json
import unittest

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
