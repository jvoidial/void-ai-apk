"""Tests for the bounded codex, scroll, and historical-layer scan."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import codex


class CodexTests(unittest.TestCase):
    def test_magic_query_finds_bounded_entries(self):
        report = codex.scan("magic")
        self.assertTrue(report["ok"])
        titles = {row["title"] for row in report["rows"]}
        self.assertIn("Harry Houdini", titles)
        self.assertIn("Voynich manuscript", titles)

    def test_catalog_covers_requested_topics(self):
        ids = {item["id"] for item in codex.ENTRIES}
        for expected in (
            "houdini", "da-vinci-codex-atlanticus", "historical-jesus", "dna",
            "dead-sea-scrolls", "nag-hammadi-library", "voynich-manuscript",
        ):
            self.assertIn(expected, ids)

    def test_scan_has_no_secret_or_unlock_claims(self):
        report = codex.scan()
        self.assertTrue(report["ok"])
        self.assertEqual(report["count"], len(codex.ENTRIES))
        self.assertEqual(report["secret_claims"], [])
        self.assertEqual(report["unlock_claims"], [])
        self.assertEqual(report["dna_unlock_claims"], [])
        for row in report["rows"]:
            self.assertEqual(row["secrets"], [])
            self.assertFalse(row["unlock_claim"])
            self.assertFalse(row["dna_unlock"])
            self.assertEqual(set(row["layers"]), {"inside", "outside", "science", "symbolic"})

    def test_dna_entry_is_science_not_unlock(self):
        report = codex.scan("DNA")
        self.assertTrue(report["ok"])
        row = report["rows"][0]
        self.assertEqual(row["id"], "dna")
        self.assertEqual(row["claim"], "science")
        self.assertFalse(row["dna_unlock"])
        self.assertIn("does not contain a verified code", row["summary"])

    def test_audit_passes(self):
        report = codex.audit()
        self.assertTrue(report["ok"], report)
        self.assertEqual(report["invalid"], [])
        self.assertEqual(report["secret_claims"], [])
        self.assertEqual(report["unlock_claims"], [])
        self.assertEqual(report["dna_unlock_claims"], [])

    def test_context_covers_multiple_requested_topics(self):
        text = codex.context(
            "Scan Houdini, the Da Vinci codex, Jesus, and DNA unlocking."
        )
        self.assertIn("[CODEX SCAN]", text)
        for name in ("Houdini", "Leonardo da Vinci", "Jesus", "DNA"):
            self.assertIn(name, text)
        self.assertIn("secrets=none", text)
        self.assertIn("dna_unlock=no", text)
        self.assertIn("No verified secret", text)
        self.assertEqual(codex.context("plain unrelated question"), "")

    def test_bot_prompt_includes_codex_context_for_all_modes(self):
        import tempfile
        from voidai import bot, phb

        old_home = os.environ.get("VOIDAI_HOME")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                os.environ["VOIDAI_HOME"] = tmp
                for mode in phb.MODES:
                    session = bot.VoidBot(None, mode=mode, user_id="codex-test")
                    prompt = session._compose_prompt("Scan Houdini and DNA.", [])
                    self.assertIn("[CODEX SCAN]", prompt, mode)
                    self.assertIn("Houdini", prompt, mode)
                    self.assertIn("DNA", prompt, mode)
        finally:
            if old_home is None:
                os.environ.pop("VOIDAI_HOME", None)
            else:
                os.environ["VOIDAI_HOME"] = old_home

    def test_text_keeps_the_boundary(self):
        text = codex.text()
        self.assertIn("VOIDAI CODEX, SCROLL, AND LAYER SCAN", text)
        self.assertIn("verified secret claims: 0", text)
        self.assertIn("consciousness unlock claims: 0", text)
        self.assertIn("DNA unlock claims: 0", text)
        self.assertIn("Undeciphered texts stay undeciphered", text)


if __name__ == "__main__":
    unittest.main()
