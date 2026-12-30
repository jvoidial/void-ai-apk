"""Browser sign-in with GitHub through Supabase.

Supabase owns the GitHub OAuth exchange. The client opens the system browser,
receives the session on a loopback callback, and stores the Supabase access and
refresh tokens in the existing 0600 config. No token is typed or pasted, and no
client secret is needed.

The callback path carries a random nonce so another local process cannot post a
session to the waiting server.
"""

import base64
import hashlib
import json
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

from . import config


class SignInError(RuntimeError):
    """Raised when browser sign-in cannot complete."""


_PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><title>VOIDAI sign-in</title></head>
<body style="background:#060a0e;color:#dce9f0;font:15px system-ui,sans-serif;display:grid;place-items:center;height:100vh;margin:0">
<div id="s">Signing in&hellip;</div>
<script>
(function () {
  var q = new URLSearchParams(location.search);
  var h = new URLSearchParams(location.hash.replace(/^#/, ''));
  var payload = {
    code: q.get('code') || '',
    access_token: h.get('access_token') || '',
    refresh_token: h.get('refresh_token') || '',
    expires_in: h.get('expires_in') || '',
    error: q.get('error') || h.get('error') || '',
    error_description: q.get('error_description') || h.get('error_description') || ''
  };
  fetch('__SESSION__', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  }).then(function (r) { return r.json(); }).then(function () {
    document.getElementById('s').textContent = payload.error
      ? 'Sign-in failed. Return to VOIDAI.'
      : 'Signed in. You can close this tab.';
  }).catch(function () {
    document.getElementById('s').textContent = 'Could not reach VOIDAI.';
  });
})();
</script>
</body></html>
"""


def pkce_pair():
    """Return a PKCE verifier and its S256 challenge."""
    verifier = secrets.token_urlsafe(64)[:96]
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
    return verifier, challenge


def authorize_url(base_url, redirect_to, challenge, provider="github"):
    query = urllib.parse.urlencode({
        "provider": provider,
        "redirect_to": redirect_to,
        "code_challenge": challenge,
        "code_challenge_method": "s256",
    })
    return base_url.rstrip("/") + "/auth/v1/authorize?" + query


class _CallbackHandler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def _send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] != self.server.callback_path:
            self._send(404, b"not found", "text/plain; charset=utf-8")
            return
        page = _PAGE.replace("__SESSION__", self.server.session_path).encode("utf-8")
        self._send(200, page, "text/html; charset=utf-8")

    def do_POST(self):
        if self.path != self.server.session_path:
            self._send(404, b"not found", "text/plain; charset=utf-8")
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        raw = self.rfile.read(min(length, 65536)) if length > 0 else b""
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except ValueError:
            payload = {}
        if isinstance(payload, dict):
            self.server.result = payload
            self.server.done.set()
        self._send(200, b'{"ok":true}', "application/json")


def _serve(server):
    while not server.stopping.is_set():
        try:
            server.handle_request()
        except OSError:
            break


def _post(url, anon_key, body, timeout):
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers={
            "apikey": anon_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:240]
        if "Unregistered API key" in detail:
            raise SignInError(
                "this build carries a Supabase key the project does not recognise, "
                "so nobody can sign in; set SUPABASE_ANON_KEY for %s" % url.split("/auth/")[0]
            )
        raise SignInError("Supabase rejected the sign-in (%s): %s" % (exc.code, detail))
    except urllib.error.URLError as exc:
        raise SignInError("cannot reach Supabase: %s" % exc.reason)
    except ValueError:
        raise SignInError("Supabase returned an unreadable session")
    if not isinstance(data, dict) or not data.get("access_token"):
        raise SignInError("Supabase returned no access token")
    return data


def exchange_code(base_url, anon_key, code, verifier, timeout=20):
    """Exchange a PKCE authorization code for a Supabase session."""
    return _post(
        base_url.rstrip("/") + "/auth/v1/token?grant_type=pkce",
        anon_key,
        {"auth_code": code, "code_verifier": verifier},
        timeout,
    )


def refresh_session(refresh_token, base_url=None, anon_key=None, timeout=20):
    """Refresh an expired Supabase session and return it with an expiry stamp."""
    base = (base_url or config.supabase_url()).rstrip("/")
    key = anon_key or config.supabase_anon_key()
    data = _post(
        base + "/auth/v1/token?grant_type=refresh_token",
        key,
        {"refresh_token": refresh_token},
        timeout,
    )
    return _session_from(data, base, key, timeout)


def account_label(base_url, anon_key, access_token, timeout=10):
    """Return the GitHub account name or email for a session, or ''."""
    request = urllib.request.Request(
        base_url.rstrip("/") + "/auth/v1/user",
        headers={"apikey": anon_key, "Authorization": "Bearer " + access_token},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            user = json.loads(response.read().decode("utf-8") or "{}")
    except (urllib.error.HTTPError, urllib.error.URLError, ValueError, OSError):
        return ""
    if not isinstance(user, dict):
        return ""
    meta = user.get("user_metadata") or {}
    for candidate in (
        meta.get("user_name"), meta.get("preferred_username"), meta.get("name"),
        user.get("email"),
    ):
        if candidate:
            return str(candidate)
    return ""


def _session_from(data, base_url, anon_key, timeout=10):
    access = str(data.get("access_token") or "")
    try:
        expires_in = int(data.get("expires_in") or 0)
    except (TypeError, ValueError):
        expires_in = 0
    return {
        "access_token": access,
        "refresh_token": str(data.get("refresh_token") or ""),
        "expires_in": expires_in,
        "expires_at": int(time.time()) + expires_in if expires_in else 0,
        "account": account_label(base_url, anon_key, access, timeout) if access else "",
    }


def login(base_url=None, anon_key=None, timeout=180, out=print, opener=None, provider="github"):
    """Open GitHub sign-in and return a Supabase session dict.

    ``opener`` receives the authorize URL; the default opens the system browser.
    The loopback server accepts one POST to its nonce path and then stops.
    """
    base = (base_url or config.supabase_url()).rstrip("/")
    key = anon_key or config.supabase_anon_key()
    server = HTTPServer(("127.0.0.1", 0), _CallbackHandler)
    server.timeout = 0.2
    nonce = secrets.token_urlsafe(18)
    server.callback_path = "/%s/callback" % nonce
    server.session_path = "/%s/session" % nonce
    server.result = None
    server.done = threading.Event()
    server.stopping = threading.Event()
    port = server.server_address[1]
    redirect_to = "http://127.0.0.1:%d%s" % (port, server.callback_path)
    verifier, challenge = pkce_pair()
    url = authorize_url(base, redirect_to, challenge, provider)
    worker = threading.Thread(target=_serve, args=(server,), daemon=True)
    worker.start()
    try:
        out("Opening GitHub sign-in in your browser.")
        out("If nothing opens, visit: " + url)
        try:
            (opener or webbrowser.open)(url)
        except Exception:
            out("The browser could not be opened; use the link above.")
        if not server.done.wait(timeout):
            raise SignInError(
                "sign-in timed out; allow http://127.0.0.1:%d in Supabase "
                "Authentication -> URL Configuration -> Redirect URLs" % port
            )
    finally:
        server.stopping.set()
        server.server_close()
        worker.join(timeout=1)

    payload = server.result or {}
    if payload.get("error"):
        raise SignInError("%s: %s" % (
            payload.get("error"), payload.get("error_description") or "GitHub refused the request",
        ))
    if payload.get("access_token"):
        data = {
            "access_token": payload.get("access_token"),
            "refresh_token": payload.get("refresh_token") or "",
            "expires_in": payload.get("expires_in") or 0,
        }
        return _session_from(data, base, key)
    if payload.get("code"):
        return _session_from(exchange_code(base, key, payload["code"], verifier), base, key)
    raise SignInError("sign-in returned no session")


def save_session(session):
    return config.save_supabase_session(
        access_token=session.get("access_token") or "",
        refresh_token=session.get("refresh_token") or "",
        expires_at=session.get("expires_at") or 0,
        account=session.get("account") or "",
    )


def sign_out():
    config.clear_supabase_session()


def session():
    return config.session()


def status():
    values = config.session()
    return {
        "signed_in": bool(values["access_token"]),
        "account": values["account"],
        "expires_at": values["expires_at"],
        "refreshable": bool(values["refresh_token"]),
    }


def expired(skew=120):
    """True when the stored access token is missing or about to expire."""
    values = config.session()
    if not values["access_token"]:
        return True
    if not values["expires_at"]:
        return False
    return values["expires_at"] - skew <= int(time.time())
