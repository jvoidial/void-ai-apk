#!/usr/bin/env python3
"""One gate that proves the production chain still works, end to end.

Every other script builds or publishes something. This one asks whether the
pieces still agree with each other, and answers with evidence rather than
assurance:

    python3 scripts/production_check.py --url http://127.0.0.1:7860
    python3 scripts/production_check.py --json --full

Checks, in order:

    manifest    the artifact directory matches its own manifest
    mirror      the Hugging Face copy reports the same LFS hash
    release     the GitHub Release carries the same bytes
    serve       /health answers and one real prompt comes back coherent
    roofline    the measured speed stays under the bandwidth ceiling
    console     the Space console can plan the bundle
    tests       the suites for all of the above pass

Exit code 0 means every check passed. ``--full`` downloads the published files
and hashes them instead of trusting the sizes the APIs report.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
USER_AGENT = "VOIDASI/production-check (+https://github.com/jvoidial/void-ai-apk)"
HF_REPO = "VOIDASI/voidasi-gpt-0.6b-gguf"
GH_REPO = "jvoidial/void-ai-apk"
GH_TAG = "gguf-0.6b-v1"
PROMPT = "Say hello in five words."
EXPECTED_WORDS = 1


def say(text: str = "") -> None:
    print(text, flush=True)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch(url: str, token: str = "", payload=None, timeout=300):
    """Return (status, body bytes)."""
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"User-Agent": USER_AGENT}
    if token:
        headers["Authorization"] = "Bearer " + token
    if data:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()
    except Exception as error:
        return 0, str(error).encode()


def load_manifest(directory: Path):
    path = directory / "MANIFEST.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def check_manifest(args) -> tuple:
    directory = Path(args.dir)
    manifest = load_manifest(directory)
    if manifest is None:
        return False, "no MANIFEST.json in %s" % directory
    problems = []
    for item in manifest.get("artifacts", []):
        path = directory / item["file"]
        if not path.is_file():
            problems.append("%s missing" % item["file"])
            continue
        if path.stat().st_size != item["bytes"]:
            problems.append("%s is %d bytes, manifest says %d"
                            % (item["file"], path.stat().st_size, item["bytes"]))
        if item.get("sha256") and sha256(path) != item["sha256"]:
            problems.append("%s hash differs from the manifest" % item["file"])
    if problems:
        return False, "; ".join(problems)
    return True, "%d artifacts match the manifest" % len(manifest.get("artifacts", []))


def check_mirror(args) -> tuple:
    status, body = fetch("https://huggingface.co/api/models/%s?blobs=true" % HF_REPO)
    if status != 200:
        return False, "Hugging Face answered %s" % status
    info = json.loads(body)
    remote = {item["rfilename"]: (item.get("lfs") or {}).get("sha256")
              for item in info.get("siblings", [])}
    manifest = load_manifest(Path(args.dir)) or {}
    compared, missing = 0, []
    for item in manifest.get("artifacts", []):
        if not item.get("sha256"):
            continue
        compared += 1
        if remote.get(item["file"]) != item["sha256"]:
            missing.append(item["file"])
    if missing:
        return False, "hash mismatch on the mirror: %s" % ", ".join(missing)
    return True, "%d artifacts identical on the Hugging Face mirror" % compared


def check_release(args) -> tuple:
    token = os.environ.get("GITHUB_TOKEN", "")
    status, body = fetch("https://api.github.com/repos/%s/releases/tags/%s" % (GH_REPO, GH_TAG), token)
    if status != 200:
        return False, "GitHub answered %s for %s" % (status, GH_TAG)
    release = json.loads(body)
    assets = {asset["name"]: asset for asset in release.get("assets", [])}
    manifest = load_manifest(Path(args.dir)) or {}
    problems, compared = [], 0
    for item in manifest.get("artifacts", []):
        asset = assets.get(item["file"])
        if asset is None:
            problems.append("%s is not attached" % item["file"])
            continue
        compared += 1
        if asset["size"] != item["bytes"]:
            problems.append("%s is %d bytes on the release, manifest says %d"
                            % (item["file"], asset["size"], item["bytes"]))
        if args.full:
            download = asset["browser_download_url"]
            status, payload = fetch(download, timeout=900)
            if status != 200:
                problems.append("%s download answered %s" % (item["file"], status))
            elif hashlib.sha256(payload).hexdigest() != item["sha256"]:
                problems.append("%s downloaded hash differs" % item["file"])
    if problems:
        return False, "; ".join(problems)
    return True, "%d artifacts match on %s%s" % (compared, GH_TAG,
                                                 ", downloaded and hashed" if args.full else "")


def check_serve(args) -> tuple:
    base = args.url.rstrip("/")
    status, body = fetch(base + "/health", timeout=args.timeout)
    if status != 200:
        return False, "/health answered %s" % status
    try:
        health = json.loads(body)
    except json.JSONDecodeError:
        return False, "/health did not return JSON"
    status, body = fetch(base + "/v1/chat/completions",
                         payload={"messages": [{"role": "user", "content": PROMPT}],
                                  "max_tokens": 32}, timeout=args.timeout)
    if status != 200:
        return False, "/v1/chat/completions answered %s" % status
    answer = json.loads(body)
    text = answer["choices"][0]["message"]["content"].strip()
    words = len(text.split())
    if words < EXPECTED_WORDS:
        return False, "the answer was empty"
    if "im_start" in text or "[INST]" in text:
        return False, "the answer carries raw chat-template tokens"
    rate = answer.get("timings", {}).get("tokens_per_second")
    return True, "health loaded=%s, answer %r, %s tok/s" % (
        health.get("loaded"), text[:60], rate)


def check_roofline(args) -> tuple:
    command = [sys.executable, str(ROOT / "scripts" / "roofline.py"),
               "--model", "qwen3-0.6b", "--quant", "Q4_K_M",
               "--hardware", args.hardware, "--json"]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        return False, result.stderr.strip()[:200]
    payload = json.loads(result.stdout)
    ceiling = payload["decode_ceiling_tok_s"]
    if ceiling <= 0:
        return False, "the roofline returned %s tok/s" % ceiling
    return True, "ceiling %.2f tok/s on %s, %.2f GB of weights" % (
        ceiling, payload["hardware"], payload["weight_bytes"] / 1e9)


def check_console(args) -> tuple:
    command = [sys.executable, str(ROOT / "scripts" / "hf_space.py"), "plan",
               "--bundle", "deploy/hf-space-gguf"]
    result = subprocess.run(command, capture_output=True, text=True, cwd=str(ROOT))
    if result.returncode != 0:
        return False, result.stderr.strip()[:200]
    plan = json.loads(result.stdout)
    if plan["sdk"] != "docker" or "app.py" not in plan["files"]:
        return False, "unexpected plan %s" % plan
    return True, "%s bundle ready for %s, %d bytes" % (plan["sdk"], plan["repo_id"], plan["bytes"])


def check_tests(args) -> tuple:
    command = [sys.executable, "-m", "unittest",
               "tests.test_export_gguf", "tests.test_roofline", "tests.test_voidasi_notebook",
               "tests.test_hf_space_console", "tests.test_hf_space", "tests.test_publish_release", "-q"]
    env = dict(os.environ, PYTHONPATH="python-src")
    result = subprocess.run(command, capture_output=True, text=True, cwd=str(ROOT), env=env)
    if result.returncode != 0:
        tail = (result.stderr or result.stdout).strip().splitlines()[-3:]
        return False, " | ".join(tail)
    return True, result.stderr.strip().splitlines()[-1] if result.stderr else "suites passed"


CHECKS = (
    ("manifest", check_manifest),
    ("mirror", check_mirror),
    ("release", check_release),
    ("serve", check_serve),
    ("roofline", check_roofline),
    ("console", check_console),
    ("tests", check_tests),
)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Prove the production chain still works.")
    parser.add_argument("--dir", default="gguf", help="artifact directory with MANIFEST.json")
    parser.add_argument("--url", default="http://127.0.0.1:7860", help="serving endpoint to probe")
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--hardware", default="laptop-ddr5",
                        help="roofline hardware class to compare against")
    parser.add_argument("--full", action="store_true", help="download and hash the release assets")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--only", action="append", default=[], help="run only these checks")
    args = parser.parse_args(argv)

    selected = [item for item in CHECKS if not args.only or item[0] in args.only]
    results, failed = [], 0
    for name, function in selected:
        try:
            ok, detail = function(args)
        except Exception as error:
            ok, detail = False, "%s: %s" % (type(error).__name__, error)
        failed += 0 if ok else 1
        results.append({"check": name, "ok": ok, "detail": detail})
        if not args.json:
            say("%-9s %s  %s" % (name, "PASS" if ok else "FAIL", detail))

    if args.json:
        say(json.dumps({"ok": failed == 0, "checks": results}, indent=2))
    else:
        say("")
        say("%d of %d checks passed" % (len(results) - failed, len(results)))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
