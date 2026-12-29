#!/usr/bin/env python3
"""Score a GGUF against the repository's eval prompt suite.

The suite in `training/eval_*.jsonl` carries `must_include` and
`must_not_include` per prompt, so a model can be measured instead of admired:

    python3 scripts/eval_model.py --model gguf/voidasi-gpt-0.6b-Q4_K_M.gguf
    python3 scripts/eval_model.py --model candidate.gguf --json --min-pass 0.7

Each prompt is generated greedily, then checked for four failures that actually
happened in this repository: an empty answer, raw chat-template tokens, a
repetition loop, and a missing or forbidden phrase. The report gives the pass
count, the mean tokens per second, and the failing prompt ids.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

IM_START = "<|im_start|>"
IM_END = "<|im_end|>"
ENDOFTEXT = "<|endoftext|>"
LEAKS = (IM_START, IM_END, "[INST]", "[/INST]", "<|endoftext|>")


def suite_path(given=None) -> Path:
    if given:
        return Path(given)
    candidates = sorted(Path("training").glob("eval_*.jsonl"))
    if not candidates:
        raise SystemExit("no eval suite found in training/")
    return candidates[0]


def load_suite(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def render(prompt: str, system: str = "") -> str:
    prefix = "%ssystem\n%s%s\n" % (IM_START, system, IM_END) if system else ""
    return "%suser\n%s%s\n%sassistant\n" % (prefix + IM_START, prompt, IM_END, IM_START)


def repetition(text: str, size: int = 8) -> float:
    """Share of n-grams that are repeats, a cheap degeneracy signal."""
    words = text.split()
    if len(words) < size * 2:
        return 0.0
    grams = [tuple(words[index:index + size]) for index in range(len(words) - size + 1)]
    unique = len(set(grams))
    return 1.0 - unique / float(len(grams))


def judge(prompt: dict, text: str) -> list:
    problems = []
    lowered = text.lower()
    if not text.strip():
        problems.append("empty")
    if any(token in text for token in LEAKS):
        problems.append("template-leak")
    if repetition(text) > 0.5:
        problems.append("repetition")
    for needle in prompt.get("must_include", []):
        if needle.lower() not in lowered:
            problems.append("missing:%s" % needle)
    for needle in prompt.get("must_not_include", []):
        if needle.lower() in lowered:
            problems.append("forbidden:%s" % needle)
    return problems


def run(model_path: str, prompts, max_tokens: int, threads: int, ctx: int, system: str = ""):
    from llama_cpp import Llama

    model = Llama(model_path, n_ctx=ctx, n_threads=threads, verbose=False)
    results = []
    for prompt in prompts:
        started = time.time()
        out = model.create_completion(
            prompt=render(prompt["prompt"], system), max_tokens=max_tokens, temperature=0.0,
            stop=[IM_END, ENDOFTEXT])
        elapsed = max(time.time() - started, 1e-6)
        text = out["choices"][0].get("text", "").strip()
        tokens = int(out.get("usage", {}).get("completion_tokens", 0))
        problems = judge(prompt, text)
        results.append({
            "id": prompt.get("id", "?"),
            "prompt": prompt["prompt"],
            "answer": text[:400],
            "tokens": tokens,
            "seconds": round(elapsed, 2),
            "tokens_per_second": round(tokens / elapsed, 1),
            "problems": problems,
            "ok": not problems,
        })
    return results


def summarise(results) -> dict:
    passed = sum(1 for item in results if item["ok"])
    total = len(results)
    rates = [item["tokens_per_second"] for item in results if item["tokens_per_second"]]
    return {
        "passed": passed,
        "total": total,
        "pass_rate": round(passed / float(total), 3) if total else 0.0,
        "mean_tokens_per_second": round(sum(rates) / len(rates), 1) if rates else 0.0,
        "failures": [{"id": item["id"], "problems": item["problems"]} for item in results
                     if not item["ok"]],
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Score a GGUF on the eval suite.")
    parser.add_argument("--model", required=True)
    parser.add_argument("--suite")
    parser.add_argument("--max-tokens", type=int, default=96)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--ctx", type=int, default=1024)
    parser.add_argument("--min-pass", type=float, default=0.0,
                        help="exit 1 when the pass rate falls below this")
    parser.add_argument("--system", default="", help="system prompt to prepend")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    prompts = load_suite(suite_path(args.suite))
    system = args.system.replace("{utc_now}", datetime.now(timezone.utc)
                                  .strftime("%Y-%m-%dT%H:%MZ"))
    results = run(args.model, prompts, args.max_tokens, args.threads, args.ctx, system)
    report = summarise(results)
    report["model"] = args.model

    if args.json:
        print(json.dumps({"summary": report, "results": results}, indent=2))
    else:
        for item in results:
            mark = "PASS" if item["ok"] else "FAIL"
            print("%-4s %-14s %s" % (mark, item["id"],
                                     ",".join(item["problems"]) or item["answer"][:70].replace("\n", " ")))
        print("")
        print("%d of %d passed | %.1f tok/s mean"
              % (report["passed"], report["total"], report["mean_tokens_per_second"]))
    return 0 if report["pass_rate"] >= args.min_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
