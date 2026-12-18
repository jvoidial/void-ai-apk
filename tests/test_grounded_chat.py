"""Grounded chat must inject retrieved context and tolerate its absence."""

import argparse
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import cli  # noqa: E402


class GroundingTests(unittest.TestCase):
    def test_flag_off_leaves_the_prompt_untouched(self):
        args = argparse.Namespace(ground=False)
        self.assertEqual(cli._apply_grounding(args, "What is the golden ratio?"),
                         "What is the golden ratio?")

    def test_missing_flag_is_tolerated(self):
        self.assertEqual(cli._apply_grounding(argparse.Namespace(), "hello"), "hello")

    def test_empty_prompt_is_not_grounded(self):
        self.assertEqual(cli._apply_grounding(argparse.Namespace(ground=True), ""), "")

    def test_flag_on_prepends_retrieved_context(self):
        out = cli._apply_grounding(argparse.Namespace(ground=True), "golden ratio")
        self.assertIn(cli.GROUNDING_INSTRUCTION, out)
        self.assertIn("Context:", out)
        self.assertIn("Question: golden ratio", out)
        self.assertIn("Golden ratio", out)

    def test_unknown_query_still_carries_the_refusal_instruction(self):
        out = cli._apply_grounding(argparse.Namespace(ground=True), "zzzqqq xyzzyplugh")
        self.assertIn(cli.GROUNDING_INSTRUCTION, out)
        self.assertIn("Question: zzzqqq xyzzyplugh", out)

    def test_parser_exposes_the_ground_flag(self):
        args = cli._build_parser().parse_args(["--ground", "hi"])
        self.assertTrue(args.ground)
        self.assertFalse(cli._build_parser().parse_args(["hi"]).ground)


if __name__ == "__main__":
    unittest.main()
