"""The SDK wheel on a release must be built from that tag's source."""

import importlib.util
import io
import zipfile
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("check_package_sync", ROOT / "scripts" / "check_package_sync.py")
package_sync = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(package_sync)

INIT = b'__version__ = "0.9.0"\n'


def wheel_bytes(modules, version="0.9.0"):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as wheel:
        for name, body in modules.items():
            wheel.writestr("voidai/%s" % name, body)
        wheel.writestr("voidai-%s.dist-info/METADATA" % version,
                       "Metadata-Version: 2.1\nName: voidai\nVersion: %s\n" % version)
    buffer.seek(0)
    return buffer


def compare(tree, modules, version="0.9.0", init=INIT):
    with zipfile.ZipFile(wheel_bytes(modules, version)) as wheel:
        return package_sync.compare(tree, wheel, init)


class PackageSyncTests(TestCase):
    def setUp(self):
        self.tree = {"__init__.py": INIT, "alpha.py": b"a = 1\n", "beta.py": b"b = 2\n"}

    def test_identical_wheel_matches_the_tag(self):
        result = compare(self.tree, dict(self.tree))
        self.assertTrue(result["ok"], result)
        self.assertEqual(3, result["modules"])
        self.assertEqual("0.9.0", result["version"])
        self.assertTrue(result["version_ok"])

    def test_a_changed_module_is_reported(self):
        modules = dict(self.tree)
        modules["beta.py"] = b"b = 3\n"
        result = compare(self.tree, modules)
        self.assertFalse(result["ok"])
        self.assertEqual(["beta.py"], result["differing"])

    def test_a_module_missing_from_the_wheel_is_reported(self):
        modules = dict(self.tree)
        del modules["beta.py"]
        result = compare(self.tree, modules)
        self.assertFalse(result["ok"])
        self.assertEqual(["beta.py"], result["unshipped"])

    def test_an_extra_module_is_reported(self):
        modules = dict(self.tree)
        modules["gamma.py"] = b"g = 3\n"
        result = compare(self.tree, modules)
        self.assertFalse(result["ok"])
        self.assertEqual(["gamma.py"], result["extra"])

    def test_a_version_mismatch_is_reported(self):
        result = compare(self.tree, dict(self.tree), version="0.9.1")
        self.assertFalse(result["ok"])
        self.assertFalse(result["version_ok"])
        self.assertEqual("0.9.1", result["version"])

    def test_the_summary_names_the_verdict(self):
        self.assertIn("matches the tag", package_sync.summary(compare(self.tree, dict(self.tree)), "v9"))
        modules = dict(self.tree)
        modules["beta.py"] = b"changed\n"
        text = package_sync.summary(compare(self.tree, modules), "v9")
        self.assertIn("DIFFERS beta.py", text)
        self.assertIn("does not match the tag", text)


class TreeAndWheelNameTests(TestCase):
    def test_the_tree_includes_nested_modules(self):
        modules = package_sync.tree_modules(ROOT)
        self.assertIn("chemistry.py", modules)
        self.assertIn("virology.py", modules)
        self.assertIn("tools/build_script.py", modules)
        self.assertEqual(modules["poly.py"],
                         (ROOT / "python-src" / "voidai" / "poly.py").read_bytes())

    def test_a_module_missing_from_the_wheel_is_reported(self):
        tree = package_sync.tree_modules(ROOT)
        shipped = {name: body for name, body in tree.items() if name != "chemistry.py"}
        result = compare(tree, shipped, version="0.7.16", init=tree["__init__.py"])
        self.assertIn("chemistry.py", result["unshipped"])
        self.assertFalse(result["ok"])

    def test_the_highest_wheel_wins(self):
        names = ["voidai-0.7.9-py3-none-any.whl", "voidai-0.10.0-py3-none-any.whl",
                 "voidai-0.7.16-py3-none-any.whl", "notes.txt"]
        self.assertEqual(package_sync.latest_wheel(names),
                         "voidai-0.10.0-py3-none-any.whl")

    def test_no_wheel_returns_an_empty_name(self):
        self.assertEqual(package_sync.latest_wheel(["notes.txt"]), "")
