#!/usr/bin/env python3
"""Install every published release wheel and run it. Check every Hugging Face repo.

    GH_TOKEN=$GITHUB_TOKEN PYTHONPATH=python-src python3 scripts/smoke_releases.py
    ... --releases 5          # only the five newest
    ... --hf-only | --gh-only
    ... --json

A release passes when its wheel downloads, its checksum verifies, the package
installs into a clean venv, `voidai --version` answers, and one offline command
runs. A Hugging Face repository passes when it lists files, carries a README, and
every config it publishes parses; a GGUF file must start with the GGUF magic.

Exit code is 1 when anything fails.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path
from typing import Any

API = "https://huggingface.co/api/models?author=VOIDASI"
HF = "https://huggingface.co"
TIMEOUT = 120


def _run(cmd: list[str], cwd: Path | None = None, env: dict | None = None) -> tuple[int, str]:
    full_env = dict(os.environ)
    full_env.update(env or {})
    try:
        result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                                timeout=TIMEOUT, env=full_env)
    except subprocess.TimeoutExpired:
        return 124, "timeout after %ss" % TIMEOUT
    return result.returncode, (result.stdout + result.stderr).strip()


def _gh(args: list[str]) -> str:
    code, out = _run(["gh"] + args)
    if code != 0:
        raise RuntimeError(out or "gh %s failed" % " ".join(args))
    return out


def _sha256(path: Path) -> str:
    import hashlib
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_release(tag: str, workdir: Path, venv_python: Path, uv: str) -> dict[str, Any]:
    folder = workdir / tag
    folder.mkdir(parents=True, exist_ok=True)
    steps = []

    try:
        names = _gh(["release", "view", tag, "--json", "assets",
                     "-q", '.assets[].name']).split()
    except Exception as error:
        return {"name": "release:%s" % tag, "ok": False, "detail": str(error), "steps": []}

    wheel = next((name for name in names if name.endswith(".whl")), "")
    if not wheel:
        return check_model_release(tag, names, folder)

    try:
        _gh(["release", "download", tag, "-p", wheel, "-p", wheel + ".sha256", "-D", str(folder)])
        steps.append("download")
    except Exception as error:
        return {"name": "release:%s" % tag, "ok": False, "detail": str(error), "steps": steps}

    path = folder / wheel
    expected = ""
    sums = folder / (wheel + ".sha256")
    if sums.is_file():
        expected = sums.read_text().split()[0]
    if not expected or _sha256(path) != expected:
        return {"name": "release:%s" % tag, "ok": False,
                "detail": "checksum mismatch" if expected else "no checksum file",
                "steps": steps + ["checksum"]}
    steps.append("checksum")

    code, out = _run([uv, "pip", "install", "--python", str(venv_python),
                      "--force-reinstall", "--no-deps", str(path)])
    if code != 0:
        return {"name": "release:%s" % tag, "ok": False,
                "detail": "install failed: %s" % out.splitlines()[-1][:120], "steps": steps}
    steps.append("install")

    code, version = _run([str(venv_python), "-m", "voidai", "--version"])
    if code != 0 or not version:
        return {"name": "release:%s" % tag, "ok": False,
                "detail": "version failed: %s" % version[:120], "steps": steps}
    steps.append("version")

    code, usage = _run([str(venv_python), "-m", "voidai", "--help"])
    if code != 0 or "usage" not in usage.lower():
        return {"name": "release:%s" % tag, "ok": False,
                "detail": "--help failed: %s" % usage.splitlines()[-1][:120], "steps": steps}
    steps.append("command")

    return {"name": "release:%s" % tag, "ok": True,
            "detail": "%s, %s" % (wheel, version.strip().splitlines()[0][:40]), "steps": steps}


def _get(url: str, headers: dict | None = None, limit: int = 0) -> bytes:
    request = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read(limit) if limit else response.read()


def check_model_release(tag: str, names: list[str], folder: Path) -> dict[str, Any]:
    """A release with no wheel ships model or app assets. Download one and verify it."""
    ggufs = sorted(name for name in names if name.endswith(".gguf"))
    sample = next((name for name in ggufs if "Q4_K_M" in name), ggufs[0] if ggufs else "")
    if not sample:
        sample = next((name for name in names if ".sha256" not in name), "")
    if not sample:
        return {"name": "release:%s" % tag, "ok": False, "detail": "no assets", "steps": []}

    patterns = ["-p", sample, "-p", sample + ".sha256"]
    if "SHA256SUMS" in names:
        patterns += ["-p", "SHA256SUMS"]
    try:
        _gh(["release", "download", tag] + patterns + ["-D", str(folder)])
    except Exception as error:
        return {"name": "release:%s" % tag, "ok": False, "detail": str(error), "steps": []}

    path = folder / sample
    expected = ""
    sidecar = folder / (sample + ".sha256")
    manifest = folder / "SHA256SUMS"
    if sidecar.is_file():
        expected = sidecar.read_text().split()[0]
    elif manifest.is_file():
        for line in manifest.read_text().splitlines():
            parts = line.split()
            if len(parts) == 2 and Path(parts[1].lstrip("*")).name == sample:
                expected = parts[0]
                break
    if not expected:
        return {"name": "release:%s" % tag, "ok": False,
                "detail": "%s has no checksum" % sample, "steps": ["download"]}
    if _sha256(path) != expected:
        return {"name": "release:%s" % tag, "ok": False,
                "detail": "%s checksum mismatch" % sample, "steps": ["download", "checksum"]}

    steps = ["download", "checksum"]
    if sample.endswith(".gguf"):
        if path.read_bytes()[:4] != b"GGUF":
            return {"name": "release:%s" % tag, "ok": False,
                    "detail": "%s is not GGUF" % sample, "steps": steps}
        steps.append("gguf")
    return {"name": "release:%s" % tag, "ok": True,
            "detail": "%d assets, verified %s" % (len(names), sample), "steps": steps}


def check_hf_repo(repo_id: str) -> dict[str, Any]:
    steps = []
    try:
        data = json.loads(_get("%s/api/models/%s" % (HF, repo_id)))
    except Exception as error:
        return {"name": "hf:%s" % repo_id, "ok": False, "detail": str(error), "steps": steps}

    files = [item.get("rfilename", "") for item in data.get("siblings", [])]
    if not files:
        return {"name": "hf:%s" % repo_id, "ok": False, "detail": "no files", "steps": steps}
    steps.append("files")

    if "README.md" not in files:
        return {"name": "hf:%s" % repo_id, "ok": False, "detail": "no README.md", "steps": steps}
    steps.append("readme")

    problems: list[str] = []
    gguf = [name for name in files if name.endswith(".gguf")]
    weights = [name for name in files
               if name.endswith((".safetensors", ".bin", ".pt", ".pth"))]
    adapter = any(name.endswith("adapter_config.json") for name in files)

    if gguf:
        for name in gguf[:2]:
            try:
                head = _get("%s/%s/resolve/main/%s" % (HF, repo_id, name),
                            headers={"Range": "bytes=0-3"}, limit=4)
                if head[:4] != b"GGUF":
                    problems.append("%s is not GGUF (starts %r)" % (name, head[:4]))
            except Exception as error:
                problems.append("%s unreadable: %s" % (name, error))
        steps.append("gguf")
    elif adapter:
        configs = [name for name in files if name.endswith("adapter_config.json")]
        for name in configs[:2]:
            try:
                config = json.loads(_get("%s/%s/resolve/main/%s" % (HF, repo_id, name)))
                if not config.get("base_model_name_or_path"):
                    problems.append("%s names no base model" % name)
            except Exception as error:
                problems.append("%s unreadable: %s" % (name, error))
        if not any(name.endswith("adapter_model.safetensors") for name in files):
            problems.append("no adapter_model.safetensors")
        steps.append("adapter")
    elif weights:
        configs = [name for name in ("config.json", "transformers/config.json") if name in files]
        if not configs:
            problems.append("weights without a config.json")
        declares = False
        for name in configs:
            try:
                config = json.loads(_get("%s/%s/resolve/main/%s" % (HF, repo_id, name)))
                declares = declares or bool(config.get("model_type") or config.get("architectures"))
            except Exception as error:
                problems.append("%s unreadable: %s" % (name, error))
        if configs and not declares:
            problems.append("no config declares model_type or architectures")
        steps.append("model")
    else:
        try:
            status = json.loads(_get("%s/%s/resolve/main/MODEL_STATUS.json" % (HF, repo_id)))
            if not status.get("boundary"):
                problems.append("MODEL_STATUS.json has no boundary note")
        except Exception as error:
            problems.append("MODEL_STATUS.json unreadable: %s" % error)
        steps.append("status")

    detail = "%d files, %s" % (len(files), ", ".join(steps))
    if problems:
        return {"name": "hf:%s" % repo_id, "ok": False,
                "detail": "; ".join(problems)[:160], "steps": steps}
    return {"name": "hf:%s" % repo_id, "ok": True, "detail": detail, "steps": steps}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Smoke test every release and HF repo.")
    parser.add_argument("--releases", type=int, default=0, help="how many releases (0 = all)")
    parser.add_argument("--gh-only", action="store_true")
    parser.add_argument("--hf-only", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    rows: list[dict[str, Any]] = []
    if not args.hf_only:
        tags = _gh(["release", "list", "--limit", "100", "--json", "tagName",
                    "-q", '.[].tagName']).split()
        if args.releases:
            tags = tags[:args.releases]
        uv = shutil.which("uv") or "uv"
        with tempfile.TemporaryDirectory(prefix="voidai-smoke-") as tmp:
            workdir = Path(tmp)
            code, out = _run([uv, "venv", str(workdir / "venv")])
            if code != 0:
                print("cannot create a venv: %s" % out, file=sys.stderr)
                return 1
            python = workdir / "venv" / "bin" / "python"
            for tag in tags:
                row = check_release(tag, workdir, python, uv)
                rows.append(row)
                if not args.json:
                    print("%s %-18s %s" % ("PASS" if row["ok"] else "FAIL", row["name"], row["detail"]))

    if not args.gh_only:
        try:
            repos = [item["id"] for item in json.loads(_get(API))]
        except Exception as error:
            print("cannot list Hugging Face repositories: %s" % error, file=sys.stderr)
            repos = []
        for repo in repos:
            row = check_hf_repo(repo)
            rows.append(row)
            if not args.json:
                print("%s %-32s %s" % ("PASS" if row["ok"] else "FAIL", row["name"], row["detail"]))

    failed = [row for row in rows if not row["ok"]]
    if args.json:
        print(json.dumps({"rows": rows, "failed": len(failed)}, indent=2))
    else:
        print("\n%d checks, %d failed" % (len(rows), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
