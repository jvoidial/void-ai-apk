"""Client for a VOIDASI compute node.

A node is a small HTTP service on a device, such as the phone app or a Termux
session, that runs a fixed set of jobs. The contract is documented in
docs/COMPUTE_NODE.md and implemented by voidai.node_server.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

TERMINAL_STATES = ("done", "failed")
KINDS = ("selftest", "train-cpu", "build")


class NodeError(RuntimeError):
    pass


def _call(endpoint: str, path: str, method: str = "GET", payload: dict | None = None,
          token: str | None = None, timeout: float = 10.0) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(endpoint.rstrip("/") + path, data=data, method=method)
    request.add_header("Accept", "application/json")
    if data is not None:
        request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:300]
        raise NodeError("%s %s -> %s %s" % (method, path, exc.code, detail))
    except urllib.error.URLError as exc:
        raise NodeError("%s %s unreachable: %s" % (method, path, exc.reason))
    return json.loads(body) if body.strip() else {}


def probe(endpoint: str, token: str | None = None, timeout: float = 5.0) -> dict:
    return _call(endpoint, "/health", token=token, timeout=timeout)


def submit(endpoint: str, kind: str, params: dict | None = None, token: str | None = None) -> dict:
    if kind not in KINDS:
        raise NodeError("unknown kind %r; the contract allows %s" % (kind, ", ".join(KINDS)))
    return _call(endpoint, "/jobs", method="POST", payload={"kind": kind, "params": params or {}}, token=token)


def status(endpoint: str, job_id: str, token: str | None = None) -> dict:
    return _call(endpoint, "/jobs/%s" % job_id, token=token)


def log(endpoint: str, job_id: str, token: str | None = None) -> str:
    report = _call(endpoint, "/jobs/%s/log" % job_id, token=token)
    return report.get("log", "")


def wait(endpoint: str, job_id: str, token: str | None = None, interval: float = 1.0,
         timeout: float = 60.0) -> dict:
    deadline = time.monotonic() + timeout
    while True:
        report = status(endpoint, job_id, token)
        if report.get("state") in TERMINAL_STATES:
            return report
        if time.monotonic() >= deadline:
            return report
        time.sleep(interval)


def manifest(endpoint: str, job_id: str, token: str | None = None) -> dict:
    return _call(endpoint, "/jobs/%s/manifest" % job_id, token=token)


def text_manifest(data: dict) -> str:
    lines = [
        "BUILD MANIFEST",
        "- job: %s (%s)" % (data.get("job", "?"), data.get("state", "?")),
        "- base: %s (%s, %s)" % (data.get("base", "?"), data.get("base_model", "?"), data.get("license", "?")),
        "- output: %s" % data.get("output", "?"),
        "- files: %d, %d bytes" % (len(data.get("files", [])), data.get("total_bytes", 0)),
        "- manifest sha256: %s" % data.get("manifest_sha256", "?"),
    ]
    for item in data.get("files", [])[:20]:
        lines.append("  - %s/%s (%d bytes)" % (item["root"], item["path"], item["bytes"]))
    return "\n".join(lines)


def text_probe(data: dict) -> str:
    lines = ["COMPUTE NODE", "- node: %s" % data.get("node", "unknown")]
    lines.append("- torch: %s" % ("yes" if data.get("torch") else "no"))
    lines.append("- cuda: %s" % ("yes" if data.get("cuda") else "no"))
    lines.append("- cores: %s" % data.get("cores", "?"))
    lines.append("- busy: %s" % ("yes" if data.get("busy") else "no"))
    lines.append("- kinds: %s" % ", ".join(data.get("kinds", [])))
    return "\n".join(lines)


def text_job(data: dict) -> str:
    lines = ["JOB %s" % data.get("id", "?"), "- kind: %s" % data.get("kind", "?"), "- state: %s" % data.get("state", "?")]
    if data.get("returncode") is not None:
        lines.append("- exit: %s" % data["returncode"])
    if data.get("log_tail"):
        lines.extend(["- log:", data["log_tail"].rstrip()])
    return "\n".join(lines)
