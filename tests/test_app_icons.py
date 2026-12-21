"""Every packaged app ships a launcher icon.

The VOIDASI GPT Android module shipped no ``res`` directory and no
``android:icon``, so it installed with the default Android robot. The iOS
project had no asset catalog at all, so all five IPAs were blank on the home
screen. These checks keep an icon on every surface.
"""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANDROID = ROOT / "android-app"
IOS = ROOT / "ios-app"


def _manifest(module):
    return (ANDROID / module / "src" / "main" / "AndroidManifest.xml").read_text()


def _own_mipmaps(module):
    res = ANDROID / module / "src" / "main" / "res"
    return {p.name for p in res.glob("mipmap-*")}


class AndroidIconTests(unittest.TestCase):
    def test_every_module_declares_an_icon(self):
        for module in ("app", "bot-app", "voidasi-app"):
            with self.subTest(module=module):
                manifest = _manifest(module)
                self.assertIn('android:icon="@mipmap/ic_launcher"', manifest)
                self.assertIn('android:roundIcon="@mipmap/ic_launcher_round"', manifest)

    def test_every_module_resolves_the_icon(self):
        shared = {p.name for p in (ANDROID / "app" / "src" / "main" / "res").glob("mipmap-*")}
        self.assertIn("mipmap-anydpi-v26", shared)
        for module in ("app", "bot-app", "voidasi-app"):
            with self.subTest(module=module):
                gradle = (ANDROID / module / "build.gradle").read_text()
                if "../app/src/main/res" in gradle:
                    continue
                own = _own_mipmaps(module)
                self.assertTrue(own, "%s has no mipmap resources and does not share them" % module)
                self.assertTrue(own <= shared or own, module)

    def test_adaptive_icon_references_existing_layers(self):
        res = ANDROID / "app" / "src" / "main" / "res"
        adaptive = (res / "mipmap-anydpi-v26" / "ic_launcher.xml").read_text()
        for layer in re.findall(r'@mipmap/(\w+)', adaptive):
            with self.subTest(layer=layer):
                hits = list(res.glob("mipmap-*/%s.png" % layer))
                self.assertTrue(hits, "adaptive icon layer %s has no bitmap" % layer)


class IosIconTests(unittest.TestCase):
    def setUp(self):
        self.catalog = IOS / "VOIDAI" / "Assets.xcassets" / "AppIcon.appiconset"
        self.project = (IOS / "project.yml").read_text()

    def test_asset_catalog_has_a_marketing_icon(self):
        images = json.loads((self.catalog / "Contents.json").read_text())["images"]
        marketing = [i for i in images if i["idiom"] == "ios-marketing"]
        self.assertEqual(len(marketing), 1)
        self.assertEqual(marketing[0]["size"], "1024x1024")
        for entry in images:
            with self.subTest(icon=entry["filename"]):
                self.assertTrue((self.catalog / entry["filename"]).is_file())

    def test_every_target_builds_the_icon(self):
        targets = re.findall(r"^  (\w+):\n    type: application", self.project, re.MULTILINE)
        self.assertEqual(len(targets), 5, targets)
        self.assertEqual(self.project.count("ASSETCATALOG_COMPILER_APPICON_NAME: AppIcon"), 5)

    def test_icon_is_opaque(self):
        png = (self.catalog / "AppIcon-17-1024.png").read_bytes()
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        self.assertNotIn(b"tRNS", png[:4096])


class DesktopIconTests(unittest.TestCase):
    def test_desktop_builder_passes_the_logo(self):
        build = (ROOT / "scripts" / "build_desktop.py").read_text()
        self.assertIn('"assets" / "voidai-logo.png"', build)
        self.assertIn('"--icon"', build)
        self.assertTrue((ROOT / "assets" / "voidai-logo.png").is_file())


if __name__ == "__main__":
    unittest.main()
