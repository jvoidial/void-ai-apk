"""The secret scanner must know every token shape this project stores.

Token-shaped strings are built at run time so the test file itself stays clean.
"""

import importlib.util
from io import StringIO
from pathlib import Path
from unittest import TestCase
from contextlib import redirect_stdout

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("check_secrets", ROOT / "scripts" / "check_secrets.py")
check_secrets = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_secrets)

BODY = "a1B2" * 10  # 40 safe characters


class SecretsScanTests(TestCase):
    def test_provider_tokens_are_flagged(self):
        for value, rule in (
            ("hf_" + BODY, "huggingface-token"),
            ("gsk_" + BODY, "groq-token"),
            ("ghp_" + BODY, "github-token"),
            ("sk-" + BODY, "openai-token"),
            ("AKIA" + "A1B2C3D4E5F6G7H8", "aws-access-key"),
            ("sk-or-v1-" + BODY, "openrouter-key"),
            ("sk-oh-" + BODY, "openhands-key"),
            ("sbp_" + BODY, "supabase-pat"),
            ("cfat_" + BODY, "cloudflare-token"),
            ("cfk_" + BODY, "cloudflare-token"),
            ("cfut_" + BODY, "cloudflare-token"),
        ):
            findings = check_secrets.scan('key = "%s"' % value)
            # A line may match several rules; the expected one must be there.
            self.assertIn(rule, [name for _, name in findings], value[:4])

    def test_a_private_key_block_is_flagged(self):
        findings = check_secrets.scan("-----BEGIN " + "PRIVATE KEY-----")
        self.assertEqual(["private-key"], [name for _, name in findings])

    def test_public_client_identifiers_are_allowed(self):
        for value in ("voidai_" + BODY, "sb_publishable_" + BODY):
            self.assertEqual([], check_secrets.scan('key = "%s"' % value))

    def test_the_match_value_is_never_returned(self):
        findings = check_secrets.scan('key = "hf_%s"' % BODY)
        self.assertEqual([(1, "huggingface-token")], findings)

    def test_history_mode_reads_added_lines_only(self):
        diff = "\n".join((
            "@@commit " + "a" * 40,
            "diff --git a/app.js b/app.js",
            "--- a/app.js",
            "+++ b/app.js",
            "@@ -7,0 +8,2 @@",
            "+const key = \"hf_%s\";" % BODY,
            "+const label = \"harmless\";",
            "@@ -40,1 +42,0 @@",
            "-const old = \"gsk_%s\";" % BODY,
        ))
        self.assertEqual(
            [("a" * 40, "app.js", 8, "huggingface-token")],
            check_secrets.history_additions(diff),
        )

    def test_the_repository_is_clean(self):
        with redirect_stdout(StringIO()) as out:
            code = check_secrets.main()
        self.assertEqual(0, code, out.getvalue())
