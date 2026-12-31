"""Cross-reference the CLI, chat, HTTP routes, docs, and tests."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import atlas, commands, xref  # noqa: E402


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.data = xref.audit()

    def test_every_check_passes(self):
        failures = [item for item in self.data["checks"] if not item["ok"]]
        self.assertEqual(failures, [])
        self.assertTrue(self.data["consistent"])

    def test_all_five_surfaces_are_read(self):
        counts = self.data["counts"]
        self.assertGreaterEqual(counts["cli_commands"], 80)
        self.assertGreaterEqual(counts["chat_handlers"], 30)
        self.assertGreaterEqual(counts["http_routes"], 20)
        self.assertGreaterEqual(counts["help_entries"], counts["cli_commands"] - 5)

    def test_data_indexes_and_kpi_are_cross_referenced(self):
        counts = self.data["counts"]
        self.assertEqual(counts["geometry_families"], 24)
        self.assertEqual(counts["geometry_scans"], 18)
        self.assertEqual(counts["metric_keys"], 39)
        self.assertEqual(counts["atlas_entries"], len(atlas.ENTRIES))
        self.assertEqual(counts["kpi_configs"], 81)
        self.assertEqual(counts["kpi_passing"], 27)
        data_checks = [item for item in self.data["checks"] if item["name"].startswith("data:")]
        self.assertGreaterEqual(len(data_checks), 6)
        self.assertTrue(all(item["ok"] for item in data_checks))


class HelpParsingTests(unittest.TestCase):
    def test_usage_lines_are_not_commands(self):
        self.assertNotIn("voidai", xref.help_commands())
        self.assertIn("voidai <command>", commands.HELP)

    def test_declared_aliases_count_as_documented(self):
        # "aliases?" would mean "aliase" + optional "s"; the word is "alias".
        names = xref.help_commands()
        for alias in ("virtualise", "vmap", "pseudoscience", "magics"):
            self.assertIn(alias, names)


class HandlerTests(unittest.TestCase):
    def test_shell_handlers_are_seen(self):
        handlers = xref.chat_handlers()
        # wired in cli.py / commands.py rather than chat.py
        for name in ("@quit", "@clear", "@history", "@mode", "@user"):
            self.assertIn(name, handlers)

    def test_docstring_words_are_not_handlers(self):
        self.assertNotIn("@command", xref.chat_handlers())

    def test_every_handler_is_documented(self):
        documented = set(xref.chat_help_handlers())
        self.assertEqual(sorted(set(xref.chat_handlers()) - documented), [])


class RouteTests(unittest.TestCase):
    def test_upstream_urls_are_not_routes(self):
        routes = xref.http_routes()
        self.assertNotIn("/rest/v1/", routes)
        self.assertNotIn("/auth/v1/user", routes)
        self.assertIn("/health", routes)
        self.assertIn("/protein/fold", routes)

    def test_every_route_is_documented(self):
        docs = xref.doc_text().lower()
        missing = [route for route in xref.http_routes() if route not in docs]
        self.assertEqual(missing, [])


class XrefCliTests(unittest.TestCase):
    def test_cli_audit_json(self):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "python-src")
        result = subprocess.run(
            [sys.executable, "-m", "voidai", "xref", "--json"],
            cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["consistent"])

    def test_cli_data_audit(self):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "python-src")
        result = subprocess.run(
            [sys.executable, "-m", "voidai", "xref", "data"],
            cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("DATA AND INDEXES", result.stdout)
        self.assertIn("all data checks pass", result.stdout)


if __name__ == "__main__":
    unittest.main()
