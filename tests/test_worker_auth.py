"""Regression checks for Worker authentication gates.

The mobile app signs in with Supabase GitHub OAuth and sends the Supabase
access token as a bearer token. The Worker must accept that verified user for
user-facing routes while keeping admin routes on the Worker gate key.
"""

import os
import re
import unittest
from pathlib import Path

ROOT = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORKER = ROOT / "cloudflare-worker" / "worker.js"


class WorkerAuthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = WORKER.read_text(encoding="utf-8")

    def route_block(self, route):
        marker = "pathname === '%s'" % route
        self.assertIn(marker, self.source)
        return self.source.split(marker, 1)[1][:500]

    def test_worker_verifies_supabase_bearer_tokens(self):
        self.assertIn("async function authenticateUser(request, env)", self.source)
        self.assertIn("env.SUPABASE_URL + '/auth/v1/user'", self.source)
        self.assertIn("Authorization': 'Bearer ' + token", self.source)

    def test_user_routes_accept_oauth_or_gate_key(self):
        for route in (
            "/voidai-gpt",
            "/protein/status",
            "/protein/fold",
            "/protein/design",
            "/protein/design-llm",
            "/conversations/list",
            "/conversations/save",
            "/conversations/save-all",
            "/conversations/delete",
            "/physics",
            "/medical/status",
            "/medical/triage",
            "/brain",
            "/state",
            "/vortex",
            "/capabilities",
            "/image",
            "/vision",
        ):
            with self.subTest(route=route):
                self.assertIn("!authed && !authUser", self.route_block(route))

    def test_chat_accepts_oauth_or_gate_key(self):
        marker = "if (request.method !== 'POST') return json({ error: { message: 'method not allowed' } }, 405);"
        block = self.source.split(marker, 1)[1][:200]
        self.assertIn("if (!authed && !authUser)", block)

    def test_admin_routes_stay_gate_key_only(self):
        for route in ("/init-consciousness", "/diagnose", "/diagnose/providers"):
            with self.subTest(route=route):
                block = self.route_block(route)
                self.assertRegex(block, r"if \(!authed\) return|if \(!authed\) \{")

    def test_no_direct_key_gate_on_user_telemetry(self):
        for route in ("/brain", "/state", "/vortex", "/capabilities"):
            with self.subTest(route=route):
                block = self.route_block(route)
                self.assertNotIn("X-VOID-KEY", block)


if __name__ == "__main__":
    unittest.main()
