import re
import unittest
from pathlib import Path

from voidai import theme

ROOT = Path(__file__).resolve().parents[1]

CANVAS_AND_SVG_SURFACES = (
    "hf-spaces/voidasi-gpt/index.html",
    "hf-spaces/voidasi-system/app.js",
    "python-src/voidai/geometric.py",
)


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

    def test_no_surface_carries_a_hued_colour(self):
        allowed = {value.lstrip("#").upper() for value in theme.PALETTE.values()}
        for path in CANVAS_AND_SVG_SURFACES + tuple(
            sorted(spec["path"] for spec in theme.SURFACES.values())
        ):
            text = (ROOT / path).read_text(encoding="utf-8", errors="ignore")
            for found in re.findall(r"#([0-9a-fA-F]{6})\b", text):
                rgb = tuple(int(found[i:i + 2], 16) for i in (0, 2, 4))
                if max(rgb) - min(rgb) > 12:
                    self.assertIn(found.upper(), allowed, "%s carries #%s" % (path, found))
            for triple in re.findall(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", text):
                rgb = tuple(int(part) for part in triple)
                self.assertLessEqual(
                    max(rgb) - min(rgb), 12,
                    "%s draws rgb%s, which is not neutral" % (path, rgb),
                )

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
