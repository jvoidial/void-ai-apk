import contextlib
import io
import json
import unittest

from voidai import commands, quest


class QuestTests(unittest.TestCase):
    def test_audit_counts(self):
        data = quest.audit()
        self.assertEqual(data["life_questions"], 12)
        self.assertEqual(data["millennium_problems"], 7)
        self.assertEqual(data["millennium_unsolved"], 6)
        self.assertEqual(data["millennium_solved"], 1)
        self.assertIn("P versus NP", data["unsolved_names"])

    def test_life_lookup(self):
        data = quest.lookup("meaning")
        self.assertIn("Meaning and purpose", [item["name"] for item in data["life"]])

    def test_prize_lookup(self):
        data = quest.lookup("Riemann")
        self.assertIn("Riemann hypothesis", [item["name"] for item in data["prizes"]])
        self.assertEqual(data["prizes"][0]["status"], "open")

    def test_plan_is_not_a_proof(self):
        data = quest.plan("P versus NP")
        self.assertIn("council", data)
        self.assertEqual(len(data["council"]["roles"]), 6)
        self.assertIn("not a proof", data["boundary"])
        self.assertIn("P versus NP", [item["name"] for item in data["prizes"]])

    def test_context_for_chat(self):
        block = quest.context("what is the Riemann hypothesis")
        self.assertIn("[QUEST PLANNER]", block)
        self.assertIn("Riemann hypothesis", block)
        self.assertIn("not proofs", block.lower())

    def test_cli_audit_and_plan_json(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(commands.cmd_quest(["audit", "--json"]), 0)
        audit = json.loads(buffer.getvalue())
        self.assertEqual(audit["millennium_unsolved"], 6)

        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(commands.cmd_quest(["Riemann", "--plan", "--json"]), 0)
        payload = json.loads(buffer.getvalue())
        self.assertEqual(payload["prizes"][0]["name"], "Riemann hypothesis")
        self.assertIn("council", payload)


if __name__ == "__main__":
    unittest.main()
