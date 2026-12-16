#!/usr/bin/env python3
"""Verify the hosted Workers and every VOIDAI client surface.

This is a read-only check. It does not need a gate key for health and model
listing, and it never prints credentials.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN_WORKER = "https://void-ai-proxy.jacoboliverrevellangel.workers.dev"
ASTRA_WORKER = "https://voidai-gpt.jacoboliverrevellangel.workers.dev"
HF_PROFILE = "https://huggingface.co/VOIDASI"
HF_PROFILE_API = "https://huggingface.co/api/users/VOIDASI/overview"


def get_json(url, timeout):
    request = urllib.request.Request(url, headers={"User-Agent": "VOIDAI-host-check/1"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def command(args):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "python-src")
    return subprocess.run(
        [sys.executable, *args],
        cwd=str(ROOT),
        env=env,
        text=True,
        capture_output=True,
        timeout=60,
    )


def http_check(name, url, timeout):
    try:
        data = get_json(url, timeout)
        return {
            "name": name,
            "ok": True,
            "url": url,
            "status": data.get("status", "ok"),
            "version": data.get("version"),
            "model": data.get("model"),
        }
    except (urllib.error.URLError, ValueError, TimeoutError) as exc:
        return {"name": name, "ok": False, "url": url, "error": str(exc)}


def hf_check(timeout):
    try:
        request = urllib.request.Request(
            HF_PROFILE, headers={"User-Agent": "VOIDAI-host-check/1"}, method="GET"
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status = response.status
        data = get_json(HF_PROFILE_API, timeout)
        return {
            "name": "Hugging Face VOIDASI",
            "ok": status == 200,
            "url": HF_PROFILE,
            "output": "profile reachable; %s public models, %s datasets, %s spaces"
            % (data.get("numModels", "?"), data.get("numDatasets", "?"), data.get("numSpaces", "?")),
        }
    except (urllib.error.URLError, ValueError, TimeoutError) as exc:
        return {"name": "Hugging Face VOIDASI", "ok": False, "url": HF_PROFILE, "error": str(exc)}


def public_key():
    raw = os.environ.get("VOIDAI_KEY") or os.environ.get("VOIDAI_WORKER_KEY")
    if raw:
        return raw
    path = ROOT / "android-app" / "app" / "src" / "main" / "assets" / "index.html"
    try:
        match = re.search(r"var VOIDAI_KEY = '([^']+)'", path.read_text(encoding="utf-8"))
    except OSError:
        return ""
    return match.group(1) if match else ""


def chat_check(name, url, key, timeout):
    body = json.dumps({
        "model": "voidai-gpt",
        "messages": [{"role": "user", "content": "Who are you? Answer in one sentence."}],
        "max_tokens": 60,
        "mode": "fast",
    }).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "X-VOID-KEY": key,
            "User-Agent": "Mozilla/5.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"].strip()
        return {"name": name, "ok": bool(content), "reply": content[:160]}
    except (urllib.error.URLError, ValueError, KeyError, TimeoutError) as exc:
        return {"name": name, "ok": False, "error": str(exc)}


def local_check(name, args, parser=None):
    try:
        result = command(args)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"name": name, "ok": False, "error": str(exc)}
    if result.returncode != 0:
        return {
            "name": name,
            "ok": False,
            "error": (result.stderr or result.stdout).strip()[:500],
        }
    output = result.stdout.strip()
    if parser:
        try:
            parsed = parser(output)
        except (ValueError, KeyError) as exc:
            return {"name": name, "ok": False, "error": str(exc), "output": output[:500]}
        return {"name": name, "ok": True, **parsed}
    return {"name": name, "ok": True, "output": output}


def desktop_parser(output):
    data = json.loads(output)
    connection = data.get("connection", {})
    return {
        "worker_url": connection.get("worker_url"),
        "model": connection.get("model"),
        "gate_key_set": bool(connection.get("gate_key_set")),
    }


def source_checks():
    checks = []
    for name, path in (
        ("android source", ROOT / "android-app"),
        ("ios source", ROOT / "ios-app"),
        ("desktop source", ROOT / "desktop"),
        ("terminal source", ROOT / "terminal"),
    ):
        checks.append({"name": name, "ok": path.is_dir(), "path": str(path.relative_to(ROOT))})
    return checks


def artifact_checks():
    warnings = []
    for name, path in (
        ("Android APK", ROOT / "android-app" / "app" / "build" / "outputs" / "apk"),
        ("iOS IPA", ROOT / "ios-app" / "build"),
        ("desktop archive", ROOT / "desktop" / "dist"),
        ("terminal archive", ROOT / "terminal" / "dist"),
    ):
        if not path.exists():
            warnings.append({"name": name, "path": str(path.relative_to(ROOT))})
    return warnings


def collect(timeout, chat=False):
    checks = [
        http_check("main Worker", MAIN_WORKER + "/health", timeout),
        http_check("Astra Worker", ASTRA_WORKER + "/health", timeout),
        http_check("Astra models", ASTRA_WORKER + "/v1/models", timeout),
        hf_check(timeout),
        local_check("CLI", ["-m", "voidai", "--version"]),
        local_check("BOT CLI", ["-m", "voidai.bot_cli", "--version"]),
        local_check("desktop diagnostic", ["-m", "voidai_desktop", "--check"], desktop_parser),
    ]
    warnings = artifact_checks()
    if chat:
        key = public_key()
        if key:
            checks.append(chat_check(
                "Astra chat", ASTRA_WORKER + "/v1/chat/completions", key, timeout
            ))
            checks.append(chat_check(
                "main chat", MAIN_WORKER + "/voidai-gpt", key, timeout
            ))
        else:
            warnings.append({"name": "hosted chat", "path": "no public app key found"})
    checks.extend(source_checks())
    return {
        "ok": all(check["ok"] for check in checks),
        "endpoints": {"main": MAIN_WORKER, "astra": ASTRA_WORKER},
        "checks": checks,
        "warnings": warnings,
    }


def text_report(report):
    lines = ["VOIDAI hosted versions", ""]
    for check in report["checks"]:
        mark = "PASS" if check["ok"] else "FAIL"
        detail = (
            check.get("version")
            or check.get("output")
            or check.get("model")
            or check.get("reply")
            or ""
        )
        lines.append("%-6s %-22s %s" % (mark, check["name"], detail))
    if report["warnings"]:
        lines.append("")
        lines.append("Build artifacts not present in this checkout:")
        for warning in report["warnings"]:
            lines.append("- %s (%s)" % (warning["name"], warning["path"]))
    lines.append("")
    lines.append("overall: " + ("PASS" if report["ok"] else "FAIL"))
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=int, default=20)
    parser.add_argument("--chat", action="store_true",
                        help="also send one live chat to each Worker")
    parser.add_argument("--strict", action="store_true",
                        help="treat missing build artifacts as failures")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    report = collect(args.timeout, chat=args.chat)
    if args.strict and report["warnings"]:
        report["ok"] = False
    print(json.dumps(report, indent=2, sort_keys=True) if args.json else text_report(report))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
