import http.server
import json
import pathlib
import re
import shutil
import socketserver
import subprocess
import tempfile
import textwrap
import threading
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
INDEX = ROOT / "android-app/app/src/main/assets/index.html"
WORKER = ROOT / "cloudflare-worker/worker.js"
SCHEMA = ROOT / "supabase/schema.sql"
LEGAL_SQL = ROOT / "supabase/legal_acceptances.sql"
SYNC_SUPABASE = ROOT / "scripts/sync_supabase.sh"


class LegalAcceptanceTests(unittest.TestCase):
    def read(self, path):
        return path.read_text(encoding="utf-8")

    def test_shared_ui_has_first_run_clickwrap(self):
        text = self.read(INDEX)
        for marker in (
            "voidai_legal_acceptance_v1",
            "voidai_legal_pending_v1",
            "TERMS_VERSION = '2026-12-06'",
            "PRIVACY_VERSION = '2026-12-06'",
            "/legal/accept",
            "navigator.userAgent",
            "voidai-legal-check",
            "voidai-legal-accept",
            "voidaiShowLegal",
            'data-va-tool="legal"',
            "if (name === 'legal')",
            "command === 'legal'",
            "if (!accepted()) { gate(false); return; }",
            "I have read and accept the",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, text)

    def test_terms_versions_are_aligned(self):
        index = self.read(INDEX)
        worker = self.read(WORKER)
        terms = re.search(r"TERMS_VERSION = '([^']+)'", index)
        privacy = re.search(r"PRIVACY_VERSION = '([^']+)'", index)
        worker_terms = re.search(r"LEGAL_TERMS_VERSION = '([^']+)'", worker)
        worker_privacy = re.search(r"LEGAL_PRIVACY_VERSION = '([^']+)'", worker)
        self.assertIsNotNone(terms)
        self.assertIsNotNone(privacy)
        self.assertIsNotNone(worker_terms)
        self.assertIsNotNone(worker_privacy)
        self.assertEqual(terms.group(1), worker_terms.group(1))
        self.assertEqual(privacy.group(1), worker_privacy.group(1))
        self.assertIn("Effective date: " + terms.group(1), self.read(ROOT / "docs/TERMS.md"))
        self.assertIn("Effective date: " + privacy.group(1), self.read(ROOT / "docs/PRIVACY.md"))

    def test_worker_has_legal_routes_and_server_evidence(self):
        text = self.read(WORKER)
        for marker in (
            "LEGAL_TERMS_VERSION = '2026-12-06'",
            "LEGAL_PRIVACY_VERSION = '2026-12-06'",
            "pathname === '/legal/version'",
            "pathname === '/legal/accept'",
            "terms version mismatch",
            "voidai_legal_acceptances",
            "sbLegalFetch",
            "CF-Connecting-IP",
            "accepted_at: new Date().toISOString()",
            "user_agent: String(request.headers.get('User-Agent')",
            "source: String(lbody.source || 'web')",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, text)

    def test_evidence_trademark_and_licence_docs(self):
        evidence = self.read(ROOT / "docs/EVIDENCE_LOG.md")
        for marker in (
            "Case id",
            "Appeal id",
            "SHA-256",
            "sha256sum",
            "legal-evidence/",
            "Do not store passwords",
            "not legal advice",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, evidence)

        trademark = self.read(ROOT / "TRADEMARK.md")
        for marker in (
            "VOIDAI BOT",
            "VOIDAI ASTRA",
            "VOIDASI GPT",
            "unregistered",
            "Class 9",
            "Class 42",
            "™",
            "®",
            "jacobgrainger@live.co.uk",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, trademark)

        enforcement = self.read(ROOT / "docs/UK_PLATFORM_ENFORCEMENT.md")
        for marker in (
            "X",
            "Meta",
            "Defamation",
            "Malicious falsehood",
            "Information Commissioner's Office",
            "Ofcom",
            "automation label",
            "not legal advice",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, enforcement)

        licensing = self.read(ROOT / "LICENSING.md")
        for marker in (
            "Licence layers",
            "GPL-2.0-or-later",
            "GPL-3.0-or-later",
            "Apache-2.0",
            "proprietary",
            "TRADEMARK.md",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, licensing)

        self.assertIn("legal-evidence/", self.read(ROOT / ".gitignore"))
        readme = self.read(ROOT / "README.md")
        self.assertIn("TRADEMARK.md", readme)
        self.assertIn("docs/EVIDENCE_LOG.md", readme)
        self.assertIn("docs/UK_PLATFORM_ENFORCEMENT.md", readme)
        self.assertIn("not sentience", readme)
        compliance = self.read(ROOT / "docs/COMPLIANCE.md")
        self.assertIn("Do not describe VOIDAI as AGI", compliance)
        self.assertIn("not sentience", compliance)

    def test_sync_script_applies_and_verifies_legal_table(self):
        text = self.read(SYNC_SUPABASE)
        self.assertIn("supabase/legal_acceptances.sql", text)
        self.assertIn("to_regclass('public.voidai_legal_acceptances') is not null", text)

    def test_acceptance_table_is_write_only(self):
        schema = self.read(SCHEMA)
        standalone = self.read(LEGAL_SQL)
        for text in (schema, standalone):
            for marker in (
                "create table if not exists public.voidai_legal_acceptances",
                "terms_version text not null",
                "privacy_version text not null",
                "accepted_at timestamptz not null default now()",
                "ip text",
                "user_agent text",
                "alter table public.voidai_legal_acceptances enable row level security",
            ):
                with self.subTest(marker=marker):
                    self.assertIn(marker, text)
            self.assertNotIn("create policy", text.lower())
            self.assertNotIn("grant select", text.lower())

    def test_worker_records_acceptance_with_real_http(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")

        records = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("content-length", "0"))
                body = self.rfile.read(length).decode("utf-8")
                records.append((self.path, dict(self.headers), body))
                self.send_response(201)
                self.end_headers()

            def log_message(self, *args):
                pass

        server = socketserver.TCPServer(("127.0.0.1", 0), Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        temp_dir = pathlib.Path(tempfile.mkdtemp(prefix="voidai-legal-test-"))
        try:
            worker_copy = temp_dir / "worker.mjs"
            shutil.copy(WORKER, worker_copy)
            script = temp_dir / "run.mjs"
            script.write_text(
                textwrap.dedent(
                    f"""
                    import worker from {json.dumps(worker_copy.as_uri())};
                    const env = {{
                      VOIDAI: 'test-gate',
                      SUPABASE_URL: 'http://127.0.0.1:{port}',
                      SUPABASE_ANON_KEY: 'anon',
                      SUPABASE_SERVICE_ROLE_KEY: 'service'
                    }};
                    const baseHeaders = {{
                      'Content-Type': 'application/json',
                      'X-VOID-KEY': 'test-gate',
                      'CF-Connecting-IP': '203.0.113.9',
                      'User-Agent': 'VoidAITest/1.0'
                    }};
                    async function call(path, body, headers = baseHeaders) {{
                      const res = await worker.fetch(new Request('https://worker.test' + path, {{
                        method: 'POST',
                        headers,
                        body: JSON.stringify(body)
                      }}), env, {{ waitUntil() {{}} }});
                      return {{ status: res.status, body: await res.json() }};
                    }}
                    const version = await worker.fetch(new Request('https://worker.test/legal/version', {{
                      headers: baseHeaders
                    }}), env, {{ waitUntil() {{}} }});
                    const mismatch = await call('/legal/accept', {{
                      user_id: 'Alice@Example.com',
                      terms_version: 'old',
                      privacy_version: '2026-12-06'
                    }});
                    const unauth = await call('/legal/accept', {{
                      user_id: 'Alice@Example.com',
                      terms_version: '2026-12-06',
                      privacy_version: '2026-12-06'
                    }}, {{'Content-Type': 'application/json'}});
                    const ok = await call('/legal/accept', {{
                      user_id: 'Alice@Example.com',
                      terms_version: '2026-12-06',
                      privacy_version: '2026-12-06',
                      source: 'web'
                    }});
                    console.log(JSON.stringify({{
                      version: {{ status: version.status, body: await version.json() }},
                      mismatch,
                      unauth,
                      ok
                    }}));
                    """
                ),
                encoding="utf-8",
            )
            result = subprocess.run(
                [node, str(script)],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            output = json.loads(result.stdout)
        finally:
            server.shutdown()
            server.server_close()
            shutil.rmtree(temp_dir, ignore_errors=True)

        self.assertEqual(output["version"]["status"], 200)
        self.assertEqual(output["version"]["body"]["terms_version"], "2026-12-06")
        self.assertEqual(output["version"]["body"]["privacy_version"], "2026-12-06")
        self.assertEqual(output["mismatch"]["status"], 409)
        self.assertEqual(output["unauth"]["status"], 401)
        self.assertEqual(output["ok"]["status"], 200)
        self.assertTrue(output["ok"]["body"]["stored"])

        self.assertEqual(len(records), 1)
        path, headers, raw = records[0]
        self.assertEqual(path, "/rest/v1/voidai_legal_acceptances")
        self.assertEqual(headers.get("Authorization"), "Bearer service")
        self.assertEqual(headers.get("apikey"), "anon")
        body = json.loads(raw)
        self.assertEqual(body["user_id"], "alice@example.com")
        self.assertEqual(body["terms_version"], "2026-12-06")
        self.assertEqual(body["privacy_version"], "2026-12-06")
        self.assertEqual(body["ip"], "203.0.113.9")
        self.assertEqual(body["user_agent"], "VoidAITest/1.0")
        self.assertEqual(body["source"], "web")
        self.assertTrue(body["accepted_at"])

    def test_worker_uses_secret_key_in_apikey_and_returns_supabase_error(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")

        records = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("content-length", "0"))
                body = self.rfile.read(length).decode("utf-8")
                records.append((self.path, dict(self.headers), body))
                payload = json.dumps({
                    "code": "42501",
                    "message": "new row violates row-level security policy for table \"voidai_legal_acceptances\"",
                }).encode("utf-8")
                self.send_response(401)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args):
                pass

        server = socketserver.TCPServer(("127.0.0.1", 0), Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        temp_dir = pathlib.Path(tempfile.mkdtemp(prefix="voidai-legal-key-test-"))
        try:
            worker_copy = temp_dir / "worker.mjs"
            shutil.copy(WORKER, worker_copy)
            script = temp_dir / "run.mjs"
            script.write_text(
                textwrap.dedent(
                    f"""
                    import worker from {json.dumps(worker_copy.as_uri())};
                    const env = {{
                      VOIDAI: 'test-gate',
                      SUPABASE_URL: 'http://127.0.0.1:{port}',
                      SUPABASE_ANON_KEY: 'sb_publishable_test',
                      SUPABASE_SERVICE_ROLE_KEY: 'sb_secret_test'
                    }};
                    const res = await worker.fetch(new Request('https://worker.test/legal/accept', {{
                      method: 'POST',
                      headers: {{
                        'Content-Type': 'application/json',
                        'X-VOID-KEY': 'test-gate'
                      }},
                      body: JSON.stringify({{
                        user_id: 'alice',
                        terms_version: '2026-12-06',
                        privacy_version: '2026-12-06'
                      }})
                    }}), env, {{ waitUntil() {{}} }});
                    console.log(JSON.stringify({{ status: res.status, body: await res.json() }}));
                    """
                ),
                encoding="utf-8",
            )
            result = subprocess.run(
                [node, str(script)],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            output = json.loads(result.stdout)
            self.assertIn("legal_accept_write_failed", result.stderr)
            self.assertIn("42501", result.stderr)
        finally:
            server.shutdown()
            server.server_close()
            shutil.rmtree(temp_dir, ignore_errors=True)

        self.assertEqual(output["status"], 200)
        self.assertFalse(output["body"]["stored"])
        self.assertEqual(output["body"]["status"], 401)
        self.assertEqual(output["body"]["supabase"]["code"], "42501")
        self.assertIn("row-level security", output["body"]["supabase"]["message"])
        self.assertEqual(len(records), 1)
        _, headers, _ = records[0]
        self.assertEqual(headers.get("apikey"), "sb_secret_test")
        self.assertEqual(headers.get("Authorization"), "Bearer sb_secret_test")


if __name__ == "__main__":
    unittest.main()
