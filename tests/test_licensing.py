"""License, notice, and GrapheneOS compatibility checks."""

import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(relative):
    with open(os.path.join(ROOT, relative), encoding="utf-8") as handle:
        return handle.read()


class LicenseTests(unittest.TestCase):
    def test_project_is_mit(self):
        licence = read("LICENSE")
        self.assertIn("MIT License", licence)
        self.assertIn("Permission is hereby granted, free of charge", licence)
        self.assertIn("Copyright (c) 2027 VOIDASI", licence)
        self.assertIn("MIT", read("LICENSING.md"))
        self.assertIn("MIT", read("README.md"))

    def test_gpl3_text_ships_for_the_lgpl_desktop_components(self):
        self.assertIn("Version 3, 29 June 2007", read("LICENSE-GPL-3.0.txt"))
        self.assertIn("LICENSE-GPL-3.0.txt", read("LICENSING.md"))

    def test_third_party_notices_cover_shipped_components(self):
        notices = read("THIRD_PARTY_NOTICES.md")
        for name in (
            "AndroidX",
            "Material Components",
            "Ktor",
            "Supabase Kotlin",
            "Three.js",
            "desugar_jdk_libs",
            "Apache-2.0",
            "MIT",
        ):
            self.assertIn(name, notices)
        self.assertIn("Apache-2.0", notices)
        self.assertIn("LGPL-3.0", notices)

    def test_three_js_notice_survives_in_web_ui(self):
        html = read("android-app/app/src/main/assets/index.html")
        self.assertIn("Copyright 2010-2023 Three.js Authors", html)
        self.assertIn("SPDX-License-Identifier: MIT", html)

    def test_android_assets_ship_license_texts(self):
        for name in ("LICENSE", "LICENSE-GPL-3.0.txt", "LICENSING.md", "THIRD_PARTY_NOTICES.md"):
            self.assertTrue(
                os.path.isfile(os.path.join(ROOT, "android-app/app/src/main/assets/licenses", name)),
                name,
            )

    def test_ios_project_bundles_license_texts(self):
        project = read("ios-app/project.yml")
        for name in ("LICENSE", "LICENSE-GPL-3.0.txt", "LICENSING.md", "THIRD_PARTY_NOTICES.md"):
            self.assertIn("../" + name, project)

    def test_cli_metadata_declares_license(self):
        project = read("pyproject.toml")
        self.assertIn('license = "MIT"', project)
        self.assertIn('license-files = ["LICENSE", "LICENSE-GPL-3.0.txt", "LICENSING.md"]', project)


class GrapheneOSTests(unittest.TestCase):
    def test_no_google_play_services_or_firebase(self):
        source = "\n".join(
            read(path)
            for path in (
                "android-app/app/build.gradle",
                "android-app/app/src/main/AndroidManifest.xml",
                "android-app/app/src/main/java/com/voidai/app/MainActivity.kt",
            )
        )
        for needle in (
            "com.google.android.gms",
            "play-services",
            "firebase",
            "safetynet",
            "integrity",
        ):
            self.assertNotIn(needle, source.lower())

    def test_camera_permission_is_not_requested(self):
        manifest = read("android-app/app/src/main/AndroidManifest.xml")
        permissions = set(re.findall(r'android:name="([^"]+)"', manifest))
        self.assertNotIn("android.permission.CAMERA", permissions)
        self.assertIn("android.permission.INTERNET", permissions)
        self.assertIn("android.permission.RECORD_AUDIO", permissions)

    def test_grapheneos_guide_exists(self):
        guide = read("docs/GRAPHENEOS.md")
        self.assertIn("Google Play Services", guide)
        self.assertIn("adb install", guide)
        self.assertIn("speech-recognition", guide)
