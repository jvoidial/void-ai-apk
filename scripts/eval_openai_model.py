#!/usr/bin/env python3
"""Score an OpenAI-compatible chat endpoint with the fixed VOIDASI gate.

The endpoint may be a local Betelgeuse/TuringMoE server, vLLM, llama.cpp, or a
hosted API. This is the same 26-prompt behavioural gate used for the 8B model,
not a general intelligence benchmark.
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

sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval_8b_models import PROMPTS, SYSTEM, final_answer, gate_for, score  # noqa: E402

DEFAULT_IDENTITY = r"qwen\s*-?\s*4|qwen4|35b"
USER_AGENT = "VOIDASI/1.0 (+https://github.com/jvoidial/void-ai-apk)"


def _endpoint(base_url: str) -> str:
    base = base_url.rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    return base + "/chat/completions"


def _content(payload: dict) -> str:
    choices = payload.get("choices") or []
    if not choices:
        return ""
    message = choices[0].get("message") or {}
    content = message.get("content", "")
    if not content:
        content = message.get("reasoning_content", "")
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, dict) and part.get("type") in (None, "text"):
                parts.append(str(part.get("text", "")))
        content = "".join(parts)
    return str(content or "")


def chat(
    base_url: str,
    model: str,
    prompt: str,
    token: str = "",
    max_new_tokens: int = 512,
    timeout: int = 600,
    system: str = SYSTEM,
) -> tuple[str, dict]:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0,
        "max_tokens": max_new_tokens,
        "stream": False,
    }
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
        "HTTP-Referer": "https://github.com/jvoidial/void-ai-apk",
        "X-Title": "VOIDASI",
    }
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(
        _endpoint(base_url),
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    last_error = None
    body = ""
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                body = response.read().decode("utf-8", "replace")
            break
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:1200]
            last_error = RuntimeError("HTTP %s from %s: %s" % (exc.code, _endpoint(base_url), detail))
            if exc.code == 429 or 500 <= exc.code < 600:
                header = exc.headers.get("Retry-After") if exc.headers else None
                try:
                    wait = int(float(header)) if header else min(5 * (attempt + 1), 30)
                except Exception:
                    wait = min(5 * (attempt + 1), 30)
                time.sleep(max(2, min(wait, 60)))
                continue
            raise last_error from exc
        except urllib.error.URLError as exc:
            raise RuntimeError("cannot reach %s: %s" % (_endpoint(base_url), exc.reason)) from exc
    else:
        raise last_error
    try:
        parsed = json.loads(body)
    except json.JSONDecodeError as exc:
        raise RuntimeError("endpoint returned non-JSON: " + body[:1200]) from exc
    return final_answer(_content(parsed)), parsed.get("usage") or {}


def run(
    base_url: str,
    model: str,
    token: str,
    max_new_tokens: int,
    partial_path: Path,
    resume: bool = False,
    timeout: int = 600,
    system: str = SYSTEM,
) -> tuple[dict[str, str], float, int]:
    answers: dict[str, str] = {}
    if resume and partial_path.is_file():
        try:
            answers = json.loads(partial_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            answers = {}
    started = time.time()
    completion_tokens = 0
    for index, (key, prompt) in enumerate(PROMPTS, 1):
        if key in answers:
            print("  %s (%d/%d cached)" % (key, index, len(PROMPTS)), flush=True)
            continue
        print("  %s (%d/%d)" % (key, index, len(PROMPTS)), flush=True)
        answer, usage = chat(base_url, model, prompt, token, max_new_tokens, timeout, system)
        if not answer:
            raise RuntimeError("empty reply for %s" % key)
        answers[key] = answer
        completion_tokens += int(usage.get("completion_tokens") or 0)
        partial_path.parent.mkdir(parents=True, exist_ok=True)
        partial_path.write_text(json.dumps(answers, indent=2), encoding="utf-8")
    return answers, round(time.time() - started, 3), completion_tokens


def build_report(
    base_url: str,
    model: str,
    answers: dict[str, str],
    seconds: float,
    completion_tokens: int,
    identity_regex: str,
) -> dict:
    metrics = score(answers)
    identity = answers.get("identity", "")
    metrics["identity_ok"] = bool(re.search(identity_regex, identity, re.I)) and not bool(
        re.search(r"gpt-4|chatgpt|openai", identity, re.I)
    )
    gate = gate_for(metrics)
    estimated = completion_tokens or sum(len(re.findall(r"\S+", value)) for value in answers.values())
    return {
        "base_url": base_url,
        "model": model,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "prompts": {key: prompt for key, prompt in PROMPTS},
        "answers": answers,
        "seconds": seconds,
        "completion_tokens": completion_tokens,
        "tokens_per_second": round(estimated / seconds, 2) if seconds > 0 else 0.0,
        "metrics": metrics,
        "gate": gate,
        "boundary": (
            "Fixed behavioural gate for an OpenAI-compatible endpoint. "
            "It is not a general intelligence benchmark or a production claim."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True, help="e.g. http://127.0.0.1:8080/v1")
    parser.add_argument("--model", required=True)
    parser.add_argument("--out", default="dist/openai-model-eval.json")
    parser.add_argument("--max-new-tokens", type=int, default=512)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--token", default=os.environ.get("OPENAI_API_KEY", ""))
    parser.add_argument("--identity-regex", default=DEFAULT_IDENTITY)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--require-gate", action="store_true",
                        help="Exit 2 when the fixed prompt gate fails")
    args = parser.parse_args(argv)

    out = Path(args.out)
    partial = out.with_suffix(out.suffix + ".partial.json")
    system = SYSTEM.replace("Qwen3-8B", "Qwen4-35B-A3B")
    answers, seconds, completion_tokens = run(
        args.base_url, args.model, args.token, args.max_new_tokens,
        partial, args.resume, args.timeout, system,
    )
    report = build_report(
        args.base_url, args.model, answers, seconds, completion_tokens,
        args.identity_regex,
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\n=== METRICS ===")
    print(json.dumps(report["metrics"], indent=2))
    print("\n=== GATE ===")
    print(json.dumps(report["gate"], indent=2))
    print("\nWROTE %s" % out)
    if args.require_gate and not report["gate"]["passed"]:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
