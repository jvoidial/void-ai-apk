"""The Kabbalah and world magic timeline stays synced with the atlas and Worker."""

import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import atlas, magic, predict


def read(relative):
    with open(os.path.join(ROOT, relative), encoding="utf-8") as handle:
        return handle.read()


class MagicCatalogTests(unittest.TestCase):
    def test_entries_are_labelled_and_bounded(self):
        data = magic.scan()
        self.assertEqual(data["count"], 17)
        self.assertEqual(len(data["entries"]), 17)
        self.assertIn("not a complete atlas", data["disclosure"])
        self.assertIn("not as a magic device", data["disclosure"])
        for item in data["entries"]:
            self.assertIn(item["claim"], magic.CLAIMS)
            self.assertTrue(item["region"])
            self.assertTrue(item["period"])
            self.assertTrue(item["url"].startswith("https://"))
            self.assertEqual(item["category"], "magic")

    def test_kabbalah_terms_are_found(self):
        data = magic.timeline("Kabbalah, Ein Sof, Sefirot, Zohar, Lurianic Safed")
        ids = [item["id"] for item in data["entries"]]
        for expected in ("kabbalah", "zohar", "lurianic-safed"):
            self.assertIn(expected, ids)
        self.assertEqual(magic.timeline("Kabbalah")["total"], 17)

    def test_atlas_includes_the_same_magic_entries(self):
        report = atlas.scan()
        self.assertIn("magic", report["sources"])
        self.assertEqual(report["sources"]["magic"], len(magic.ENTRIES))
        self.assertIn("magic", report["categories"])
        matches = atlas.lookup("Kabbalah")
        self.assertTrue(any(item["id"] == "magic:kabbalah" for item in matches))
        context = atlas.context("Kabbalah, Ein Sof, Sefirot, Zohar")
        self.assertIn("[ATLAS]", context)
        self.assertIn("Kabbalah", context)
        self.assertEqual(predict.MAGIC_TIMELINE, magic.ENTRIES)
        self.assertEqual(
            predict.magic_timeline("Zohar")["entries"],
            magic.timeline("Zohar")["entries"],
        )

    def test_worker_timeline_matches_the_python_catalog(self):
        worker = read("cloudflare-worker/worker.js")
        start = worker.index("const MAGIC_TIMELINE = [")
        end = worker.index("];", start)
        block = worker[start:end]
        ids = re.findall(r"\{ id: '([^']+)'", block)
        self.assertEqual(len(ids), len(magic.ENTRIES))
        self.assertEqual(sorted(ids), sorted(item["id"] for item in magic.ENTRIES))
        self.assertIn("magicTimeline(raw, 4)", worker)
        self.assertRegex(worker, r"add\('magic', /\\b\(magics\?")
        self.assertIn("Regional history:", worker)


if __name__ == "__main__":
    unittest.main()
