"""Tests for browser sign-in with GitHub through Supabase.

The fake Supabase server is a real local HTTP server; the browser is simulated
by the opener and by the callback page's POST. No transport is mocked.
"""

import base64
import hashlib
import json
import os
import stat
import sys
import tempfile
import threading
import time
import unittest
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import VoidAIClient, config, signin
from voidai.commands import cmd_auth


class FakeSupabase(BaseHTTPRequestHandler):
    mode = "pkce"
    token_calls = []
    user_calls = 0

    def log_message(self, *_args):
        pass

    def _json(self, payload, status=200):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/auth/v1/authorize":
            query = urllib.parse.parse_qs(parsed.query)
            redirect_to = query["redirect_to"][0]
            type(self).authorize_query = query
            self._drive(redirect_to)
            self.send_response(302)
            self.send_header("Location", redirect_to + "?code=test-code")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if parsed.path == "/auth/v1/user":
            type(self).user_calls += 1
            self._json({"email": "alice@example.com", "user_metadata": {"user_name": "alice"}})
            return
        self._json({"error": "not found"}, 404)

    def _drive(self, redirect_to):
        mode = type(self).mode
        if mode == "error":
            body = {"error": "access_denied", "error_description": "user refused"}
        elif mode == "implicit":
            body = {"access_token": "implicit-token", "refresh_token": "implicit-refresh", "expires_in": "3600"}
        else:
            body = {"code": "test-code"}

        def post():
            request = urllib.request.Request(
                redirect_to.replace("/callback", "/session"),
                data=json.dumps(body).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            try:
                urllib.request.urlopen(request, timeout=5).read()
            except OSError:
                pass

        threading.Thread(target=post, daemon=True).start()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length) or b"{}")
        if parsed.path == "/auth/v1/token":
            type(self).token_calls.append({
                "query": parsed.query,
                "body": body,
                "apikey": self.headers.get("apikey"),
            })
            if "grant_type=pkce" in parsed.query:
                self._json({"access_token": "pkce-token", "refresh_token": "refresh-1", "expires_in": 3600})
                return
            if "grant_type=refresh_token" in parsed.query:
                self._json({"access_token": "refreshed-token", "refresh_token": "refresh-2", "expires_in": 3600})
                return
        self._json({"error": "not found"}, 404)


class SignInTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeSupabase)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = "http://127.0.0.1:%d" % cls.server.server_port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        FakeSupabase.mode = "pkce"
        FakeSupabase.token_calls = []
        FakeSupabase.user_calls = 0
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.previous_config = os.environ.get("VOIDAI_CONFIG")
        os.environ["VOIDAI_CONFIG"] = os.path.join(self.tmp.name, "config.json")

    def tearDown(self):
        if self.previous_config is None:
            os.environ.pop("VOIDAI_CONFIG", None)
        else:
            os.environ["VOIDAI_CONFIG"] = self.previous_config

    def opener(self):
        return lambda url: urllib.request.urlopen(url, timeout=5).read()

    def test_pkce_pair_is_s256(self):
        verifier, challenge = signin.pkce_pair()
        self.assertGreaterEqual(len(verifier), 43)
        expected = base64.urlsafe_b64encode(
            hashlib.sha256(verifier.encode("ascii")).digest()
        ).decode("ascii").rstrip("=")
        self.assertEqual(challenge, expected)
        self.assertNotIn("=", challenge)

    def test_authorize_url_carries_provider_and_redirect(self):
        url = signin.authorize_url("https://x.supabase.co/", "http://127.0.0.1:9/n/callback", "chal")
        parsed = urllib.parse.urlparse(url)
        query = urllib.parse.parse_qs(parsed.query)
        self.assertEqual(parsed.path, "/auth/v1/authorize")
        self.assertEqual(query["provider"], ["github"])
        self.assertEqual(query["redirect_to"], ["http://127.0.0.1:9/n/callback"])
        self.assertEqual(query["code_challenge"], ["chal"])
        self.assertEqual(query["code_challenge_method"], ["s256"])

    def test_login_pkce_flow_saves_session(self):
        session = signin.login(
            base_url=self.base_url, anon_key="anon", timeout=10, out=lambda _line: None,
            opener=self.opener(),
        )
        self.assertEqual(session["access_token"], "pkce-token")
        self.assertEqual(session["refresh_token"], "refresh-1")
        self.assertEqual(session["account"], "alice")
        self.assertGreater(session["expires_at"], 0)
        self.assertEqual(len(FakeSupabase.token_calls), 1)
        call = FakeSupabase.token_calls[0]
        self.assertIn("grant_type=pkce", call["query"])
        self.assertEqual(call["body"]["auth_code"], "test-code")
        self.assertEqual(call["apikey"], "anon")
        self.assertTrue(call["body"]["code_verifier"])

    def test_login_implicit_flow_uses_fragment_tokens(self):
        FakeSupabase.mode = "implicit"
        session = signin.login(
            base_url=self.base_url, anon_key="anon", timeout=10, out=lambda _line: None,
            opener=self.opener(),
        )
        self.assertEqual(session["access_token"], "implicit-token")
        self.assertEqual(session["refresh_token"], "implicit-refresh")
        self.assertEqual(session["account"], "alice")
        self.assertEqual(FakeSupabase.token_calls, [])

    def test_login_reports_oauth_error(self):
        FakeSupabase.mode = "error"
        with self.assertRaises(signin.SignInError) as caught:
            signin.login(
                base_url=self.base_url, anon_key="anon", timeout=10,
                out=lambda _line: None, opener=self.opener(),
            )
        self.assertIn("access_denied", str(caught.exception))

    def test_login_times_out_with_allowlist_hint(self):
        with self.assertRaises(signin.SignInError) as caught:
            signin.login(
                base_url=self.base_url, anon_key="anon", timeout=0.2,
                out=lambda _line: None, opener=lambda _url: None,
            )
        self.assertIn("Redirect URLs", str(caught.exception))

    def test_refresh_session_rotates_tokens(self):
        session = signin.refresh_session("refresh-1", base_url=self.base_url, anon_key="anon")
        self.assertEqual(session["access_token"], "refreshed-token")
        self.assertEqual(session["refresh_token"], "refresh-2")
        self.assertEqual(session["account"], "alice")
        call = FakeSupabase.token_calls[-1]
        self.assertIn("grant_type=refresh_token", call["query"])
        self.assertEqual(call["body"]["refresh_token"], "refresh-1")

    def test_session_persistence_round_trip(self):
        signin.save_session({
            "access_token": "at", "refresh_token": "rt", "expires_at": int(time.time()) + 3600, "account": "alice",
        })
        stored = signin.session()
        self.assertEqual(stored["access_token"], "at")
        self.assertEqual(stored["refresh_token"], "rt")
        self.assertGreater(stored["expires_at"], int(time.time()))
        self.assertEqual(stored["account"], "alice")
        self.assertEqual(stat.S_IMODE(os.stat(config.config_path()).st_mode), 0o600)
        self.assertTrue(signin.status()["signed_in"])
        self.assertFalse(signin.expired())
        signin.sign_out()
        self.assertEqual(signin.session()["access_token"], "")
        self.assertTrue(signin.expired())

    def test_cli_auth_signin_end_to_end(self):
        previous = {key: os.environ.get(key) for key in ("BROWSER", "SUPABASE_URL", "SUPABASE_ANON_KEY")}
        self._use_browser()
        os.environ["SUPABASE_URL"] = self.base_url
        os.environ["SUPABASE_ANON_KEY"] = "anon"
        out, err = StringIO(), StringIO()
        try:
            with redirect_stdout(out), redirect_stderr(err):
                code = cmd_auth(["signin", "--json", "--timeout", "10"])
        finally:
            for key, value in previous.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
        self.assertEqual(code, 0, err.getvalue())
        payload = json.loads(out.getvalue())
        self.assertTrue(payload["signed_in"])
        self.assertEqual(payload["account"], "alice")
        self.assertEqual(signin.session()["access_token"], "pkce-token")

    def _use_browser(self):
        """Point webbrowser at a script that fetches the authorize URL."""
        browser = os.path.join(self.tmp.name, "browser.sh")
        with open(browser, "w", encoding="utf-8") as handle:
            handle.write("#!/bin/sh\ncurl -s -o /dev/null \"$1\" >/dev/null 2>&1 &\n")
        os.chmod(browser, 0o755)
        os.environ["BROWSER"] = browser
        webbrowser._tryorder = None
        webbrowser._browsers = {}
        return browser

    def test_desktop_binary_signin_and_signout_flags(self):
        from voidai_desktop import app as desktop

        previous = {key: os.environ.get(key) for key in ("BROWSER", "SUPABASE_URL", "SUPABASE_ANON_KEY")}
        self._use_browser()
        os.environ["SUPABASE_URL"] = self.base_url
        os.environ["SUPABASE_ANON_KEY"] = "anon"
        try:
            out = StringIO()
            with redirect_stdout(out):
                self.assertEqual(desktop.main(["--signin"]), 0)
            self.assertIn("signed in as alice", out.getvalue())
            self.assertTrue(signin.status()["signed_in"])
            with redirect_stdout(StringIO()):
                self.assertEqual(desktop.main(["--signout"]), 0)
            self.assertFalse(signin.status()["signed_in"])
        finally:
            for key, value in previous.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value

    def test_bot_shell_signin_and_signout(self):
        from voidai.bot import VoidBot
        from voidai.bot_cli import BotShell

        previous = {key: os.environ.get(key) for key in ("BROWSER", "SUPABASE_URL", "SUPABASE_ANON_KEY")}
        self._use_browser()
        os.environ["SUPABASE_URL"] = self.base_url
        os.environ["SUPABASE_ANON_KEY"] = "anon"
        try:
            client = VoidAIClient(base_url=self.base_url, gate_key="gate", protocol="worker")
            bot = VoidBot(client, user_id="alice")
            shell = BotShell(bot, color=False)
            out = StringIO()
            with redirect_stdout(out):
                self.assertTrue(shell.handle("/signin"))
            self.assertIn("signed in as alice", out.getvalue())
            self.assertEqual(bot.client.api_key, "pkce-token")
            self.assertTrue(signin.status()["signed_in"])
            with redirect_stdout(out):
                self.assertTrue(shell.handle("/signout"))
            self.assertIsNone(bot.client.api_key)
            self.assertFalse(signin.status()["signed_in"])
        finally:
            for key, value in previous.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value


