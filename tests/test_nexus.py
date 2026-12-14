import contextlib
import io
import json
import unittest

from voidai import commands, nexus


class NexusTests(unittest.TestCase):
    def test_audit_counts(self):
        data = nexus.audit()
        self.assertEqual(data["topics"], 60)
        self.assertEqual(data["connections"], 30)
        self.assertIn("magic and folklore", data["domains"])
        self.assertIn("bacteria", data["domains"])

    def test_magic_is_labelled(self):
        data = nexus.calculate("magic")
        names = [item["name"] for item in data["topics"]]
        self.assertIn("Alchemy", names)
        self.assertIn("Jinn folklore", names)
        statuses = {item["status"] for item in data["topics"]}
        self.assertTrue({"historical", "folklore"} & statuses)

    def test_bacteria_connections(self):
        data = nexus.calculate("bacteria", limit=8)
        names = [item["name"] for item in data["topics"]]
        self.assertIn("Gut microbiome", names)
        bridges = ["%s + %s" % (item["a"], item["b"]) for item in data["connections"]]
        self.assertIn("Antibiotics + Antibiotic resistance", bridges)

    def test_fusion_and_complexity(self):
        fusion = nexus.calculate("fusion")
        self.assertIn("Fusion power", [item["name"] for item in fusion["topics"]])
        complexity = nexus.calculate("P versus NP")
        self.assertIn("P versus NP", [item["name"] for item in complexity["topics"]])

    def test_context_for_chat(self):
        block = nexus.context("bacteria and antibiotics")
        self.assertIn("[CROSS-DOMAIN RESEARCH MATRIX]", block)
        self.assertIn("Antibiotics", block)
        self.assertIn("candidate questions", block)

    def test_cli_json(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(commands.cmd_nexus(["magic", "--json"]), 0)
        payload = json.loads(buffer.getvalue())
        self.assertIn("Alchemy", [item["name"] for item in payload["topics"]])
        self.assertIn("not discoveries", payload["boundary"])


if __name__ == "__main__":
    unittest.main()
