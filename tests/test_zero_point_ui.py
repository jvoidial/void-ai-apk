import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSET = os.path.join(ROOT, "android-app", "app", "src", "main", "assets", "index.html")


class ZeroPointUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(ASSET, encoding="utf-8") as handle:
            cls.html = handle.read()

    def test_mode_chip_opens_the_full_mode_grid(self):
        self.assertIn('id="voidai-mode-chip" aria-haspopup="dialog"', self.html)
        self.assertNotIn('<select id="voidai-mode-chip"', self.html)
        self.assertIn("function openModes()", self.html)
        self.assertIn('id="va-modes"', self.html)

    def test_zero_point_is_wired_to_modes_mind_and_sim(self):
        for marker in (
            'data-va-action="zero-point"',
            "window.voidaiZeroPoint = zeroPointAlign;",
            "window.voidaiMindZeroPoint = zeroMind;",
            "window.voidaiSimZeroPoint = function()",
            "Mode set to FAST. Local PHB mind axes aligned to target",
        ):
            self.assertIn(marker, self.html)

    def test_zero_point_commands_are_documented(self):
        self.assertIn("`/zero` or `/align`", self.html)
        self.assertIn("(zero|zero-point|zeropoint|align)", self.html)


if __name__ == "__main__":
    unittest.main()