class SignInSurfaceTests(unittest.TestCase):
    """Every shipped shell must expose a GitHub sign-in path."""

    root = Path(__file__).resolve().parent.parent

    def read(self, relative):
        return (self.root / relative).read_text(encoding="utf-8")

    def assert_markers(self, relative, markers):
        text = self.read(relative)
        for marker in markers:
            with self.subTest(file=relative, marker=marker):
                self.assertIn(marker, text)

    def test_shared_web_ui_has_the_account_button(self):
        self.assert_markers("android-app/app/src/main/assets/index.html", (
            'id="signin-bar"',
            'id="signin-btn"',
            "window.voidaiSignIn = function()",
            "function nativeBridge()",
            "window.onSignedIn = function(",
        ))

    def test_web_ui_never_hides_the_sign_in_button(self):
        text = self.read("android-app/app/src/main/assets/index.html")
        self.assertNotIn("if (sb) sb.style.display = 'none';", text)

    def test_web_ui_signs_in_without_a_native_bridge(self):
        self.assert_markers("android-app/app/src/main/assets/index.html", (
            "function voidaiWebSignIn()",
            "/auth/v1/authorize?provider=github&redirect_to=",
            "function voidaiCaptureWebSession()",
            "function voidaiLoadWebAccount()",
            "voidai_supabase_session_v1",
            "voidaiAccessToken = session.access_token",
        ))

    def test_android_voidai_and_bot_share_the_bridge(self):
        self.assert_markers("android-app/app/src/main/java/com/voidai/app/MainActivity.kt", (
            "addJavascriptInterface",
            "fun signInWithGitHub()",
            "fun signOut()",
            "handleDeeplinks",
            "voidai://auth-callback",
            "window.onSignedIn",
        ))
        self.assert_markers("android-app/bot-app/build.gradle", (
            "java.srcDirs = ['../app/src/main/java']",
            "kotlin.srcDirs = ['../app/src/main/java']",
        ))

    def test_ios_targets_share_the_auth_manager(self):
        self.assert_markers("ios-app/VOIDAI/ViewController.swift", (
            "window.webkit.messageHandlers.voidai",
            'case "signIn":',
            'case "signOut":',
        ))
        self.assert_markers("ios-app/VOIDAI/AuthManager.swift", (
            "func signIn(",
            "func signOut(",
        ))
        self.assertIn("<string>voidai</string>", self.read("ios-app/VOIDAI/Info.plist"))
        project = self.read("ios-app/project.yml")
        self.assertGreaterEqual(project.count("path: VOIDAI\n"), 5)

    def test_desktop_has_header_and_settings_sign_in(self):
        self.assert_markers("python-src/voidai_desktop/app.py", (
            "SIGN IN",
            "def toggle_signin(",
            "signin.login(",
            "signin.refresh_session(",
            "def refresh_account(",
        ))
        self.assert_markers("python-src/voidai_desktop/settings.py", (
            "def save_session(",
            "def clear_session(",
        ))

    def test_cli_and_bot_cli_have_sign_in_commands(self):
        self.assert_markers("python-src/voidai/commands.py", (
            'sub.add_parser("signin"',
            "auth signin",
            "signin.login(",
            '"account": account["account"]',
        ))
        self.assert_markers("python-src/voidai/bot_cli.py", (
            "def _cmd_signin(",
            "def _cmd_signout(",
            "/signin",
            "/signout",
        ))

    def test_feature_manifest_names_every_sign_in_surface(self):
        text = self.read("python-src/voidai/features.py")
        self.assertIn("mobile, desktop, and CLI", text)


