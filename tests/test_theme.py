import re
import unittest
from pathlib import Path

from voidai import theme

ROOT = Path(__file__).resolve().parents[1]


class PaletteTest(unittest.TestCase):
    def test_tokens_are_hex(self):
        self.assertEqual(len(theme.PALETTE), 9)
        for name, value in theme.PALETTE.items():
            self.assertRegex(value, r"^#[0-9A-F]{6}$", name)

    def test_palette_is_monochrome_plus_one_error(self):
        for name, value in theme.PALETTE.items():
            r, g, b = (int(value[i:i + 2], 16) for i in (1, 3, 5))
            spread = max(r, g, b) - min(r, g, b)
            if name == "error":
                self.assertGreater(r, g, "the error token is the only warm colour")
                continue
            self.assertLessEqual(spread, 16, "%s is not neutral" % name)

    def test_wordmark_names_the_year(self):
        self.assertIn("2027", theme.WORDMARK)

    def test_css_block_carries_the_tokens(self):
        block = theme.css_variables()
        for value in theme.PALETTE.values():
            self.assertIn(value, block)
        self.assertTrue(block.startswith(":root {"))

    def test_silver_gradient_uses_three_tones(self):
        gradient = theme.silver_gradient()
        self.assertIn(theme.PALETTE["glow"], gradient)
        self.assertIn(theme.PALETTE["silver"], gradient)
        self.assertIn(theme.PALETTE["silver_lo"], gradient)


class SurfaceCalibrationTest(unittest.TestCase):
    def test_every_surface_exists(self):
        for name, spec in theme.SURFACES.items():
            self.assertTrue((ROOT / spec["path"]).is_file(), name)

    def test_every_surface_carries_its_tokens(self):
        for name, spec in theme.SURFACES.items():
            text = (ROOT / spec["path"]).read_text(encoding="utf-8").upper()
            for token in spec["tokens"]:
                value = theme.PALETTE[token].upper()
                self.assertIn(value, text, "%s is missing %s" % (name, token))

    def test_mobile_ui_offers_copy_edit_and_paste(self):
        text = (ROOT / theme.SURFACES["mobile"]["path"]).read_text(encoding="utf-8")
        for hook in ("voidaiCopy(", "voidaiEditMsg(", "voidaiPaste(", "voidaiCopyCode("):
            self.assertIn(hook, text)

    def test_desktop_offers_copy_edit_and_paste(self):
        text = (ROOT / theme.SURFACES["desktop"]["path"]).read_text(encoding="utf-8")
        for hook in ("copy_last_reply", "edit_last_prompt", "paste_clipboard"):
            self.assertIn(hook, text)

    def test_mobile_ui_has_no_leftover_teal_or_violet(self):
        text = (ROOT / theme.SURFACES["mobile"]["path"]).read_text(encoding="utf-8")
        head = text.split("</style>", 1)[0]
        leftovers = re.findall(r"#(?:222244|56e0c0|8fb4ff|c4a7ff|9d7bff|e4572e)", head, re.I)
        self.assertEqual(leftovers, [])

    def test_mobile_chrome_has_no_blue_or_teal(self):
        text = (ROOT / theme.SURFACES["mobile"]["path"]).read_text(encoding="utf-8")
        head = text.split("</style>", 1)[0]
        for hue in ("#0f6f9f", "#7fd4ff", "#2f6f9f", "#67e8e8", "#7cbfd8", "#89c8dc",
                    "#9fc8f2", "#35506b", "#1c4752", "#3f6874"):
            self.assertNotIn(hue, head.lower())

    def test_consent_gate_matches_the_palette(self):
        text = (ROOT / theme.SURFACES["mobile"]["path"]).read_text(encoding="utf-8")
        gate = text[text.index("var overlay = document.createElement"):]
        gate = gate[:gate.index("document.body.appendChild(overlay)")]
        for hue in ("#0f6f9f", "#7fd4ff", "#2a3b55", "#33445e", "#0b1018"):
            self.assertNotIn(hue, gate.lower())
        for token in ("silver", "silver_hi", "silver_lo"):
            self.assertIn(theme.PALETTE[token].lower(), gate.lower(), token)

    def test_terminal_accent_is_not_cyan(self):
        text = (ROOT / theme.SURFACES["terminal"]["path"]).read_text(encoding="utf-8")
        self.assertNotIn('self._wrap("36"', text)
        self.assertIn('self._wrap("97"', text)


if __name__ == "__main__":
    unittest.main()
