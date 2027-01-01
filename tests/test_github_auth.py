"""Tests for the GitHub OAuth device-flow helper."""

import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import github_auth


class _Handler(BaseHTTPRequestHandler):
    calls = []
    mode = "success"

    def log_message(self, *_args):
        return

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = parse_qs(self.rfile.read(length).decode("utf-8"))
        type(self).calls.append((self.path, body))
        if self.path == "/device":
            payload = {
                "device_code": "device-123",
                "user_code": "ABCD-1234",
                "verification_uri": "https://github.com/login/device",
                "expires_in": 30,
                "interval": 1,
            }
        elif self.path == "/token":
            count = sum(1 for path, _ in type(self).calls if path == "/token")
            if type(self).mode == "denied":
                payload = {"error": "access_denied"}
            elif count == 1:
                payload = {"error": "authorization_pending"}
            elif count == 2:
                payload = {"error": "slow_down"}
            else:
                payload = {"access_token": "test-device-token-1234567890"}
        else:
            self.send_response(404)
            self.end_headers()
            return
        data = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class GitHubAuthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), _Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:%d" % cls.server.server_port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        _Handler.calls = []
        _Handler.mode = "success"

    def test_device_code_and_poll(self):
        payload = github_auth.request_device_code("client", url=self.base + "/device")
        self.assertEqual(payload["user_code"], "ABCD-1234")
        token = github_auth.poll_for_token(
            "client",
            "device-123",
            interval=1,
            expires_in=30,
            url=self.base + "/token",
            sleep=lambda _seconds: None,
            clock=lambda: 0,
        )
        self.assertEqual(token, "test-device-token-1234567890")

    def test_device_login_saves_private_token_without_printing_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "github_token"
            output = []
            saved = github_auth.device_login(
                "client",
                path=path,
                out=output.append,
                sleep=lambda _seconds: None,
                device_url=self.base + "/device",
                token_url=self.base + "/token",
            )
            self.assertEqual(saved, path)
            self.assertEqual(path.read_text(encoding="utf-8").strip(), "test-device-token-1234567890")
            if os.name != "nt":
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertTrue(github_auth.status(path)["token_set"])
            self.assertFalse(any("test-device-token" in line for line in output))
            self.assertTrue(github_auth.logout(path))
            self.assertFalse(github_auth.logout(path))

    def test_rejects_plain_http_redirect(self):
        with self.assertRaises(github_auth.GitHubAuthError):
            github_auth._AuthRedirectHandler().redirect_request(
                None, None, 302, "Found", {}, "http://remote.invalid/token"
            )

    def test_access_denied_is_an_error(self):
        _Handler.mode = "denied"
        with self.assertRaises(github_auth.GitHubAuthError):
            github_auth.poll_for_token(
                "client",
                "device-123",
                interval=1,
                expires_in=30,
                url=self.base + "/token",
                sleep=lambda _seconds: None,
                clock=lambda: 0,
            )

    def test_empty_token_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(github_auth.GitHubAuthError):
                github_auth.save_token("   ", Path(tmp) / "github_token")


if __name__ == "__main__":
    unittest.main()
