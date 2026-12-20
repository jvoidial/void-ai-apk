"""The pinned release key and the index must agree."""

import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PIN = ROOT / "keys" / "release-ml-dsa-65-public.pem"
INDEX = ROOT / "hf-spaces" / "voidasi-bot" / "releases.json"


def fingerprint(pem: bytes) -> str:
    return hashlib.sha256(pem.strip()).hexdigest()


class PinnedKeyTests(unittest.TestCase):
    def setUp(self):
        self.pem = PIN.read_bytes()
        self.index = json.loads(INDEX.read_text(encoding="utf-8"))

    def test_the_pin_is_a_public_key_not_a_private_one(self):
        self.assertIn(b"-----BEGIN PUBLIC KEY-----", self.pem)
        self.assertNotIn(b"PRIVATE KEY", self.pem)

    def test_the_documented_fingerprint_matches_the_key(self):
        readme = (PIN.parent / "README.md").read_text(encoding="utf-8")
        self.assertIn(fingerprint(self.pem)[:16], readme)

    def test_every_index_entry_carries_the_pinned_fingerprint(self):
        self.assertTrue(self.index["releases"])
        for entry in self.index["releases"]:
            with self.subTest(tag=entry["tag"]):
                key = entry.get("signing_key")
                self.assertIsNotNone(key, "index entry has no signing_key")
                self.assertEqual(key["algorithm"], "ML-DSA-65")
                self.assertEqual(key["fingerprint"], fingerprint(self.pem)[:16])
                self.assertEqual(key["sha256"], fingerprint(self.pem))
                self.assertEqual(key["trust"], "pinned")

    def test_the_latest_entry_is_trusted(self):
        latest = self.index["latest"]
        entry = next(e for e in self.index["releases"] if e["tag"] == latest)
        self.assertEqual(entry["signing_key"]["trust"], "pinned",
                         "the newest release in the index is not signed with the pinned key")

    def test_the_sidecar_files_match_the_index(self):
        folder = INDEX.parent / "releases"
        for entry in self.index["releases"]:
            sidecar = folder / ("%s.json" % entry["tag"])
            with self.subTest(tag=entry["tag"]):
                self.assertTrue(sidecar.is_file(), "missing sidecar")
                side = json.loads(sidecar.read_text(encoding="utf-8"))
                self.assertEqual(side["signing_key"], entry["signing_key"])


class VersionOrderTests(unittest.TestCase):
    def test_versions_sort_numerically_not_lexically(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "check_release_keys", ROOT / "scripts" / "check_release_keys.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertLess(module.version_key("v1.8.9"), module.version_key("v1.8.56"))
        self.assertLess(module.version_key("v1.8.56"), module.version_key("v1.8.60"))


if __name__ == "__main__":
    unittest.main()
