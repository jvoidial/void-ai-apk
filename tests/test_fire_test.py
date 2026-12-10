import importlib.util
import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("voidai_fire_test", ROOT / "scripts/fire_test.py")
fire_test = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fire_test)


class FireTestRedactionTests(unittest.TestCase):
    def test_record_redacts_gate_key_and_provider_tokens(self):
        test = fire_test.FireTest("https://example.invalid", "gate-secret-12345", 1)
        token = "ghp_" + "a" * 30
        output = io.StringIO()
        with redirect_stdout(output):
            test.record("probe", "FAIL", 0.1, f"X-VOID-KEY: gate-secret-12345 {token}")
        rendered = output.getvalue()
        self.assertNotIn("gate-secret-12345", rendered)
        self.assertNotIn(token, rendered)
        self.assertIn("[redacted", rendered)

    def test_remote_plain_http_base_is_refused(self):
        with self.assertRaises(SystemExit):
            fire_test.FireTest("http://example.com", "gate-secret-12345", 1)

    def test_detail_redacts_url_userinfo(self):
        test = fire_test.FireTest("https://example.invalid", "gate-secret-12345", 1)
        rendered = test.detail("https://user:password@example.com/path")
        self.assertNotIn("password", rendered)
        self.assertIn("[redacted]", rendered)


if __name__ == "__main__":
    unittest.main()
