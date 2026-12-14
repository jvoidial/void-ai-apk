import json
import unittest
from contextlib import redirect_stdout
from io import StringIO

from voidai import symbolic
from voidai.cli import main


class SymbolicTests(unittest.TestCase):
    def test_catalog(self):
        report = symbolic.describe()
        self.assertEqual(report["protocol"], "voidai-symbolic")
        self.assertGreaterEqual(len(report["commands"]), 8)

    def test_vortex_deterministic(self):
        first = symbolic.execute("VORTEX", {"seed": "voidai"})
        second = symbolic.execute("VORTEX", {"seed": "voidai"})
        self.assertTrue(first["ok"])
        self.assertEqual(first["sequence"], second["sequence"])

    def test_boundary(self):
        result = symbolic.execute("CLASSIFY", {"text": "quantum healing"})
        self.assertEqual(result["label"], "not science")

    def test_cli_describe(self):
        output = StringIO()
        with redirect_stdout(output):
            code = main(["symbolic", "describe", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["protocol"], "voidai-symbolic")

    def test_bot_command(self):
        text = symbolic.command("vortex", user="test")
        self.assertIn("PHB God-Code Vortex", text)
        self.assertIn("symbolic", text.lower())


if __name__ == "__main__":
    unittest.main()
