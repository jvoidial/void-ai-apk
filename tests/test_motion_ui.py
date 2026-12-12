import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSET = os.path.join(ROOT, "android-app", "app", "src", "main", "assets", "index.html")


class MotionGraphicsTests(unittest.TestCase):
    def test_motion_lab_is_wired_into_the_shared_ui(self):
        with open(ASSET, encoding="utf-8") as handle:
            html = handle.read()
        for marker in (
            'data-va-tool="motion"',
            "#va-motion-modal",
            "window.voidaiOpenMotion",
            "'motion': 'voidaiOpenMotion'",
            "/motion",
            "prefers-reduced-motion",
            "voidasi-motion-",
            "symbolic, not a measurement",
            "AURORA",
            "ORBIT",
            "WAVE",
            "LATTICE",
        ):
            self.assertIn(marker, html)
        self.assertNotIn("voidai-nora-orb", html)

    def test_motion_lab_is_in_the_feature_manifest(self):
        from voidai import features

        names = {name for name, _detail in features.FEATURES}
        self.assertIn("Motion graphics lab", names)


class PremiumRouteUITests(unittest.TestCase):
    def test_shared_ui_exposes_the_opt_in_astra_route(self):
        with open(ASSET, encoding="utf-8") as handle:
            html = handle.read()
        for marker in (
            'data-va-tool="astra63"',
            "window.voidaiPremium",
            "premium: window.voidaiPremium === true || undefined",
            "reasoning_effort: window.voidaiPremium === true ? 'medium' : undefined",
            "openai/gpt-6.3-astra",
            "no weights, training data, hidden reasoning, or distillation rights",
        ):
            self.assertIn(marker, html)

    def test_premium_route_is_in_the_feature_manifest(self):
        from voidai import features

        names = {name for name, _detail in features.FEATURES}
        self.assertIn("GPT-6.3 Astra premium route", names)


if __name__ == "__main__":
    unittest.main()
