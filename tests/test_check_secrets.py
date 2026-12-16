"""Tests for credential-shaped string rules."""

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "check_secrets", ROOT / "scripts" / "check_secrets.py"
)
CHECK = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = CHECK
SPEC.loader.exec_module(CHECK)


class SecretRuleTests(unittest.TestCase):
    def test_provider_token_shapes(self):
        samples = {
            "groq-token": "gsk_" + "a" * 30,
            "supabase-pat": "sbp_" + "a" * 40,
            "cloudflare-token": "cfk_" + "a" * 30,
            "cloudflare-token": "cfut_" + "a" * 30,
            "huggingface-token": "hf_" + "a" * 30,
            "npm-token": "npm_" + "a" * 30,
            "pypi-token": "pypi-" + "a" * 30,
            "google-oauth-secret": "GOCSPX-" + "a" * 20,
        }
        for rule, sample in samples.items():
            with self.subTest(rule=rule):
                self.assertTrue(CHECK.RULES[rule].search(sample))

    def test_publishable_keys_are_allowed(self):
        self.assertFalse(CHECK.RULES["secret-assignment"].search(
            'SUPABASE_ANON_KEY = "sb_publishable_abcdefghijklmnopqrstuvwxyz"'
        ))
        self.assertFalse(CHECK.RULES["secret-assignment"].search(
            'WORKER_KEY = "voidai_abcdefghijklmnopqrstuvwxyz"'
        ))


if __name__ == "__main__":
    unittest.main()
