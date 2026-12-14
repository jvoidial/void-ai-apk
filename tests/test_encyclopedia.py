import contextlib
import io
import json
import unittest

from voidai import commands, encyclopedia


class EncyclopediaTests(unittest.TestCase):
    def test_lookup_joins_sections(self):
        data = encyclopedia.lookup("diabetes")
        self.assertIn("Diabetes", [item["name"] for item in data["medical"]])
        self.assertIn("failure_modes", data)
        self.assertIn("connections", data)
        self.assertIn("not all knowledge", data["boundary"])

    def test_text_has_boundary(self):
        data = encyclopedia.lookup("cancer")
        rendered = encyclopedia.text(data)
        self.assertIn("VOIDAI ANSWER ATLAS", rendered)
        self.assertIn("Medical reference", rendered)
        self.assertIn("not all knowledge", rendered.lower())

    def test_cli_json(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(commands.cmd_encyclopedia(["diabetes", "--json"]), 0)
        payload = json.loads(buffer.getvalue())
        self.assertEqual(payload["query"], "diabetes")
        self.assertTrue(payload["medical"])

    def test_cli_requires_query(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(commands.cmd_encyclopedia([]), 2)


if __name__ == "__main__":
    unittest.main()
