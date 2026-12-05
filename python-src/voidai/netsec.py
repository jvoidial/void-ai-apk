"""Transport safety helpers for SDK and CLI HTTP clients.

These checks are intentionally small and dependency-free. They protect bearer
tokens and the Worker gate key from plaintext transport, cross-origin absolute
URLs, and redirect-based credential forwarding.
"""

import ipaddress
import urllib.error
import urllib.parse
import urllib.request


def is_loopback_host(host):
    host = (host or "").strip().lower()
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def validate_base_url(value, allow_loopback=True):
    """Return a normalized base URL or raise ``ValueError``.

    Remote endpoints must use HTTPS. Plain HTTP is accepted only for loopback
    hosts so local model servers remain usable.
    """
    raw = str(value or "").strip()
    if not raw:
        raise ValueError("base URL is empty")
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("base URL must use http or https")
    if not parsed.hostname:
        raise ValueError("base URL has no host")
    try:
        parsed.port
    except ValueError:
        raise ValueError("base URL has an invalid port")
    if parsed.username or parsed.password:
        raise ValueError("base URL must not contain credentials")
    if parsed.query or parsed.fragment:
        raise ValueError("base URL must not contain a query or fragment")
    if parsed.scheme == "http" and not (allow_loopback and is_loopback_host(parsed.hostname)):
        raise ValueError("HTTPS is required for non-local base URLs")
    return raw.rstrip("/")


def _origin(value):
    parsed = urllib.parse.urlparse(str(value or ""))
    port = parsed.port
    if port is None:
        port = 443 if parsed.scheme == "https" else 80 if parsed.scheme == "http" else None
    return (parsed.scheme, (parsed.hostname or "").lower(), port)


def is_same_origin(left, right):
    return _origin(left) == _origin(right)


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Refuse redirects so Authorization and X-VOID-KEY cannot be forwarded."""

    @staticmethod
    def _reject(req, fp, code, msg, headers):
        raise urllib.error.HTTPError(req.full_url, code, msg, headers, fp)

    http_error_301 = _reject
    http_error_302 = _reject
    http_error_303 = _reject
    http_error_307 = _reject
    http_error_308 = _reject
