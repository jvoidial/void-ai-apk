"""The Space index must list every published version, not just the newest."""

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "sync_release_index.py"
spec = importlib.util.spec_from_file_location("sync_release_index", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

TEMPLATE = {
    "repositories": {"bot": {"id": "VOIDASI/voidasi-bot"}},
    "schema": 1,
    "signing_key": {"trust": "pinned"},
}


def release(tag, names, published="2026-12-20T00:00:00Z"):
    return {
        "tag_name": tag,
        "published_at": published,
        "body": "notes",
        "assets": [
            {
                "name": name,
                "size": 10,
                "content_type": "application/octet-stream",
                "digest": "sha256:" + "a" * 64,
                "download_count": 0,
                "browser_download_url": "https://example.invalid/%s" % name,
            }
            for name in names
        ],
    }


class EntryTests(unittest.TestCase):
    def test_entry_is_built_from_the_release_itself(self):
        entry = module.entry_from_release(
            release("v1.8.30", ["VOID-AI-1.8.30-release.apk", "VOID-AI-BOT-1.8.30-release.apk",
                                "voidasi-gpt-0.6b-LICENSE"]),
            TEMPLATE,
        )
        self.assertEqual(entry["tag"], "v1.8.30")
        self.assertEqual(entry["version"], "1.8.30")
        self.assertEqual(entry["name"], "VOIDAI 1.8.30")
        self.assertEqual(entry["url"], "https://github.com/%s/releases/tag/v1.8.30" % module.REPO)
        names = {asset["name"] for asset in entry["assets"]}
        self.assertIn("VOID-AI-1.8.30-release.apk", names)
        self.assertEqual([a["name"] for a in entry["bot_assets"]],
                         ["VOID-AI-BOT-1.8.30-release.apk"])
        self.assertEqual([a["name"] for a in entry["gpt_assets"]],
                         ["voidasi-gpt-0.6b-LICENSE"])

    def test_release_without_a_key_leaves_the_key_empty(self):
        entry = module.entry_from_release(release("v1.7.20", ["app.apk"]), TEMPLATE)
        self.assertIsNone(entry["signing_key"])

    def test_app_tag_filter_ignores_lane_releases(self):
        self.assertTrue(module.APP_TAG.match("v1.8.64"))
        self.assertFalse(module.APP_TAG.match("gguf-0.6b-v1"))
        self.assertFalse(module.APP_TAG.match("desktop-v0.1.2"))


class FinishTests(unittest.TestCase):
    def build(self, tags):
        index = {"releases": [], "versions": [], "latest": ""}
        folder = tempfile.mkdtemp()
        published = []
        for position, tag in enumerate(tags):
            entry = module.entry_from_release(
                release(tag, ["app-%s.apk" % tag], published="2026-12-%02dT00:00:00Z" % (position + 1)),
                TEMPLATE,
            )
            entry["signing_key"] = {"trust": "pinned" if position % 2 else "self-signed"}
            published.append(entry)
        index["releases"] = [dict(entry) for entry in published]
        for entry in published:
            module.write_sidecar(os.path.join(folder, "releases.json"), entry)
        return index, os.path.join(folder, "releases.json")

    def test_inline_entries_are_capped_and_every_version_kept(self):
        tags = ["v1.%d.0" % minor for minor in range(1, 21)]
        index, path = self.build(tags)
        versions = module.finish(index, path)
        self.assertEqual(len(index["releases"]), module.FULL_ENTRIES)
        self.assertEqual(len(versions), 20)
        self.assertEqual(index["releases"][0]["tag"], "v1.20.0")
        self.assertEqual(index["latest"], "v1.20.0")
        self.assertEqual(versions[0]["tag"], "v1.20.0")
        self.assertEqual(len({item["sidecar"] for item in versions}), 20)

    def test_versions_record_their_own_trust(self):
        index, path = self.build(["v1.9.0", "v1.8.0"])
        versions = module.finish(index, path)
        trust = {item["tag"]: item["trust"] for item in versions}
        self.assertEqual(trust, {"v1.9.0": "self-signed", "v1.8.0": "pinned"})

    def test_version_order_is_numeric(self):
        index, path = self.build(["v1.8.9", "v1.8.56"])
        versions = module.finish(index, path)
        self.assertEqual([item["tag"] for item in versions], ["v1.8.56", "v1.8.9"])


class ShippedIndexTests(unittest.TestCase):
    def setUp(self):
        self.index = json.loads((ROOT / "hf-spaces/voidasi-bot/releases.json").read_text())
        self.folder = ROOT / "hf-spaces/voidasi-bot"

    def test_every_listed_version_has_a_sidecar(self):
        self.assertTrue(self.index["versions"])
        for item in self.index["versions"]:
            with self.subTest(tag=item["tag"]):
                self.assertTrue((self.folder / item["sidecar"]).is_file())

    def test_inline_entries_are_capped(self):
        self.assertLessEqual(len(self.index["releases"]), module.FULL_ENTRIES)

    def test_latest_is_an_app_version(self):
        self.assertTrue(module.APP_TAG.match(self.index["latest"]))
        self.assertIn(self.index["latest"], {item["tag"] for item in self.index["versions"]})


if __name__ == "__main__":
    unittest.main()
