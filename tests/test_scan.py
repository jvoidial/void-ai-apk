"""Tests for the aggregate knowledge scan."""

import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import atlas, bot, earth, sacred, scan


class ScanTests(unittest.TestCase):
    def test_scan_covers_every_catalog(self):
        data = scan.scan()
        self.assertTrue(data["ok"])
        self.assertEqual(data["version"], "1.1")
        self.assertEqual(data["atlas"]["entries"], len(atlas.ENTRIES))
        self.assertEqual(data["atlas"]["word_keys"], len(atlas.word_keys()))
        self.assertEqual(data["earth"]["entries"], len(earth.ENTRIES))
        self.assertEqual(data["earth"]["sacred_sites"], len(sacred.ENTRIES))
        self.assertEqual(data["earth"]["temples"], 26)
        self.assertEqual(data["temples"]["count"], 26)
        self.assertEqual(data["portals"]["count"], 4)
        self.assertEqual(data["codex"]["entries"], 16)
        self.assertEqual(data["books"]["books"], 57)
        self.assertEqual(data["knowledge"]["entries"], 59)
        self.assertEqual(data["mindscape"]["entries"], 49)
        self.assertEqual(data["substrate"]["entries"], 32)
        self.assertEqual(data["metrics"]["keys"], 39)
        self.assertEqual(data["longevity"]["entries"], 32)
        self.assertEqual(data["atlas_expansion"]["entries"], 128)
        self.assertEqual(data["totals"]["atlas_expansion_entries"], 128)
        self.assertEqual(data["geometry"]["count"], 24)
        self.assertEqual(data["geometry"]["scans"], 18)
        self.assertEqual(data["placestate"]["entries"], len(sacred.ENTRIES))
        self.assertEqual(data["notes"]["count"], 0)
        self.assertEqual(data["schumann"]["fundamental_hz"], 7.83)
        self.assertEqual(data["topics"]["coding"]["knowledge"], 6)
        self.assertEqual(data["topics"]["manuscripts"]["codex"], 8)

    def test_atlas_contains_every_source(self):
        sources = atlas.scan()["sources"]
        for name in (
            "atlas", "books", "codex", "earth", "knowledge", "longevity",
            "magic", "metrics", "mindscape", "sacred", "substrate",
        ):
            self.assertIn(name, sources)

    def test_temple_and_portal_audit_has_zero_verified_claims(self):
        data = scan.scan()
        self.assertEqual(data["totals"]["verified_temple_keys"], 0)
        self.assertEqual(data["totals"]["verified_portals"], 0)
        self.assertEqual(data["totals"]["verified_immortality"], 0)
        self.assertEqual(data["totals"]["verified_resurrection"], 0)
        self.assertEqual(data["totals"]["secret_keys"], 0)
        self.assertEqual(data["temples"]["verified_keys"], [])
        self.assertEqual(data["temples"]["verified_portals"], [])
        self.assertEqual(data["portals"]["verified_portals"], [])
        names = data["temples"]["names"]
        for expected in ("Göbekli Tepe", "Stonehenge", "Angkor Wat", "Chartres Cathedral"):
            self.assertIn(expected, names)
        portal_names = [item["title"] for item in data["portals"]["entries"]]
        self.assertIn("Holy portals", portal_names)
        self.assertIn("Torii", portal_names)

    def test_audit_passes(self):
        report = scan.audit()
        self.assertTrue(report["ok"], report)
        self.assertEqual(report["invalid"], [])
        self.assertEqual(report["totals"]["verified_temple_keys"], 0)
        self.assertEqual(report["totals"]["verified_portals"], 0)

    def test_context_triggers_on_scan_topics_and_keeps_boundary(self):
        text = scan.context("scan all temples portals everywhere on earth")
        self.assertIn("[SCAN]", text)
        self.assertIn("%d atlas entries" % len(atlas.ENTRIES), text)
        self.assertIn("26 temple entries", text)
        self.assertIn("4 portal entries", text)
        self.assertIn("Göbekli Tepe", text)
        self.assertIn("Holy portals", text)
        self.assertIn("not live search", text)
        self.assertIn("No verified temple key", text)
        self.assertEqual(scan.context("what is a quicksort"), "")

    def test_temple_audit_is_deterministic_and_skips_fiction(self):
        answer = scan.temple_audit("Scan everything and tell me whether any real temple key exists.")
        self.assertIn("zero real temple keys", answer)
        self.assertIn("Verified physical temple keys: **0**", answer)
        self.assertIn("no module and no verified artifact", answer)
        self.assertIn("No real unlock", answer)
        self.assertEqual(scan.temple_audit("Write a story about a temple key."), "")
        self.assertEqual(scan.temple_audit("What is a portal in architecture?"), "")

    def test_text_reports_all_catalogs_and_zero_claims(self):
        text = scan.text()
        for marker in (
            "ATLAS: %d entries" % len(atlas.ENTRIES),
            "EARTH: %d entries" % len(earth.ENTRIES),
            "TEMPLES: 26 audited",
            "PORTALS: 4 audited", "CODEX: 16 entries", "BOOKS: 57 books",
            "KNOWLEDGE: 59 entries", "MINDSCAPE: 49 entries",
            "SUBSTRATE: 32 entries", "METRICS: 39 symbolic keys",
            "GEOMETRY: 24 shapes",
            "PLACESTATE: %d symbolic place states" % len(sacred.ENTRIES),
            "SHADOW TRIANGLE", "SCHUMANN: 7.83-33.80 Hz",
            "LONGEVITY: 32 entries", "verified temple keys: 0",
            "verified portals: 0", "verified immortality: 0",
            "verified resurrection: 0", "secret keys: 0",
        ):
            self.assertIn(marker, text)

    def test_bot_prompt_includes_aggregate_scan(self):
        old_home = os.environ.get("VOIDAI_HOME")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                os.environ["VOIDAI_HOME"] = tmp
                session = bot.VoidBot(None, mode="research", user_id="scan-test")
                prompt = session._compose_prompt(
                    "Scan all temples and portals everywhere on earth.",
                    [],
                )
                self.assertIn("[SCAN]", prompt)
                self.assertIn("26 temple entries", prompt)
                self.assertIn("4 portal entries", prompt)
                self.assertIn("No verified temple key", prompt)
        finally:
            if old_home is None:
                os.environ.pop("VOIDAI_HOME", None)
            else:
                os.environ["VOIDAI_HOME"] = old_home

    def test_mobile_scan_surface(self):
        with open(os.path.join(ROOT, "android-app/app/src/main/assets/index.html"), encoding="utf-8") as handle:
            html = handle.read()
        self.assertIn('data-va-tool="scan"', html)
        self.assertIn("SCAN_TEMPLE_TEXT", html)
        self.assertIn("SCAN_PORTAL_TEXT", html)
        self.assertIn("SCAN_GEOMETRY_TEXT", html)
        self.assertIn("SCAN_SCHUMANN_TEXT", html)
        self.assertIn("SCAN_SHADOW_TEXT", html)
        self.assertIn("SCAN_TOPICS_TEXT", html)
        self.assertIn("SCAN_NOTES_KEY", html)
        self.assertIn("scanNotesAdd", html)
        self.assertIn("`/scan temples`", html)
        self.assertIn("`/scan portals`", html)
        self.assertIn("`/scan geometry`", html)
        self.assertIn("`/scan notes`", html)


if __name__ == "__main__":
    unittest.main()
