import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class MobilePermissionTests(unittest.TestCase):
    def read(self, name):
        return (ROOT / name).read_text(encoding="utf-8")

    def test_android_apps_keep_minimal_permissions(self):
        for name in (
            "android-app/app/src/main/AndroidManifest.xml",
            "android-app/bot-app/src/main/AndroidManifest.xml",
        ):
            with self.subTest(name=name):
                text = self.read(name)
                self.assertNotIn('android.permission.CAMERA', text)
                self.assertIn('android.permission.RECORD_AUDIO', text)
                self.assertIn('android.hardware.microphone', text)

    def test_android_apps_disable_backup(self):
        for name in (
            "android-app/app/src/main/AndroidManifest.xml",
            "android-app/bot-app/src/main/AndroidManifest.xml",
        ):
            with self.subTest(name=name):
                self.assertIn('android:allowBackup="false"', self.read(name))

    def test_ios_has_gallery_and_voice_usage_descriptions(self):
        text = self.read("ios-app/VOIDAI/Info.plist")
        for marker in (
            "NSMicrophoneUsageDescription",
            "NSSpeechRecognitionUsageDescription",
            "NSPhotoLibraryUsageDescription",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, text)
        self.assertNotIn("NSCameraUsageDescription", text)

    def test_android_camera_falls_back_to_the_file_picker(self):
        text = self.read("android-app/app/src/main/java/com/voidai/app/MainActivity.kt")
        self.assertIn("PermissionRequest.RESOURCE_VIDEO_CAPTURE", text)
        self.assertIn("request.deny()", text)
        self.assertIn("onShowFileChooser", text)

    def test_compliance_documents_local_network_exception(self):
        text = self.read("docs/COMPLIANCE.md")
        self.assertIn("Restrict Android cleartext traffic", text)
        self.assertIn("iOS arbitrary WebView loads", text)


if __name__ == "__main__":
    unittest.main()
