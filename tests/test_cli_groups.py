"""Tests for the grouped VOIDAI CLI surface."""

import io
import json
import os
import stat
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import __version__ as voidai_version, config
from voidai.cli import main


class CLIGroupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.config_path = os.path.join(self.temp.name, "config.json")
        self.patch = patch.dict(os.environ, {"VOIDAI_CONFIG": self.config_path})
        self.patch.start()
        for name in ("VOIDAI_WORKER_URL", "VOIDAI_WORKER_KEY", "VOIDAI_SUPABASE_TOKEN"):
            os.environ.pop(name, None)

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def run_cli(self, args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(args)
        return code, out.getvalue(), err.getvalue()

    def test_init_creates_project_and_refuses_overwrite(self):
        target = os.path.join(self.temp.name, "project")
        code, out, _err = self.run_cli(["init", target, "--json"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["project"], os.path.abspath(target))
        for name in ("voidai.json", "client.py", "README.md"):
            self.assertTrue(os.path.isfile(os.path.join(target, name)), name)

        code, _out, err = self.run_cli(["init", target])
        self.assertEqual(code, 2)
        self.assertIn("not empty", err)

        code, _out, _err = self.run_cli(["init", target, "--force"])
        self.assertEqual(code, 0)

    def test_auth_status_and_config_never_print_secrets(self):
        code, _out, _err = self.run_cli([
            "auth", "login",
            "--worker-url", "https://example.workers.dev",
            "--gate-key", "gate-secret",
            "--supabase-token", "supabase-secret",
        ])
        self.assertEqual(code, 0)
        if os.name != "nt":
            mode = stat.S_IMODE(os.stat(self.config_path).st_mode)
            self.assertEqual(mode, 0o600)

        code, out, _err = self.run_cli(["auth", "status", "--json"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)["gate_key_set"])
        self.assertNotIn("gate-secret", out)
        self.assertNotIn("supabase-secret", out)

        code, out, _err = self.run_cli(["config", "show"])
        self.assertEqual(code, 0)
        self.assertIn("[set]", out)
        self.assertNotIn("gate-secret", out)
        self.assertNotIn("supabase-secret", out)
        self.assertNotIn("gate-secret", config.redact("gate-secret"))

        code, _out, _err = self.run_cli(["auth", "logout"])
        self.assertEqual(code, 0)
        self.assertFalse(os.path.exists(self.config_path))

    def test_auth_rejects_plaintext_remote_worker_url(self):
        code, _out, err = self.run_cli([
            "auth", "login", "--worker-url", "http://example.com", "--gate-key", "gate",
        ])
        self.assertEqual(code, 2)
        self.assertIn("HTTPS", err)

    def test_config_rejects_plaintext_remote_worker_url(self):
        code, _out, err = self.run_cli(["config", "set", "worker_url", "http://example.com"])
        self.assertEqual(code, 2)
        self.assertIn("HTTPS", err)

    def test_config_rejects_provider_key_storage(self):
        code, _out, err = self.run_cli([
            "config", "set", "api_key", "sk-legacy-secret-12345",
        ])
        self.assertEqual(code, 2)
        self.assertIn("unsupported", err)
        self.assertFalse(os.path.exists(self.config_path))

    def test_config_redacts_url_userinfo(self):
        from voidai import config
        text = config.redact("https://user:pass@example.com/path")
        self.assertNotIn("user:pass", text)
        self.assertIn("[redacted]@example.com", text)
        header = config.redact("X-VOID-KEY: gate-secret-12345")
        self.assertNotIn("gate-secret-12345", header)
        self.assertIn("[redacted]", header)
        nested = config.redact_data({"url": "https://example.com/?token=abc12345",
                                     "items": ["Bearer abcdefghij"]})
        self.assertNotIn("abc12345", str(nested))
        self.assertNotIn("abcdefghij", str(nested))
        for token in ("sk-" + "abcdefghijklmnopqrstuvwx",
                      "ghp_" + "abcdefghijklmnopqrstuvwx",
                      "AKIA" + "ABCDEFGHIJKLMNOP", "AIza" + "a" * 35):
            self.assertNotIn(token, config.redact("value=" + token))

    def test_config_show_redacts_legacy_secret_keys(self):
        with open(self.config_path, "w", encoding="utf-8") as handle:
            json.dump({"api_key": "sk-legacy-secret-12345"}, handle)
        code, out, _err = self.run_cli(["config", "show"])
        self.assertEqual(code, 0)
        self.assertIn("[set]", out)
        self.assertNotIn("sk-legacy-secret-12345", out)

    def test_config_set_and_unset(self):
        code, _out, _err = self.run_cli(["config", "set", "model", "test-model"])
        self.assertEqual(code, 0)
        code, out, _err = self.run_cli(["config", "show"])
        self.assertEqual(code, 0)
        self.assertIn("test-model", out)
        code, _out, _err = self.run_cli(["config", "unset", "model"])
        self.assertEqual(code, 0)
        with open(self.config_path, "r", encoding="utf-8") as handle:
            self.assertNotIn("model", json.load(handle))

    def test_info_doctor_and_gen_mode(self):
        code, out, _err = self.run_cli(["info", "--json"])
        self.assertEqual(code, 0)
        info = json.loads(out)
        self.assertEqual(info["version"], voidai_version)
        self.assertEqual(len(info["modes"]), 12)

        code, out, _err = self.run_cli(["doctor", "--json"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)["ok"])

        code, out, _err = self.run_cli(["gen", "mode", "--json"])
        self.assertEqual(code, 0)
        self.assertIn("fast", json.loads(out)["modes"])

    def test_deploy_dry_run_does_not_execute(self):
        code, out, _err = self.run_cli(["deploy", "worker", "--dry-run", "--json"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["command"][-1], "deploy")
        self.assertTrue(data["cwd"].endswith("cloudflare-worker"))

    def test_help_lists_groups(self):
        code, out, _err = self.run_cli(["help"])
        self.assertEqual(code, 0)
        for command in ("init", "auth", "chat", "deploy", "serve"):
            self.assertIn(command, out)


if __name__ == "__main__":
    unittest.main()
