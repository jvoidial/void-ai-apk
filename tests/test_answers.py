import contextlib
import io
import json
import unittest

from voidai import answers, commands


class AnswerAtlasTests(unittest.TestCase):
    def test_coverage_is_bounded(self):
        data = answers.coverage()
        self.assertGreaterEqual(data["domains"], 20)
        self.assertGreaterEqual(data["failure_modes"], 20)
        self.assertGreaterEqual(data["historical_failures"], 10)
        self.assertGreaterEqual(data["ai_failures"], 10)
        self.assertIn("not all knowledge on Earth", data["boundary"])

    def test_replication_crisis_is_compared(self):
        data = answers.answer_map("replication crisis")
        names = [item["name"] for item in data["failure_modes"]]
        self.assertIn("Replication crisis", names)
        self.assertIn("Replication crisis", data["comparison"]["failed"])
        self.assertTrue(data["comparison"]["what_would_change"])

    def test_ai_failure_ledger(self):
        data = answers.answer_map("hallucinated citations")
        cases = [item["case"] for item in data["ai_failures"]]
        self.assertIn("Hallucinated citations", cases)
        self.assertIn("verification", data["ai_failures"][0]["lesson"].lower())

    def test_life_query_connects_domains_and_open_questions(self):
        data = answers.answer_map("life")
        self.assertTrue(data["domains"])
        titles = " ".join(item["title"] for item in data["open_questions"]).lower()
        self.assertTrue("origin" in titles or "life" in titles)
        self.assertIn("not a record of all knowledge", data["boundary"])

    def test_cold_fusion_is_a_documented_failure(self):
        data = answers.answer_map("cold fusion")
        cases = [item["case"] for item in data["historical_failures"]]
        self.assertIn("Cold fusion", cases)

    def test_cli_coverage_and_query(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(commands.cmd_answers(["coverage", "--json"]), 0)
        coverage = json.loads(buffer.getvalue())
        self.assertGreaterEqual(coverage["domains"], 20)

        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(commands.cmd_answers(["replication", "crisis", "--json"]), 0)
        payload = json.loads(buffer.getvalue())
        self.assertIn("Replication crisis", [item["name"] for item in payload["failure_modes"]])


if __name__ == "__main__":
    unittest.main()
