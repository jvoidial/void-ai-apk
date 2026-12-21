"""Reference VOIDASI compute node.

Serves the contract in docs/COMPUTE_NODE.md over HTTP. Jobs come from a fixed
allowlist and run one at a time; no request can supply a command string, a shell
fragment, or a path outside the node workdir.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import ownmodel

ROOT = Path(__file__).resolve().parents[2]
KINDS = ("selftest", "train-cpu", "build")
LOG_TAIL = 2000


class NodeRequestError(ValueError):
    pass


def _int(params: dict, name: str, low: int, high: int, default: int) -> int:
    raw = params.get(name, default)
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise NodeRequestError("%s must be an integer" % name)
    if not low <= value <= high:
        raise NodeRequestError("%s must be between %d and %d" % (name, low, high))
    return value


def _float(params: dict, name: str, low: float, high: float, default: float) -> float:
    raw = params.get(name, default)
    try:
        value = float(raw)
    except (TypeError, ValueError):
        raise NodeRequestError("%s must be a number" % name)
    if not low <= value <= high:
        raise NodeRequestError("%s must be between %s and %s" % (name, low, high))
    return value


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _path(params: dict, name: str, workdir: Path, default: str) -> str:
    raw = str(params.get(name) or default)
    candidate = Path(raw) if os.path.isabs(raw) else workdir / raw
    candidate = candidate.resolve()
    if candidate != workdir and workdir not in candidate.parents:
        raise NodeRequestError("%s must stay inside the node workdir" % name)
    return str(candidate)


def command_for(kind: str, params: dict, workdir: str | Path) -> tuple[list[str], str]:
    """Return the command and PYTHONPATH for a whitelisted job."""
    workdir = Path(workdir).resolve()
    pythonpath = str(workdir / "python-src")
    if kind == "selftest":
        return [sys.executable, "-m", "voidai.cli", "own-model", "fit", "--json"], pythonpath
    if kind == "train-cpu":
        steps = _int(params, "steps", 1, 5000, 40)
        seq = _int(params, "seq", 128, 2048, 512)
        return [
            sys.executable,
            "scripts/train_cpu_lora.py",
            "--train", _path(params, "train", workdir, "training/data/v2/train.jsonl"),
            "--val", _path(params, "val", workdir, "training/data/v2/val.jsonl"),
            "--output", _path(params, "output", workdir, "dist/node-run"),
            "--max-steps", str(steps),
            "--max-seq-length", str(seq),
            "--save-steps", str(max(1, steps // 2)),
            "--eval-steps", str(max(1, steps // 2)),
        ], pythonpath
    if kind == "build":
        base = str(params.get("base") or "astra")
        if base not in ownmodel.BASE_MODELS:
            raise NodeRequestError("unknown base %r; choose from %s" % (base, ", ".join(sorted(ownmodel.BASE_MODELS))))
        command = [
            sys.executable,
            "training/train_qlora.py",
            "--base-model", ownmodel.BASE_MODELS[base]["id"],
            "--train", _path(params, "train", workdir, "training/data/v2/train.jsonl"),
            "--val", _path(params, "val", workdir, "training/data/v2/val.jsonl"),
            "--output", _path(params, "output", workdir, "dist/voidai-%s" % base),
            "--epochs", str(_float(params, "epochs", 0.1, 5.0, 2.0)),
            "--max-seq-length", str(_int(params, "seq", 128, 8192, 2048)),
            "--batch-size", str(_int(params, "batch_size", 1, 16, 1)),
            "--grad-accum", str(_int(params, "grad_accum", 1, 64, 8)),
            "--save-steps", str(_int(params, "save_steps", 1, 10000, 25)),
            "--eval-steps", str(_int(params, "eval_steps", 1, 10000, 50)),
        ]
        if params.get("merge", True):
            command.append("--merge")
        if "max_steps" in params:
            command.extend(["--max-steps", str(_int(params, "max_steps", 1, 100000, 300))])
        hub_model_id = str(params.get("hub_model_id") or "").strip()
        if hub_model_id:
            if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", hub_model_id):
                raise NodeRequestError("hub_model_id must look like owner/name")
            command.extend(["--hub-model-id", hub_model_id])
            if params.get("hub_public"):
                command.append("--hub-public")
        if params.get("dry_run"):
            command.append("--dry-run")
        return command, pythonpath
    raise NodeRequestError("unknown kind %r" % kind)


class NodeState:
    def __init__(self, workdir: Path, token: str | None, log_dir: Path | None = None):
        self.workdir = workdir
        self.token = token
        self.log_dir = log_dir or (workdir / "dist" / "node-logs")
        self.jobs: dict[str, dict] = {}
        self.lock = threading.Lock()
        self.busy = False

    def start(self, kind: str, params: dict) -> dict:
        command, pythonpath = command_for(kind, params, self.workdir)
        with self.lock:
            if self.busy:
                raise NodeRequestError("node is busy with another job")
            job_id = uuid.uuid4().hex[:12]
            job = {
                "id": job_id,
                "kind": kind,
                "params": params,
                "state": "running",
                "returncode": None,
                "command": command,
            }
            self.jobs[job_id] = job
            self.busy = True
        self.log_dir.mkdir(parents=True, exist_ok=True)
        thread = threading.Thread(target=self._run, args=(job, command, pythonpath), daemon=True)
        thread.start()
        return job

    def _run(self, job: dict, command: list[str], pythonpath: str) -> None:
        log_path = self.log_dir / ("%s.log" % job["id"])
        job["log_path"] = str(log_path)
        env = dict(os.environ)
        existing = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = pythonpath + (os.pathsep + existing if existing else "")
        try:
            with log_path.open("w", encoding="utf-8") as handle:
                result = subprocess.run(command, cwd=str(self.workdir), env=env,
                                        stdout=handle, stderr=subprocess.STDOUT)
            job["returncode"] = result.returncode
            job["state"] = "done" if result.returncode == 0 else "failed"
        except Exception as exc:  # launch failure, disk full, missing script
            job["returncode"] = -1
            job["state"] = "failed"
            job["error"] = str(exc)
        finally:
            with self.lock:
                self.busy = False
            if job["kind"] == "build":
                try:
                    self._write_manifest(job)
                except Exception as exc:
                    job["manifest_error"] = str(exc)

    def _write_manifest(self, job: dict) -> None:
        params = job["params"]
        base = params.get("base") or "astra"
        output = Path(job["command"][job["command"].index("--output") + 1])
        files = []
        for root in (output, Path(str(output) + "-merged")):
            if not root.is_dir():
                continue
            for path in sorted(root.rglob("*")):
                if path.is_file():
                    files.append({
                        "root": root.name,
                        "path": str(path.relative_to(root)),
                        "bytes": path.stat().st_size,
                        "sha256": _sha256(path),
                    })
        manifest = {
            "job": job["id"],
            "state": job["state"],
            "base": base,
            "base_model": ownmodel.BASE_MODELS[base]["id"],
            "license": ownmodel.BASE_MODELS[base]["license"],
            "params": params,
            "output": str(output),
            "files": files,
            "total_bytes": sum(item["bytes"] for item in files),
        }
        manifest["manifest_sha256"] = hashlib.sha256(
            json.dumps(manifest, sort_keys=True).encode()
        ).hexdigest()
        path = self.log_dir / ("%s.manifest.json" % job["id"])
        path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        job["manifest_path"] = str(path)

    def tail(self, job: dict) -> str:
        path = job.get("log_path")
        if not path or not Path(path).is_file():
            return ""
        text = Path(path).read_text(encoding="utf-8", errors="replace")
        return text[-LOG_TAIL:]

    def public(self, job: dict, include_log: bool = True) -> dict:
        report = {key: job[key] for key in ("id", "kind", "state", "returncode")}
        if include_log:
            report["log_tail"] = self.tail(job)
        return report


def _handler(state: NodeState):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def _authorised(self) -> bool:
            if not state.token:
                return True
            header = self.headers.get("Authorization", "")
            return header == "Bearer " + state.token

        def _send(self, code: int, payload: dict) -> None:
            body = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _guard(self) -> bool:
            if not self._authorised():
                self._send(401, {"error": "missing or wrong bearer token"})
                return False
            return True

        def do_GET(self):
            if not self._guard():
                return
            path = self.path.split("?")[0].rstrip("/")
            if path == "/health":
                self._send(200, {
                    "ok": True,
                    "node": "voidai",
                    "torch": _has_torch(),
                    "cuda": _has_cuda(),
                    "cores": os.cpu_count() or 1,
                    "busy": state.busy,
                    "kinds": list(KINDS),
                })
                return
            if path == "/jobs":
                with state.lock:
                    jobs = [state.public(job, include_log=False) for job in state.jobs.values()]
                self._send(200, {"jobs": jobs})
                return
            if path.startswith("/jobs/"):
                parts = path.split("/")
                job = state.jobs.get(parts[2])
                if job is None:
                    self._send(404, {"error": "no such job"})
                    return
                if len(parts) == 4 and parts[3] == "log":
                    self._send(200, {"id": job["id"], "log": state.tail(job)})
                    return
                if len(parts) == 4 and parts[3] == "manifest":
                    manifest_path = job.get("manifest_path")
                    if not manifest_path or not Path(manifest_path).is_file():
                        self._send(404, {"error": "no manifest for this job yet"})
                        return
                    self._send(200, json.loads(Path(manifest_path).read_text(encoding="utf-8")))
                    return
                self._send(200, state.public(job))
                return
            self._send(404, {"error": "unknown path"})

        def do_POST(self):
            if not self._guard():
                return
            if self.path.split("?")[0].rstrip("/") != "/jobs":
                self._send(404, {"error": "unknown path"})
                return
            length = int(self.headers.get("Content-Length") or 0)
            try:
                payload = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                self._send(400, {"error": "body is not JSON"})
                return
            try:
                job = state.start(payload.get("kind", ""), payload.get("params") or {})
            except NodeRequestError as exc:
                self._send(409 if "busy" in str(exc) else 400, {"error": str(exc)})
                return
            self._send(202, state.public(job, include_log=False))

    return Handler


def _has_torch() -> bool:
    import importlib.util
    return importlib.util.find_spec("torch") is not None


def _has_cuda() -> bool:
    from voidai import hardware
    return bool(hardware.local()["devices"]["cuda"]["available"])


def make_server(host: str = "127.0.0.1", port: int = 8765, token: str | None = None,
                workdir: str | Path = ROOT) -> ThreadingHTTPServer:
    state = NodeState(Path(workdir).resolve(), token)
    return ThreadingHTTPServer((host, port), _handler(state))
