"""The client key check must tell a registered key from one the project rejects."""

import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load():
    spec = importlib.util.spec_from_file_location(
        "check_supabase_key", ROOT / "scripts" / "check_supabase_key.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load()


class VerdictTests(unittest.TestCase):
    def test_an_unregistered_key_is_a_failure(self):
        ok, message = check.verdict(401, '{"message":"Unregistered API key"}')
        self.assertFalse(ok)
        self.assertIn("Unregistered API key", message)

    def test_a_registered_key_is_accepted(self):
        ok, _ = check.verdict(200, "")
        self.assertTrue(ok)

    def test_a_key_the_project_knows_is_not_blamed_for_a_secret_only_route(self):
        ok, message = check.verdict(401, '{"message":"Secret API key required"}')
        self.assertTrue(ok)
        self.assertIn("knows this key", message)

    def test_an_unrelated_error_is_still_a_failure(self):
        ok, _ = check.verdict(404, "not found")
        self.assertFalse(ok)

    def test_silence_is_not_approval(self):
        ok, message = check.verdict(0, "timed out")
        self.assertFalse(ok)
        self.assertIn("did not answer", message)


class ExitCodeTests(unittest.TestCase):
    def run_script(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "check_supabase_key.py"), *args],
            capture_output=True, text=True, timeout=60,
        )

    def test_an_unreachable_project_exits_two(self):
        result = self.run_script("--url", "http://127.0.0.1:9", "--key", "k")
        self.assertEqual(2, result.returncode)

    def test_the_report_names_the_project(self):
        result = self.run_script("--url", "http://127.0.0.1:9", "--key", "k", "--json")
        self.assertIn("http://127.0.0.1:9", result.stdout)


class WorkflowWiringTests(unittest.TestCase):
    def test_the_debug_build_warns_and_the_release_is_strict(self):
        build = (ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
        release = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        self.assertIn("check_supabase_key.py", build)
        self.assertIn("::warning::", build)
        self.assertIn("check_supabase_key.py --strict", release)

    def test_nothing_passes_the_unused_provider_keys_to_gradle(self):
        build = (ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
        self.assertNotIn("OPENAI_API_KEY", build)
        self.assertNotIn("OPENROUTER_API_KEY", build)


if __name__ == "__main__":
    unittest.main()
