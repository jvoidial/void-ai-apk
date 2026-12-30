"""Local tests for the HF/GitHub model manifest comparison."""

import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "check_model_sync.py")
spec = importlib.util.spec_from_file_location("check_model_sync", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ModelSyncTests(unittest.TestCase):
    def test_digest_normalisation(self):
        self.assertEqual(module.normalise_digest("sha256:ABC"), "abc")
        self.assertEqual(module.normalise_digest("abc"), "abc")

    def test_model_map_covers_the_published_preview(self):
        expected = {
            "voidasi-gpt-0.6b-model.safetensors",
            "voidasi-gpt-0.6b-adapter.safetensors",
            "voidasi-gpt-0.6b-README.md",
            "voidasi-gpt-0.6b-MODEL_STATUS.json",
            "voidasi-gpt-0.6b-TRAINING.md",
            "voidasi-gpt-0.6b-training_report.json",
            "voidasi-gpt-0.6b-LICENSE",
        }
        self.assertEqual(set(module.MODEL_MAP.values()), expected)

    def test_lfs_hash_match_and_missing_asset(self):
        tree = {
            "model.safetensors": {
                "path": "model.safetensors",
                "size": 10,
                "lfs": {"oid": "a" * 64},
            }
        }
        assets = {
            "voidasi-gpt-0.6b-model.safetensors": {
                "name": "voidasi-gpt-0.6b-model.safetensors",
                "size": 10,
                "digest": "sha256:" + "a" * 64,
                "url": "https://example.invalid/model",
            }
        }
        rows = module.compare({}, assets, tree, download_small=False)
        by_name = {row["hf"]: row for row in rows}
        self.assertTrue(by_name["model.safetensors"]["ok"])
        self.assertEqual(by_name["model.safetensors"]["mode"], "sha256")
        self.assertFalse(by_name["README.md"]["ok"])

    def test_size_mismatch_fails(self):
        tree = {"model.safetensors": {"size": 10, "lfs": {"oid": "a" * 64}}}
        assets = {"voidasi-gpt-0.6b-model.safetensors": {
            "size": 11, "digest": "sha256:" + "a" * 64, "url": "https://example.invalid",
        }}
        rows = module.compare({}, assets, tree, download_small=False)
        row = next(item for item in rows if item["hf"] == "model.safetensors")
        self.assertFalse(row["ok"])
        self.assertEqual(row["detail"], "size differs")


if __name__ == "__main__":
    unittest.main()


class MirroredReleaseTests(unittest.TestCase):
    def release(self, tag, names, draft=False):
        return {"tag_name": tag, "draft": draft,
                "assets": [{"name": name, "size": 1} for name in names]}

    def test_skips_newer_releases_without_the_mirror(self):
        releases = [
            self.release("gguf-0.6b-v1", ["MANIFEST.json", "SHA256SUMS"]),
            self.release("v1.8.64", ["voidasi-gpt-0.6b-model.safetensors", "LICENSE"]),
            self.release("v1.8.63", ["voidasi-gpt-0.6b-model.safetensors"]),
        ]
        release, assets = module.pick_mirrored_release(releases)
        self.assertEqual(release["tag_name"], "v1.8.64")
        self.assertIn("voidasi-gpt-0.6b-model.safetensors", assets)

    def test_ignores_draft_releases(self):
        releases = [
            self.release("v1.9.0", ["voidasi-gpt-0.6b-model.safetensors"], draft=True),
            self.release("v1.8.64", ["voidasi-gpt-0.6b-MODEL_STATUS.json"]),
        ]
        release, _ = module.pick_mirrored_release(releases)
        self.assertEqual(release["tag_name"], "v1.8.64")

    def test_reports_a_partial_mirror(self):
        releases = [self.release("v1.8.64", ["voidasi-gpt-0.6b-LICENSE"])]
        release, assets = module.pick_mirrored_release(releases)
        self.assertEqual(set(assets), {"voidasi-gpt-0.6b-LICENSE"})

    def test_returns_nothing_when_no_release_mirrors(self):
        release, assets = module.pick_mirrored_release([self.release("v1.8.64", ["A.apk"])])
        self.assertIsNone(release)
        self.assertEqual(assets, {})
