"""Tests for the bounded sacred geography and magic history catalog."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import sacred


class SacredCatalogTests(unittest.TestCase):
    def test_catalog_is_bounded_and_labeled(self):
        self.assertGreaterEqual(len(sacred.ENTRIES), 40)
        self.assertEqual(set(sacred.CATEGORIES), {item["category"] for item in sacred.ENTRIES})
        for item in sacred.ENTRIES:
            self.assertIn(item["claim"], sacred.CLAIMS, item["id"])
            self.assertTrue(item["summary"].strip(), item["id"])
            self.assertTrue(item["url"].startswith("https://en.wikipedia.org/"), item["id"])

    def test_space_temples_are_not_a_discovery_claim(self):
        item = next(value for value in sacred.ENTRIES if value["id"] == "space-temples")
        self.assertIn(item["claim"], ("fiction", "speculation"))
        self.assertIn("no verified", item["summary"].lower())

    def test_lookup_handles_accents_and_titles(self):
        self.assertEqual(sacred.lookup("Gobekli Tepe")["matches"][0]["id"], "gobekli-tepe")
        self.assertEqual(sacred.lookup("Göbekli Tepe")["matches"][0]["id"], "gobekli-tepe")
        self.assertEqual(sacred.lookup("Key of Solomon")["matches"][0]["id"], "key-of-solomon")
        self.assertEqual(sacred.lookup("space temples")["matches"][0]["id"], "space-temples")

    def test_audit_passes(self):
        report = sacred.audit()
        self.assertTrue(report["ok"], report["missing"])
        self.assertEqual(report["missing"], [])
        self.assertEqual(report["invalid"], [])
        self.assertEqual(report["missing_keys"], [])
        self.assertEqual(report["invalid_keys"], [])
        self.assertEqual(report["unlock_claims"], [])
        self.assertEqual(len(report["rows"]), len(sacred.AUDIT_CASES))

    def test_relics_and_portals_are_labeled(self):
        expected = {
            "ark-of-the-covenant": "belief",
            "holy-grail": "legend",
            "holy-chalice-valencia": "belief",
            "holy-portals": "fiction",
            "shambhala": "legend",
            "el-dorado": "legend",
            "atlantis": "legend",
        }
        for entry_id, claim in expected.items():
            item = next(value for value in sacred.ENTRIES if value["id"] == entry_id)
            self.assertEqual(item["claim"], claim, entry_id)

    def test_unlock_key_audit_finds_no_real_keys(self):
        report = sacred.key_audit()
        self.assertTrue(report["ok"])
        self.assertEqual(report["checked"], len(sacred.ENTRIES))
        self.assertEqual(report["unlock_claims"], [])
        self.assertGreater(report["matches"], 0)
        for row in report["rows"]:
            self.assertFalse(row["unlock_claim"], row["id"])
            self.assertTrue(row["symbolic_only"], row["id"])
            self.assertIn(row["claim"], sacred.CLAIMS, row["id"])
        text = sacred.key_audit_text(report)
        self.assertIn("actual unlock claims: 0", text)
        self.assertIn("A symbolic key is not a real unlock", text)

    def test_chronovisor_keys_are_context_only(self):
        data = sacred.predict_keys()
        self.assertEqual(data["count"], len(sacred.ENTRIES))
        self.assertEqual(len({item["key"] for item in data["keys"]}), data["count"])
        for item in data["keys"]:
            self.assertEqual(item["use"], "context-only")
            self.assertFalse(item["chronovisor_note"].startswith("A prediction"))
            if item["claim"] in ("belief", "legend", "fiction", "culture"):
                self.assertFalse(item["evidence"], item["id"])
        text = sacred.predict_text(data)
        self.assertIn("not precognition", text)
        self.assertIn("not past-viewing", text)

    def test_text_keeps_the_boundary(self):
        text = sacred.text()
        self.assertIn("not exhaustive", text)
        self.assertIn("not a claim of supernatural power", text)
        self.assertIn("Space temples are fiction", text)
        self.assertIn("VOIDAI SACRED GEOGRAPHY AND MAGIC HISTORY", text)


if __name__ == "__main__":
    unittest.main()
