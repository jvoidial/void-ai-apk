"""Mythic synthesis tests: bounded layers, privacy, and no omniscience claim."""

import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import chat, cli, features, phb, synthesis
from voidai.sdk import VoidAIClient


class SynthesisTests(unittest.TestCase):
    def test_report_has_five_layers_and_is_not_omniscient(self):
        data = synthesis.report("magic geometry and Leonardo da Vinci at 28 Claughton Road Walshaw Bury BL8 3BS", user="synthesis-test")
        self.assertTrue(data["ok"])
        self.assertEqual(data["truth"], "mixed")
        self.assertFalse(data["omniscience"])
        self.assertEqual(set(data["layers"]), {"index", "calculation", "forecast", "mythic", "gap"})
        self.assertTrue(data["private_address"])
        self.assertGreaterEqual(len(data["layers"]["index"]["matches"]), 1)
        self.assertGreaterEqual(len(data["layers"]["mythic"]["figures"]), 1)
        gap = " ".join(data["layers"]["gap"]["not_calculable"]).lower()
        self.assertIn("private-address", gap)
        self.assertIn("past-viewing", gap)

    def test_chronovisor_is_symbolic_not_past_viewing(self):
        data = synthesis.report("show me the past with a chronovisor", user="synthesis-test")
        self.assertTrue(data["ok"])
        self.assertIn("past", " ".join(data["layers"]["gap"]["not_calculable"]).lower())
        self.assertIn("fiction", data["layers"]["mythic"]["label"].lower())

    def test_text_includes_every_layer(self):
        text = synthesis.text(synthesis.report("Da Vinci technology today", user="synthesis-test"))
        for layer in ("[INDEX]", "[CALCULATION]", "[FORECAST]", "[MYTHIC]", "[GAP]"):
            self.assertIn(layer, text)
        self.assertIn("not omniscience", text.lower())

    def test_modes_and_feature_manifest_include_mythic(self):
        self.assertIn("mythic", phb.MODES)
        self.assertEqual(phb.normalize_mode("synthesis"), "mythic")
        self.assertEqual(phb.normalize_mode("myth"), "mythic")
        self.assertTrue(any("Mythic synthesis" in name for name, _ in features.FEATURES))

    def test_chat_mythic_is_deterministic_and_needs_no_provider(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = os.environ.get("VOIDAI_HOME")
            os.environ["VOIDAI_HOME"] = tmp
            try:
                reply = chat.answer(user_text="magic geometry and folklore", mode="mythic", user_id="synthesis-test")
            finally:
                if old is None:
                    os.environ.pop("VOIDAI_HOME", None)
                else:
                    os.environ["VOIDAI_HOME"] = old
        self.assertIn("VOIDAI SYNTHESIS", reply)
        self.assertIn("[GAP]", reply)

    def test_sdk_synthesis_resource(self):
        client = VoidAIClient(base_url="https://example.com", protocol="openai")
        data = client.synthesis.report("Da Vinci technology")
        self.assertTrue(data["ok"])
        self.assertIn("[MYTHIC]", client.synthesis.text("Da Vinci technology"))

    def test_cli_synthesis_runs(self):
        output = StringIO()
        with redirect_stdout(output):
            code = cli.main(["synthesis", "--user", "synthesis-test", "geometry and folklore"])
        self.assertEqual(code, 0)
        self.assertIn("VOIDAI SYNTHESIS", output.getvalue())
        self.assertIn("[MYTHIC]", output.getvalue())


if __name__ == "__main__":
    unittest.main()
