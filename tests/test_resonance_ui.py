import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSET = os.path.join(ROOT, "android-app", "app", "src", "main", "assets", "index.html")


class ResonanceEngineUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(ASSET, encoding="utf-8") as handle:
            cls.html = handle.read()

    def test_toolbar_panel_and_commands_are_wired(self):
        for marker in (
            'data-va-tool="resonance"',
            'data-va-action="resonance"',
            "RESONANCE ENGINE",
            "voidai_resonance_v1",
            "window.voidaiOpenResonance = open;",
            "window.voidaiResonanceCalibrate = calibrate;",
            "'resonance': 'voidaiOpenResonance'",
            "'resonate': 'voidaiOpenResonance'",
            "'frequency': 'voidaiOpenResonance'",
        ):
            self.assertIn(marker, self.html)

    def test_engine_is_local_and_calibrated(self):
        for marker in (
            "SYMBOLIC FREQUENCY",
            "NOT Hz",
            "veil: 0.58",
            "energy: 0.34",
            "decay: 0.82",
            "narrative: 16",
            "81 configs / 27 pass",
            "narrative bound predicts retention",
        ):
            self.assertIn(marker, self.html)

    def test_engine_keeps_the_boundary(self):
        self.assertIn("not a physical frequency in Hz", self.html)
        self.assertIn("not consciousness", self.html)
        self.assertIn("not sentience", self.html)
        self.assertIn("not superintelligence", self.html)
        self.assertIn("sends nothing to the Worker or Supabase", self.html)