class GptAppSignInTests(unittest.TestCase):
    """The GPT shells must ship the same GitHub bridge as the VOIDAI apps."""

    root = Path(__file__).resolve().parent.parent

    def read(self, relative):
        return (self.root / relative).read_text(encoding="utf-8")

    def test_gpt_android_app_registers_the_github_bridge(self):
        activity = self.read("android-app/voidasi-app/src/main/java/com/voidasi/gpt/MainActivity.kt")
        for marker in (
            'addJavascriptInterface(bridge(), "Android")',
            "fun signInWithGitHub()",
            "fun getAccessToken(): String",
            "handleDeeplinks",
            "window.onSignedIn",
            'index.html?gpt=1',
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, activity)

    def test_gpt_android_app_declares_the_oauth_callback(self):
        manifest = self.read("android-app/voidasi-app/src/main/AndroidManifest.xml")
        self.assertIn('android:scheme="voidai" android:host="auth-callback"', manifest)
        gradle = self.read("android-app/voidasi-app/build.gradle")
        self.assertIn("SUPABASE_ANON_KEY", gradle)
        self.assertIn("supabase:auth-kt", gradle)

    def test_gpt_ios_target_reuses_the_signed_in_sources(self):
        project = self.read("ios-app/project.yml")
        block = project.split("VOIDASIGPT:", 1)[1].split("schemes:", 1)[0]
        self.assertIn("path: VOIDAI", block)
        self.assertIn("GPT_APP", block)
        plist = self.read("ios-app/VOIDAI/Info.plist")
        self.assertIn("<string>voidai</string>", plist)


if __name__ == "__main__":
    unittest.main()


class UnregisteredKeyMessageTests(unittest.TestCase):
    """A build with a key the project rejects must say what to fix, not echo JSON."""

    def test_the_message_names_the_cause_and_the_fix(self):
        import http.server
        import threading

        from voidai import signin

        body = b'{"message":"Unregistered API key","hint":"Double check the provided API key"}'

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                self.send_response(401)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            base = "http://127.0.0.1:%d" % server.server_port
            with self.assertRaises(signin.SignInError) as caught:
                signin.exchange_code(base, "sb_publishable_dead", "code", "verifier")
        finally:
            server.shutdown()
        message = str(caught.exception)
        self.assertIn("does not recognise", message)
        self.assertIn("SUPABASE_ANON_KEY", message)
        self.assertIn(base, message)
        self.assertNotIn("hint", message)
