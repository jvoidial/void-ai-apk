"""Bridge to an external PHB persona service.

The service is optional. When it is not running, callers get a readable error
string instead of an exception, which keeps the CLI and servers usable.
"""

import json
import os
import urllib.error
import urllib.request

from . import config, netsec

PHB_URL = os.environ.get("PHB_API_URL", "http://localhost:8000").rstrip("/")
PHB_TOKEN = os.environ.get("PHB_API_TOKEN", "")


def _endpoint():
    try:
        return netsec.validate_base_url(PHB_URL)
    except ValueError:
        return ""


def call_phb_persona(session_id: str, user_text: str, timeout: float = 10.0) -> str:
    endpoint = _endpoint()
    if not endpoint:
        return "[PHB persona error] PHB_API_URL must use HTTPS or loopback HTTP"
    payload = {
        "session_id": str(session_id)[:200],
        "message": str(user_text)[:32000],
        "channel": "voidai",
        "mode": "persona",
    }
    headers = {"Content-Type": "application/json"}
    if PHB_TOKEN:
        headers["Authorization"] = "Bearer " + PHB_TOKEN
    request = urllib.request.Request(
        endpoint + "/api/voidai/persona",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    opener = urllib.request.build_opener(netsec.NoRedirectHandler())
    try:
        with opener.open(request, timeout=timeout) as response:
            data = response.read(32 * 1024 * 1024 + 1)
            if len(data) > 32 * 1024 * 1024:
                return "[PHB persona error] response too large"
            raw = data.decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return "[PHB persona error] status=%s" % exc.code
    except (urllib.error.URLError, TimeoutError) as exc:
        return "[PHB persona unreachable] %s" % getattr(exc, "reason", exc)
    if not raw or not raw.strip():
        return "[PHB persona error] empty response"
    try:
        data = json.loads(raw)
    except ValueError:
        return "[PHB persona error] non-JSON response"
    if isinstance(data, dict):
        return config.redact(data.get("reply", "[PHB persona: no reply field]"))
    return "[PHB persona: unexpected payload]"
