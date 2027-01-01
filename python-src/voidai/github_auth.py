"""GitHub OAuth device-flow login for the VOIDAI CLI.

The device flow prints a short code, waits for the user to approve it in a
browser, and stores the resulting token outside the repository with owner-only
permissions. The token is never printed.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from . import config

DEVICE_CODE_URL = "https://github.com/login/device/code"
TOKEN_URL = "https://github.com/login/oauth/access_token"
DEFAULT_SCOPE = "repo"
USER_AGENT = "voidai-cli"


class GitHubAuthError(RuntimeError):
    """Raised when GitHub rejects or abandons the device-flow request."""


def token_path() -> Path:
    return config.config_path().parent / "github_token"


def _require_auth_url(url: str) -> str:
    parsed = urlparse(url)
    if not parsed.netloc:
        raise GitHubAuthError("GitHub auth URL must be absolute")
    if parsed.scheme == "https":
        return url
    if parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1", "::1"):
        return url
    raise GitHubAuthError("GitHub auth URL must use HTTPS")


class _AuthRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _require_auth_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_OPENER = build_opener(_AuthRedirectHandler())


def _post_form(url: str, values: dict[str, str], timeout: float = 30) -> dict:
    url = _require_auth_url(url)
    body = urlencode(values).encode("utf-8")
    request = Request(
        url,
        data=body,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )
    try:
        with _OPENER.open(request, timeout=timeout) as response:  # nosec B310 - HTTPS checked above and in redirects
            raw = response.read().decode("utf-8", "replace")
    except HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        raise GitHubAuthError("GitHub returned HTTP %s" % exc.code) from exc
    except URLError as exc:
        raise GitHubAuthError("cannot reach GitHub: %s" % exc.reason) from exc
    try:
        payload = json.loads(raw)
    except ValueError as exc:
        raise GitHubAuthError("GitHub returned a non-JSON response") from exc
    if not isinstance(payload, dict):
        raise GitHubAuthError("GitHub returned an unexpected response")
    return payload


def request_device_code(
    client_id: str,
    scope: str = DEFAULT_SCOPE,
    url: str = DEVICE_CODE_URL,
    timeout: float = 30,
) -> dict:
    if not client_id.strip():
        raise GitHubAuthError("a GitHub OAuth client id is required")
    payload = _post_form(url, {"client_id": client_id.strip(), "scope": scope}, timeout=timeout)
    if payload.get("error"):
        raise GitHubAuthError(str(payload.get("error_description") or payload["error"]))
    if not payload.get("device_code") or not payload.get("user_code"):
        raise GitHubAuthError("GitHub did not return a device code")
    return payload


def poll_for_token(
    client_id: str,
    device_code: str,
    interval: int = 5,
    expires_in: int = 900,
    url: str = TOKEN_URL,
    timeout: float = 30,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> str:
    deadline = clock() + max(1, int(expires_in))
    wait = max(1, int(interval))
    while clock() < deadline:
        payload = _post_form(
            url,
            {
                "client_id": client_id.strip(),
                "device_code": device_code,
                "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
            },
            timeout=timeout,
        )
        token = payload.get("access_token")
        if token:
            return str(token)
        error = str(payload.get("error") or "")
        if error == "authorization_pending":
            sleep(wait)
            continue
        if error == "slow_down":
            wait += 5
            sleep(wait)
            continue
        if error == "expired_token":
            raise GitHubAuthError("the device code expired before approval")
        if error == "access_denied":
            raise GitHubAuthError("GitHub authorization was denied")
        if error:
            raise GitHubAuthError(str(payload.get("error_description") or error))
        raise GitHubAuthError("GitHub did not return an access token")
    raise GitHubAuthError("the device code expired before approval")


def save_token(token: str, path: Path | None = None) -> Path:
    value = token.strip()
    if not value:
        raise GitHubAuthError("refusing to save an empty GitHub token")
    target = Path(path) if path else token_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(target.parent, 0o700)
    except OSError:
        pass
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text(value + "\n", encoding="utf-8")
    try:
        os.chmod(temporary, 0o600)
    except OSError:
        pass
    temporary.replace(target)
    return target


def load_token(path: Path | None = None) -> str:
    target = Path(path) if path else token_path()
    try:
        return target.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def status(path: Path | None = None) -> dict:
    target = Path(path) if path else token_path()
    return {"path": str(target), "token_set": bool(load_token(target))}


def logout(path: Path | None = None) -> bool:
    target = Path(path) if path else token_path()
    try:
        target.unlink()
        return True
    except FileNotFoundError:
        return False


def device_login(
    client_id: str,
    scope: str = DEFAULT_SCOPE,
    path: Path | None = None,
    out: Callable[[str], None] = print,
    sleep: Callable[[float], None] = time.sleep,
    device_url: str = DEVICE_CODE_URL,
    token_url: str = TOKEN_URL,
) -> Path:
    payload = request_device_code(client_id, scope=scope, url=device_url)
    verification = payload.get("verification_uri") or payload.get("verification_uri_complete") or ""
    code = payload["user_code"]
    out("Open %s and enter code: %s" % (verification or "https://github.com/login/device", code))
    token = poll_for_token(
        client_id,
        str(payload["device_code"]),
        interval=int(payload.get("interval") or 5),
        expires_in=int(payload.get("expires_in") or 900),
        url=token_url,
        sleep=sleep,
    )
    saved = save_token(token, path)
    out("GitHub token saved to %s (0600)." % saved)
    return saved
