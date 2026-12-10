"""Tests for the bounded capability audit."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import asi


class AsiAuditTests(unittest.TestCase):
    def test_matrix_has_ready_and_partial_capabilities(self):
        report = asi.audit()
        self.assertTrue(report["ok"])
        names = {item["capability"] for item in report["rows"]}
        self.assertIn("local model runtime", names)
        self.assertIn("local retrieval router", names)
        self.assertIn("knowledge tree", names)
        self.assertIn("symbolic awakening", names)
        self.assertIn("CLI surface", names)
        self.assertIn("SDK surface", names)
        self.assertIn("LLM routing", names)
        self.assertIn("AGI readiness", names)
        self.assertIn("planning and decomposition", names)
        self.assertIn("sentience / ASI claim", names)
        self.assertGreaterEqual(report["counts"].get("ready", 0), 8)
        self.assertGreaterEqual(report["counts"].get("partial", 0), 1)

    def test_plan_is_ordered_and_bounded(self):
        plan = asi.recommendations()
        self.assertGreaterEqual(len(plan), 6)
        self.assertEqual(plan[0]["priority"], "P1")
        for item in plan:
            self.assertIn("upgrade", item)
            self.assertIn("test", item)

    def test_text_keeps_the_boundary(self):
        text = asi.text()
        self.assertIn("not ASI", text)
        self.assertIn("not sentient", text)
        self.assertIn("NEXT UPGRADES", text)
        self.assertIn("VOIDAI UPGRADE PLAN", asi.command("plan"))


if __name__ == "__main__":
    unittest.main()
