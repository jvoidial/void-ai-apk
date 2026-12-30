"""A release audit must catch missing files, wrong bytes, and unsigned releases."""

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import release_audit  # noqa: E402

MANIFEST = {
    "created_at": "2026-12-16T00:00:00Z",
    "files": [
        {"name": "app.apk", "sha256": "aaa"},
        {"name": "LICENSE", "sha256": "bbb"},
    ],
}

ASSETS = [
    {"name": "app.apk", "digest": "sha256:aaa"},
    {"name": "LICENSE", "digest": "sha256:bbb"},
    {"name": "release-manifest.json", "digest": "sha256:ccc"},
    {"name": "release-manifest.json.mldsa65.sig", "digest": "sha256:ddd"},
]


class CompareTests(unittest.TestCase):
    def test_matching_release_passes(self):
        result = release_audit.compare(MANIFEST, ASSETS)
        self.assertTrue(result["ok"])
        self.assertEqual(result["present"], 2)
        self.assertTrue(result["signed"])

    def test_missing_asset_fails(self):
        assets = [a for a in ASSETS if a["name"] != "app.apk"]
        result = release_audit.compare(MANIFEST, assets)
        self.assertFalse(result["ok"])
        self.assertEqual(result["missing"], ["app.apk"])

    def test_wrong_bytes_fail(self):
        assets = [dict(a) for a in ASSETS]
        assets[0]["digest"] = "sha256:zzz"
        result = release_audit.compare(MANIFEST, assets)
        self.assertFalse(result["ok"])
        self.assertEqual(result["mismatched"], ["app.apk"])

    def test_missing_signature_fails(self):
        assets = [a for a in ASSETS if a["name"] != release_audit.SIG_NAME]
        result = release_audit.compare(MANIFEST, assets)
        self.assertFalse(result["ok"])
        self.assertFalse(result["signed"])

    def test_manifest_and_signature_are_not_counted_as_extras_in_errors(self):
        result = release_audit.compare(MANIFEST, ASSETS)
        self.assertIn("release-manifest.json", result["extras"])
        self.assertTrue(result["ok"])

    def test_asset_without_digest_is_unchecked_not_passed(self):
        assets = [dict(a) for a in ASSETS]
        assets[0]["digest"] = ""
        result = release_audit.compare(MANIFEST, assets)
        self.assertFalse(result["ok"])
        self.assertEqual(result["unchecked"], ["app.apk"])

    def test_text_states_the_verdict(self):
        text = release_audit.text_audit(
            dict(release_audit.compare(MANIFEST, ASSETS), repo="o/r", tag="v1", assets=4)
        )
        self.assertIn("release matches its manifest", text)


class RemoteTests(unittest.TestCase):
    def test_https_remote(self):
        self.assertEqual(
            release_audit.repo_from_remote("https://github.com/jvoidial/void-ai-apk.git"),
            "jvoidial/void-ai-apk",
        )

    def test_ssh_remote(self):
        self.assertEqual(
            release_audit.repo_from_remote("git@github.com:jvoidial/void-ai-apk.git"),
            "jvoidial/void-ai-apk",
        )

    def test_remote_with_credentials(self):
        self.assertEqual(
            release_audit.repo_from_remote("https://user:token@github.com/o/r.git"),
            "o/r",
        )

    def test_env_var_overrides_git_origin(self):
        os.environ[release_audit.REPO_ENV] = "env/repo"
        try:
            self.assertEqual(release_audit.detect_repo(), "env/repo")
        finally:
            del os.environ[release_audit.REPO_ENV]

    def test_unparseable_remote(self):
        self.assertEqual(release_audit.repo_from_remote(""), "")
        self.assertEqual(release_audit.repo_from_remote("nonsense"), "")


class SweepTests(unittest.TestCase):
    def test_text_summarises_each_release(self):
        results = [
            dict(release_audit.compare(MANIFEST, ASSETS), repo="o/r", tag="v1", assets=4),
            {"repo": "o/r", "tag": "v2", "ok": False, "error": "boom"},
        ]
        text = release_audit.text_audit_all(results)
        self.assertIn("v1", text)
        self.assertIn("FAILED", text)
        self.assertIn("1 of 2 releases", text)

    def test_empty_sweep_is_reported(self):
        self.assertIn("no releases", release_audit.text_audit_all([]))


class VerdictTests(unittest.TestCase):
    def test_unsigned_release_is_reported_not_failed(self):
        results = [
            dict(release_audit.compare(MANIFEST, ASSETS), repo="o/r", tag="v1", assets=4),
            {"repo": "o/r", "tag": "gguf-0.6b-v1", "ok": False,
             "verdict": "unsigned", "reason": "no release-manifest.json", "assets": 33},
        ]
        text = release_audit.text_audit_all(results)
        self.assertIn("UNSIGNED", text)
        self.assertNotIn("FAILED", text)
        self.assertIn("1 unsigned", text)
        self.assertIn("1 of 2 releases", text)

    def test_draft_release_is_reported_as_a_draft(self):
        results = [{"repo": "o/r", "tag": "astra-build", "ok": False,
                    "verdict": "draft", "reason": "draft release, not published"}]
        text = release_audit.text_audit_all(results)
        self.assertIn("DRAFT", text)
        self.assertIn("1 draft", text)

    def test_list_tags_skips_drafts(self):
        original = release_audit.list_releases
        release_audit.list_releases = lambda repo, token="", limit=10: [
            {"tag": "v2", "draft": True}, {"tag": "v1", "draft": False},
        ]
        try:
            self.assertEqual(release_audit.list_tags("o/r"), ["v1"])
        finally:
            release_audit.list_releases = original


class DefaultTagTests(unittest.TestCase):
    def test_text_audit_reports_an_unsigned_release_without_crashing(self):
        text = release_audit.text_audit({
            "repo": "o/r", "tag": "gguf-0.6b-v1", "assets": 33, "ok": False,
            "verdict": "unsigned", "reason": "no release-manifest.json",
        })
        self.assertIn("UNSIGNED", text)
        self.assertIn("gguf-0.6b-v1", text)

    def test_latest_tag_skips_lane_releases(self):
        original = release_audit.list_releases
        release_audit.list_releases = lambda repo, token="", limit=10: [
            {"tag": "gguf-0.6b-v1", "draft": False},
            {"tag": "desktop-v0.1.2", "draft": False},
            {"tag": "v1.8.64", "draft": False},
            {"tag": "v1.8.63", "draft": False},
        ]
        try:
            self.assertEqual(release_audit.latest_tag("o/r"), "v1.8.64")
        finally:
            release_audit.list_releases = original

    def test_latest_tag_falls_back_to_the_newest_tag(self):
        original_releases = release_audit.list_releases
        original_newest = release_audit.newest_tag
        release_audit.list_releases = lambda repo, token="", limit=10: [
            {"tag": "gguf-0.6b-v1", "draft": False},
        ]
        release_audit.newest_tag = lambda repo, token="": "gguf-0.6b-v1"
        try:
            self.assertEqual(release_audit.latest_tag("o/r"), "gguf-0.6b-v1")
        finally:
            release_audit.list_releases = original_releases
            release_audit.newest_tag = original_newest


if __name__ == "__main__":
    unittest.main()
