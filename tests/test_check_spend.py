"""The spend report must read OpenRouter's usage without guessing."""

import importlib.util
import io
import json
import os
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("check_spend", ROOT / "scripts" / "check_spend.py")
check_spend = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_spend)

CREDITS = {"data": {"total_credits": 10.0, "total_usage": 3.5}}
KEY = {"data": {"label": "worker", "usage": 3.5, "limit": 8.0,
                "limit_remaining": 4.5, "is_free_tier": False}}


class SpendTests(TestCase):
    def fake_get(self, url):
        return CREDITS if url == check_spend.CREDITS else KEY

    def test_the_report_reads_both_endpoints(self):
        with patch.object(check_spend, "get", side_effect=self.fake_get):
            data = check_spend.report()
        self.assertEqual(10.0, data["total_credits"])
        self.assertEqual(3.5, data["total_usage"])
        self.assertEqual(6.5, data["remaining"])
        self.assertEqual(8.0, data["key_limit"])
        self.assertEqual(4.5, data["key_remaining"])

    def test_a_key_without_a_limit_is_named(self):
        with patch.object(check_spend, "get", side_effect=lambda url: (
                CREDITS if url == check_spend.CREDITS
                else {"data": {"label": "worker", "usage": 1.0, "limit": None}})):
            text = check_spend.summary(check_spend.report())
        self.assertIn("has no spend limit", text)
        self.assertIn("OPENROUTER SPEND", text)

    def test_the_gate_fails_below_the_floor(self):
        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "test"}), \
                patch.object(check_spend, "get", side_effect=self.fake_get), \
                patch("sys.stdout", new=io.StringIO()):
            self.assertEqual(1, check_spend.main(["--min-credits", "7"]))
            self.assertEqual(0, check_spend.main(["--min-credits", "6"]))

    def test_a_missing_key_is_not_a_failure_of_the_report(self):
        with patch.dict(os.environ, {"OPENROUTER_API_KEY": ""}), \
                patch("sys.stdout", new=io.StringIO()) as out:
            self.assertEqual(2, check_spend.main([]))
        self.assertIn("not set", out.getvalue())

    def test_json_output_is_machine_readable(self):
        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "test"}), \
                patch.object(check_spend, "get", side_effect=self.fake_get), \
                patch("sys.stdout", new=io.StringIO()) as out:
            check_spend.main(["--json"])
        self.assertEqual(6.5, json.loads(out.getvalue())["remaining"])
