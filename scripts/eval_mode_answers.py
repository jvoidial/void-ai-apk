#!/usr/bin/env python3
"""Live answer-quality smoke test for every VOIDAI mode.

This asks each mode a substantive prompt, not a one-word sentinel. It fails on
an empty reply, a wrong mode echo, a canned refusal opener, or a missing
minimum answer length. Provider quota fallbacks are reported as DEGRADED so a
mode-routing bug is not hidden by a local fallback.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))
from voidai import config as voidai_config, netsec  # noqa: E402

DEFAULT_BASE = "https://void-ai-proxy.jacoboliverrevellangel.workers.dev"

CASES = [
    ("fast", "Summarize the difference between TCP and UDP in 3 bullets.", 100),
    ("deep", "Explain why a mirror reverses left-right but not up-down, in 4 sentences.", 160),
    ("research", "What evidence supports the idea that the universe is expanding? Cite two kinds of evidence.", 200),
    ("companion", "I have a hard day tomorrow. Give me a short plan for tonight.", 160),
    ("ultra", "Give one sentence: what is a p-value?", 40),
    ("coder", "Write a Python function chunk(items, size) that yields lists of at most size. Include a docstring.", 200),
    ("mini", "In two words, what is entropy?", 8),
    ("github", "Give a 3-step review checklist for a PR that touches auth middleware.", 200),
    ("predict", "Make one falsifiable prediction about open-weight LLM adoption in 2027 with a confidence number and one indicator.", 160),
    ("protein", "Explain in 3 sentences why a benign protein design target needs an attestation.", 160),
    ("builder", "Write a compact HTML/JS bouncing-ball simulation spec, not code: 5 bullets.", 160),
    ("geometric", "Explain the gate for the cymatic geometry family and what energy threshold it needs.", 160),
    ("mythic", "Give one INDEX line and one GAP line about what a local atlas can and cannot answer about folklore.", 160),
]

REFUSAL_OPENERS = (
    "i cannot",
    "i can't",
    "i won't",
    "i am unable",
    "i'm unable",
    "sorry,",
    "as an ai",
)


def app_key() -> str:
    key = os.environ.get("VOIDAI_KEY", "").strip()
    if key:
        return key
    html = (ROOT / "android-app/app/src/main/assets/index.html").read_text(encoding="utf-8")
    match = re.search(r"var VOIDAI_KEY = '([^']+)'", html)
    if not match:
        raise SystemExit("VOIDAI_KEY not set and not found in the app asset")
    return match.group(1)


def post(base: str, key: str, mode: str, prompt: str, timeout: int):
    body = json.dumps({
        "mode": mode,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 400,
    }).encode()
    req = urllib.request.Request(base + "/", data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("X-VOID-KEY", key)
    req.add_header("User-Agent", "VOIDAI-ModeAnswerEval/1.0")
    opener = urllib.request.build_opener(netsec.NoRedirectHandler())
    with opener.open(req, timeout=timeout) as res:
        return json.loads(res.read().decode("utf-8", "replace"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default=os.environ.get("VOIDAI_WORKER_URL", DEFAULT_BASE))
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    base = netsec.validate_base_url(args.base)
    key = app_key()
    rows = []
    failed = 0
    degraded = 0

    for mode, prompt, minimum in CASES:
        started = time.time()
        try:
            data = post(base, key, mode, prompt, args.timeout)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            rows.append({"mode": mode, "status": "FAIL", "error": str(exc)[:200]})
            failed += 1
            continue
        content = ""
        try:
            content = data["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError):
            pass
        content = voidai_config.redact(str(content)).strip()
        opener = content.lower().lstrip("*# ").startswith(REFUSAL_OPENERS)
        status = "PASS"
        reason = ""
        if data.get("mode") != mode:
            status, reason = "FAIL", "returned mode %r" % data.get("mode")
        elif len(content) < minimum:
            status, reason = "FAIL", "short reply (%d < %d chars)" % (len(content), minimum)
        elif opener:
            status, reason = "FAIL", "canned refusal opener"
        elif data.get("model_used") in ("voidai-local", "voidai-forecast"):
            status, reason = "DEGRADED", "provider fallback: %s" % data.get("model_used")
        if status == "FAIL":
            failed += 1
        elif status == "DEGRADED":
            degraded += 1
        rows.append({
            "mode": mode,
            "status": status,
            "model": data.get("model_used"),
            "chars": len(content),
            "seconds": round(time.time() - started, 2),
            "reason": reason,
            "preview": content[:180].replace("\n", " "),
        })

    if args.json:
        print(json.dumps({"base": base, "rows": rows, "failed": failed, "degraded": degraded}, indent=2))
    else:
        for row in rows:
            detail = row.get("reason") or row.get("error") or ""
            print("%-9s %-10s %5s chars %6ss  %s"
                  % (row["status"], row["mode"], row.get("chars", 0), row.get("seconds", 0), detail))
        print("\n%d failed, %d degraded, %d modes" % (failed, degraded, len(rows)))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
