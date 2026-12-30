"""The release, APK, and model checks are runnable and parse the tree."""

import importlib.util
import io
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))


def _load(name):
    path = ROOT / "scripts" / ("%s.py" % name)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_apk = _load("check_apk")
check_models = _load("check_models")


class ApkCheckTests(unittest.TestCase):
    def test_expected_version_comes_from_the_tree(self):
        version, code = check_apk._expected()
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        self.assertTrue(code.isdigit())

    def test_a_file_that_is_not_an_apk_fails_instead_of_raising(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "not.apk"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("readme.txt", "not an apk")
            results = check_apk.check(path)
        names = {name: ok for name, ok, _ in results}
        self.assertFalse(names["classes.dex"])
        self.assertFalse(names["bundled UI"])
        # without androguard the run stops before the manifest; either way a
        # file that is not an APK must never come back clean
        self.assertFalse(names.get("manifest", names.get("androguard")))

    def test_missing_file_is_a_clean_error(self):
        self.assertEqual(check_apk.main(["/nonexistent.apk"]), 1)

    def test_terminal_edition_keeps_the_base_version(self):
        self.assertTrue(check_apk.version_matches("1.8.62", "1.8.62"))
        self.assertTrue(check_apk.version_matches("1.8.62-terminal", "1.8.62"))
        self.assertFalse(check_apk.version_matches("1.8.61", "1.8.62"))
        self.assertFalse(check_apk.version_matches("1.8.62-other", "1.8.62"))

    def test_each_asset_name_maps_to_its_package(self):
        cases = {
            ("VOIDASI.1.8.66.apk", "1.8.66"): "com.voidai.app",
            ("VOIDASI.1.8.66.ipa", "1.8.66"): "com.voidai.app",
            ("VOIDASI-BOT.1.8.66.apk", "1.8.66"): "com.voidai.bot",
            ("VOIDASI-GPT.1.8.66.apk", "1.8.66"): "com.voidasi.gpt",
            ("VOIDASI-TERMINAL.1.8.66.apk", "1.8.66"): "com.voidai.app",
            ("VOID-AI-1.8.66-release.apk", "1.8.66"): "com.voidai.app",
            ("VOID-AI-BOT-1.8.66-release.apk", "1.8.66"): "com.voidai.bot",
            ("VOIDASI.1.8.65.apk", "1.8.65"): "com.voidasi.gpt",
        }
        for (name, version), expected in cases.items():
            self.assertEqual(check_apk.package_for_asset(name, version), expected, name)
        self.assertEqual(check_apk.package_for_asset("release-manifest.json", "1.8.66"), "")

    def test_release_asset_name_follows_the_voidasi_rename(self):
        self.assertEqual(check_apk._asset_name("1.8.63"), "VOIDASI.1.8.63.apk")
        self.assertEqual(check_apk._asset_name("1.8.64"), "VOIDASI.1.8.64.apk")
        self.assertEqual(
            check_apk._asset_name("1.8.62"), "VOID-AI-Odyssey-1.8.62-release.apk"
        )


class ModelCheckTests(unittest.TestCase):
    def test_token_prefers_the_environment(self):
        previous = os.environ.get("HF_TOKEN")
        os.environ["HF_TOKEN"] = "from-env"
        try:
            self.assertEqual(check_models._token(), "from-env")
        finally:
            if previous is None:
                del os.environ["HF_TOKEN"]
            else:
                os.environ["HF_TOKEN"] = previous

    def test_weight_suffixes_cover_the_published_formats(self):
        for name in ("model.safetensors", "pytorch_model.pt", "pytorch_model.bin", "m.gguf"):
            self.assertTrue(name.endswith(check_models.WEIGHT_SUFFIXES))


if __name__ == "__main__":
    unittest.main()
