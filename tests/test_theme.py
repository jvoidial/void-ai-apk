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
        tokens = [value.lstrip("#").upper() for value in theme.PALETTE.values()]
        allowed_hex = set(tokens)
        allowed_rgb = {
            tuple(int(value[i:i + 2], 16) for i in (0, 2, 4)) for value in tokens
        }
        for path in CANVAS_AND_SVG_SURFACES + tuple(
            sorted(spec["path"] for spec in theme.SURFACES.values())
        ):
            text = (ROOT / path).read_text(encoding="utf-8", errors="ignore")
            for line in text.splitlines():
                if len(line) > 5000:      # vendored three.js bundle keeps its own palette
                    continue
                for found in re.findall(
                    r"(?<![&\w])#([0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{4}|[0-9a-fA-F]{3})"
                    r"(?![0-9a-zA-Z_-])",
                    line,
                ):
                    digits = found if len(found) in (6, 8) else "".join(
                        digit * 2 for digit in found
                    )
                    rgb = tuple(int(digits[i:i + 2], 16) for i in (0, 2, 4))
                    if found.upper() not in allowed_hex:
                        self.assertEqual(len(set(rgb)), 1, "%s carries #%s" % (path, found))
                for triple in re.findall(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", line):
                    rgb = tuple(int(part) for part in triple)
                    if rgb in allowed_rgb:
                        continue
                    self.assertEqual(len(set(rgb)), 1, "%s draws rgb%s" % (path, rgb))
                for numeric in re.findall(r"0x([0-9a-fA-F]{6})\b", line):
                    rgb = tuple(int(numeric[i:i + 2], 16) for i in (0, 2, 4))
                    if numeric.upper() not in allowed_hex:
                        self.assertEqual(len(set(rgb)), 1,
                                         "%s sets 0x%s on a WebGL material" % (path, numeric))

    def test_webgl_hues_are_neutralised(self):
        text = (ROOT / theme.SURFACES["mobile"]["path"]).read_text(encoding="utf-8")
        calls = [
            call for line in text.splitlines() if len(line) <= 5000
            for call in re.findall(r"setHSL\(([^)]*)\)", line)
        ]
        self.assertTrue(calls, "no setHSL calls found")
        for call in calls:
            parts = [part.strip() for part in call.split(",")]
            self.assertEqual(parts[1], "0", "setHSL keeps saturation: %s" % call)

    def test_error_states_use_the_error_token(self):
        text = (ROOT / theme.SURFACES["mobile"]["path"]).read_text(encoding="utf-8")
        for selector in (
            "#img-status.error", "#protein-status.error", ".bo-status.error",
            ".bo-badge.error", ".bo-btn.danger", ".qm-btn.danger",
            ".td-status.error", ".td-btn.danger", ".va-res-cal.fail",
        ):
            start = text.index(selector)
            rule = text[start:text.index("}", start)]
            self.assertIn("var(--void-error)", rule,
                          "%s lost the error colour: %s" % (selector, rule))

    def test_positive_and_negative_deltas_stay_distinct(self):
        text = (ROOT / theme.SURFACES["mobile"]["path"]).read_text(encoding="utf-8")
        up = text[text.index("'.td-chg.up{"):][:60]
        down = text[text.index("'.td-chg.down{"):][:60]
        self.assertNotEqual(up, down.replace("down", "up"))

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
