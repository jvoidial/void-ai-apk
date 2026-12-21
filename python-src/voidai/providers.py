"""Connection status for the external services the CLI talks to.

Each probe reads its credential from the environment and reports only the
variable name, never the value. A provider is `configured` when its variable is
set and `reachable` when the API answered.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

HF_BASE = "https://huggingface.co"
GITHUB_BASE = "https://api.github.com"
OPENROUTER_BASE = "https://openrouter.ai/api/v1"
OPENHANDS_BASE = "https://app.all-hands.dev"


def _get(url: str, token: str | None = None, timeout: float = 10.0) -> tuple[int, dict, dict]:
    request = urllib.request.Request(url)
    request.add_header("Accept", "application/json")
    request.add_header("User-Agent", "voidai-cli")
    if token:
        request.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(response.read().decode() or "{}"), dict(response.headers)
    except urllib.error.HTTPError as exc:
        return exc.code, {}, dict(exc.headers or {})
    except (urllib.error.URLError, TimeoutError, ValueError):
        return 0, {}, {}


def huggingface(token: str | None = None, base: str = HF_BASE) -> dict:
    token = token if token is not None else os.environ.get("HF_TOKEN", "")
    if not token:
        return {"provider": "huggingface", "env": "HF_TOKEN", "configured": False,
                "reachable": False, "detail": "HF_TOKEN not set"}
    status, body, _ = _get(base + "/api/whoami-v2", token)
    if status != 200:
        return {"provider": "huggingface", "env": "HF_TOKEN", "configured": True,
                "reachable": False, "detail": "whoami returned %s" % (status or "no response")}
    return {"provider": "huggingface", "env": "HF_TOKEN", "configured": True, "reachable": True,
            "detail": "authenticated as %s" % body.get("name", "?")}


def github(token: str | None = None, repo: str = "jvoidial/void-ai-apk", base: str = GITHUB_BASE) -> dict:
    token = token if token is not None else os.environ.get("GITHUB_TOKEN", "")
    if not token:
        return {"provider": "github", "env": "GITHUB_TOKEN", "configured": False,
                "reachable": False, "detail": "GITHUB_TOKEN not set"}
    status, body, headers = _get(base + "/user", token)
    if status != 200:
        return {"provider": "github", "env": "GITHUB_TOKEN", "configured": True,
                "reachable": False, "detail": "token rejected (%s)" % (status or "no response")}
    login = body.get("login", "?")
    status, repo_body, _ = _get(base + "/repos/" + repo, token)
    if status != 200:
        return {"provider": "github", "env": "GITHUB_TOKEN", "configured": True, "reachable": True,
                "detail": "%s; cannot read %s (%s)" % (login, repo, status)}
    push = bool((repo_body.get("permissions") or {}).get("push"))
    scopes = (headers.get("x-oauth-scopes") or headers.get("X-OAuth-Scopes") or "").strip()
    note = "scopes %s" % scopes if scopes else "no oauth scopes (fine-grained or app token)"
    return {"provider": "github", "env": "GITHUB_TOKEN", "configured": True, "reachable": True,
            "detail": "%s; repo push=%s; %s" % (login, "yes" if push else "no", note)}


def openrouter(token: str | None = None, base: str = OPENROUTER_BASE) -> dict:
    token = token if token is not None else os.environ.get("OPENROUTER_API_KEY", "")
    status, body, _ = _get(base + "/models", timeout=15.0)
    catalog = len(body.get("data") or [])
    if not token:
        return {"provider": "openrouter", "env": "OPENROUTER_API_KEY", "configured": False,
                "reachable": status == 200,
                "detail": "no key; catalog %s" % ("%d models" % catalog if catalog else "unavailable")}
    status, key_body, _ = _get(base + "/key", token)
    if status != 200:
        return {"provider": "openrouter", "env": "OPENROUTER_API_KEY", "configured": True,
                "reachable": False, "detail": "key rejected (%s)" % (status or "no response")}
    data = key_body.get("data") or {}
    return {"provider": "openrouter", "env": "OPENROUTER_API_KEY", "configured": True, "reachable": True,
            "detail": "key ok; usage %s of %s" % (data.get("usage", "?"), data.get("limit", "unlimited"))}


def openhands(token: str | None = None, base: str = OPENHANDS_BASE) -> dict:
    token = token if token is not None else (os.environ.get("OPENHANDS_CLOUD_API_KEY")
                                             or os.environ.get("OPENHANDS_API_KEY") or "")
    base = (base or OPENHANDS_BASE).rstrip("/")
    if not token:
        return {"provider": "openhands", "env": "OPENHANDS_CLOUD_API_KEY", "configured": False,
                "reachable": False, "detail": "OPENHANDS_CLOUD_API_KEY not set"}
    status, body, _ = _get(base + "/api/v1/users/me", token, timeout=12.0)
    if status != 200:
        return {"provider": "openhands", "env": "OPENHANDS_CLOUD_API_KEY", "configured": True,
                "reachable": False, "detail": "users/me returned %s" % (status or "no response")}
    who = body.get("email") or body.get("name") or body.get("login") or "account"
    return {"provider": "openhands", "env": "OPENHANDS_CLOUD_API_KEY", "configured": True,
            "reachable": True, "detail": "authenticated as %s" % who}


def worker(url: str | None = None) -> dict:
    """Probe the deployed Worker, which holds the provider keys in its own secrets."""
    from . import config

    url = url or config.worker_url()
    if not url:
        return {"provider": "worker", "env": "VOIDAI_WORKER_URL", "configured": False,
                "reachable": False, "detail": "VOIDAI_WORKER_URL not set"}
    status, body, _ = _get(url.rstrip("/") + "/health", timeout=15.0)
    if status != 200:
        return {"provider": "worker", "env": "VOIDAI_WORKER_URL", "configured": True,
                "reachable": False, "detail": "health returned %s" % (status or "no response")}
    return {"provider": "worker", "env": "VOIDAI_WORKER_URL", "configured": True, "reachable": True,
            "detail": "v%s via %s; fallback %s" % (body.get("version", "?"), body.get("provider", "?"),
                                                   body.get("fallback", "?"))}


def node(endpoint: str | None = None) -> dict:
    from . import node as node_client

    endpoint = endpoint or os.environ.get("VOIDAI_NODE_ENDPOINT", "http://127.0.0.1:8765")
    token = os.environ.get("VOIDAI_NODE_TOKEN") or None
    try:
        health = node_client.probe(endpoint, token, timeout=5.0)
    except node_client.NodeError as exc:
        return {"provider": "node", "env": "VOIDAI_NODE_ENDPOINT", "configured": bool(endpoint),
                "reachable": False, "detail": "%s: %s" % (endpoint, exc)}
    return {"provider": "node", "env": "VOIDAI_NODE_ENDPOINT", "configured": True, "reachable": True,
            "detail": "%s; %s cores, busy %s" % (endpoint, health.get("cores", "?"), health.get("busy"))}


def report(repo: str = "jvoidial/void-ai-apk", endpoint: str | None = None) -> dict:
    items = [huggingface(), github(repo=repo), openrouter(), openhands(), worker(), node(endpoint)]
    return {
        "providers": items,
        "ready": [item["provider"] for item in items if item["configured"] and item["reachable"]],
        "blocked": [item["provider"] for item in items if not (item["configured"] and item["reachable"])],
    }


def text(data: dict) -> str:
    lines = ["PROVIDER STATUS"]
    for item in data["providers"]:
        mark = "ok  " if item["configured"] and item["reachable"] else "gap "
        lines.append("- %s%-12s %s" % (mark, item["provider"], item["detail"]))
    if data["blocked"]:
        lines.append("- blocked: %s" % ", ".join(data["blocked"]))
    return "\n".join(lines)
