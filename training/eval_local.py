#!/usr/bin/env python3
"""Score an OpenAI-compatible model against VOIDAI behaviour prompts."""

import argparse
import json
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse


def _require_http_url(url):
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("base URL must be absolute http(s)")
    return url


class _HttpRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _require_http_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_OPENER = urllib.request.build_opener(_HttpRedirectHandler())


def load_cases(path):
    cases = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            cases.append(json.loads(line))
    return cases


def ask(base_url, model, api_key, prompt, max_tokens, system=""):
    _require_http_url(base_url)
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    body = json.dumps({
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0.2,
    }).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    request = urllib.request.Request(
        base_url.rstrip("/") + "/v1/chat/completions",
        data=body,
        headers=headers,
        method="POST",
    )
    with _OPENER.open(request, timeout=120) as response:  # nosec B310 - URL validated above and in redirects
        data = json.loads(response.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def score(text, case):
    low = text.lower()
    missing = [item for item in case.get("must_include", []) if item.lower() not in low]
    forbidden = [item for item in case.get("must_not_include", []) if item.lower() in low]
    return not missing and not forbidden, missing, forbidden


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--model", default="voidai-phb")
    parser.add_argument("--api-key", default="")
    parser.add_argument("--prompts", default="training/eval_prompts.jsonl")
    parser.add_argument("--out", default="training/out/eval.json")
    parser.add_argument("--max-tokens", type=int, default=512)
    parser.add_argument(
        "--system-prompt",
        default="",
        help="System prompt to send, matching the prompt the model trained on.",
    )
    parser.add_argument(
        "--system-prompt-file",
        default="",
        help="Read the system prompt from this file instead of --system-prompt.",
    )
    args = parser.parse_args()

    system = args.system_prompt
    if args.system_prompt_file:
        system = Path(args.system_prompt_file).read_text(encoding="utf-8").strip()

    results = []
    passed = 0
    for case in load_cases(args.prompts):
        try:
            answer = ask(
                args.base_url, args.model, args.api_key, case["prompt"], args.max_tokens, system
            )
            ok, missing, forbidden = score(answer, case)
            error = ""
        except (ValueError, urllib.error.URLError, KeyError, json.JSONDecodeError) as exc:
            answer = ""
            ok, missing, forbidden = False, [], []
            error = str(exc)
        passed += int(ok)
        results.append({
            "id": case.get("id"),
            "mode": case.get("mode"),
            "ok": ok,
            "missing": missing,
            "forbidden": forbidden,
            "error": error,
            "answer": answer,
        })
        print(f"{case.get('id')}: {'PASS' if ok else 'FAIL'}")

    summary = {
        "model": args.model,
        "total": len(results),
        "passed": passed,
        "pass_rate": round(passed / len(results), 3) if results else 0,
        "results": results,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"{passed}/{len(results)} passed; wrote {out}")


if __name__ == "__main__":
    main()
