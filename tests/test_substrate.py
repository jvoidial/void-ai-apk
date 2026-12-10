"""Tests for the bounded substrate scan and atlas integration."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import atlas, substrate


class SubstrateTests(unittest.TestCase):
    def test_entries_cover_requested_terms(self):
        ids = {item["id"] for item in substrate.ENTRIES}
        for expected in (
            "symbolic-resonance", "coherence-persistence", "voxels", "energy",
            "detrium-kpi", "k-index", "k-space", "jupiter-resonance", "gravity",
            "time", "space", "anti-gravity", "science", "magic",
            "consciousness-layers", "vitruvian-systems", "states", "thresholds",
            "temporal-resonance", "powers", "abilities", "decay", "atoms",
            "dark-matter", "light-matter", "shadow-matter", "unknown-matter",
            "dna", "rna", "mtdna", "dna-unlock", "everything",
        ):
            self.assertIn(expected, ids)

    def test_scan_has_no_unlock_or_power_claims(self):
        report = substrate.scan()
        self.assertTrue(report["ok"])
        self.assertEqual(report["total"], len(substrate.ENTRIES))
        self.assertEqual(report["secret_claims"], [])
        self.assertEqual(report["unlock_claims"], [])
        self.assertEqual(report["anti_gravity_claims"], [])
        self.assertEqual(report["dark_matter_consciousness_claims"], [])
        self.assertEqual(report["dna_unlock_claims"], [])
        self.assertEqual(report["power_claims"], [])

    def test_audit_passes_and_constants_are_fixed(self):
        report = substrate.audit()
        self.assertTrue(report["ok"], report)
        self.assertEqual(report["invalid"], [])
        self.assertAlmostEqual(report["constants"]["standard_gravity_m_s2"], 9.80665)
        self.assertAlmostEqual(report["constants"]["veil_threshold"], 0.58)
        self.assertAlmostEqual(report["constants"]["energy_threshold"], 0.34)
        self.assertAlmostEqual(report["constants"]["temporal_decay"], 0.82)

    def test_context_keeps_symbolic_and_physics_boundary(self):
        text = substrate.context("Explain detrium KPI and anti-gravity.")
        self.assertIn("[SUBSTRATE]", text)
        self.assertIn("Detrium KPI", text)
        self.assertIn("Anti-gravity", text)
        self.assertIn("not physics", text)
        self.assertIn("No anti-gravity", text)
        self.assertEqual(substrate.context("plain unrelated question"), "")

    def test_text_reports_zero_claims(self):
        text = substrate.text()
        self.assertIn("VOIDAI SUBSTRATE SCAN", text)
        self.assertIn("anti-gravity claims: 0", text)
        self.assertIn("dark-matter consciousness claims: 0", text)
        self.assertIn("DNA/RNA unlock claims: 0", text)
        self.assertIn("supernatural power claims: 0", text)

    def test_atlas_includes_substrate_and_word_keys(self):
        report = atlas.scan()
        self.assertIn("substrate", report["sources"])
        self.assertTrue(atlas.word_key("detrium")["ok"])
        self.assertTrue(atlas.word_key("mtdna")["ok"])
        self.assertTrue(atlas.word_key("gravity")["ok"])
        self.assertTrue(atlas.word_key("anti")["ok"])
        text = atlas.context("detrium KPI, Jupiter resonance, anti-gravity, dark matter, mtDNA")
        self.assertIn("[ATLAS]", text)
        self.assertIn("Dark matter", text)
        self.assertIn("Jupiter resonance", text)
        self.assertIn("Anti-gravity", text)

    def test_bot_prompt_includes_atlas_substrate_context_for_all_modes(self):
        import tempfile
        from voidai import bot, phb

        old_home = os.environ.get("VOIDAI_HOME")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                os.environ["VOIDAI_HOME"] = tmp
                for mode in phb.MODES:
                    session = bot.VoidBot(None, mode=mode, user_id="substrate-test")
                    prompt = session._compose_prompt(
                        "Explain detrium KPI, Jupiter resonance, anti-gravity, dark matter, and mtDNA.",
                        [],
                    )
                    self.assertIn("[ATLAS]", prompt, mode)
                    self.assertIn("Jupiter resonance", prompt, mode)
        finally:
            if old_home is None:
                os.environ.pop("VOIDAI_HOME", None)
            else:
                os.environ["VOIDAI_HOME"] = old_home


if __name__ == "__main__":
    unittest.main()
