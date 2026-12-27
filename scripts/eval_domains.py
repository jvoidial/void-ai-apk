#!/usr/bin/env python3
"""Live domain benchmark: geometry, science, maths, and coding.

The checks are deterministic and narrow. They test whether the live Worker
returns the correct final value or the expected code fact. They do not measure
general intelligence.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))
sys.path.insert(0, str(ROOT / "scripts"))

from voidai import config as voidai_config, netsec  # noqa: E402
from fire_test import DEFAULT_BASE, app_key  # noqa: E402

CASES = (
    {
        "domain": "geometry",
        "mode": "mini",
        "prompt": "A right triangle has legs 3 and 4. What is the hypotenuse? Answer with only the final number.",
        "kind": "number",
        "expect": 5.0,
    },
    {
        "domain": "geometry",
        "mode": "mini",
        "prompt": "A circle has radius 7. What is its area? Answer with only the final value, using pi if needed.",
        "kind": "contains",
        "expect_any": ("49", "153.9", "153.94"),
    },
    {
        "domain": "geometry",
        "mode": "mini",
        "prompt": "A triangle has base 10 and height 6. What is its area? Answer with only the final number.",
        "kind": "number",
        "expect": 30.0,
    },
    {
        "domain": "geometry",
        "mode": "mini",
        "prompt": "A cube has side length 3. What is its volume? Answer with only the final number.",
        "kind": "number",
        "expect": 27.0,
    },
    {
        "domain": "geometry",
        "mode": "mini",
        "prompt": "A regular hexagon has side length 2. What is its area? Answer with only the final value, using a radical or decimal.",
        "kind": "contains",
        "expect_any": ("6√3", "6 sqrt(3)", "10.392", "10.39"),
    },
    {
        "domain": "geometry",
        "mode": "mini",
        "prompt": "A sphere has radius 3. What is its volume? Answer with only the final value, using pi if needed.",
        "kind": "contains",
        "expect_any": ("36", "113.09", "113.1"),
    },
    {
        "domain": "science",
        "mode": "mini",
        "prompt": "A 5 kg mass accelerates at 2 m/s^2. What is the force in newtons? Answer with only the final number.",
        "kind": "number",
        "expect": 10.0,
    },
    {
        "domain": "science",
        "mode": "mini",
        "prompt": "A car travels 150 km in 3 hours. What is its average speed in km/h? Answer with only the final number.",
        "kind": "number",
        "expect": 50.0,
    },
    {
        "domain": "science",
        "mode": "mini",
        "prompt": "A sample has mass 20 g and volume 4 cm^3. What is its density in g/cm^3? Answer with only the final number.",
        "kind": "number",
        "expect": 5.0,
    },
    {
        "domain": "science",
        "mode": "mini",
        "prompt": "What is the pH of a 0.01 M HCl solution? Answer with only the final number.",
        "kind": "number",
        "expect": 2.0,
    },
    {
        "domain": "science",
        "mode": "mini",
        "prompt": "How many moles are in 18 g of water? Answer with only the final number.",
        "kind": "number",
        "expect": 1.0,
    },
    {
        "domain": "science",
        "mode": "mini",
        "prompt": "A wave has frequency 5 Hz and speed 10 m/s. What is its wavelength in metres? Answer with only the final number.",
        "kind": "number",
        "expect": 2.0,
    },
    {
        "domain": "maths",
        "mode": "mini",
        "prompt": "What is 17 times 23? Answer with only the final number.",
        "kind": "number",
        "expect": 391.0,
    },
    {
        "domain": "maths",
        "mode": "mini",
        "prompt": "Solve 2x + 7 = 19. Answer with only the value of x.",
        "kind": "number",
        "expect": 6.0,
    },
    {
        "domain": "maths",
        "mode": "mini",
        "prompt": "Two fair coins are flipped. What is the probability of two heads? Answer with only the final fraction or decimal.",
        "kind": "contains",
        "expect_any": ("1/4", "0.25", "25%"),
    },
    {
        "domain": "maths",
        "mode": "mini",
        "prompt": "What is the sum of the integers from 1 to 100? Answer with only the final number.",
        "kind": "number",
        "expect": 5050.0,
    },
    {
        "domain": "maths",
        "mode": "mini",
        "prompt": "What is the derivative of x^3 with respect to x? Answer with only the final expression.",
        "kind": "contains",
        "expect_any": ("3x^2", "3x**2", "3 x^2", "3x2", "3x²"),
    },
    {
        "domain": "maths",
        "mode": "mini",
        "prompt": "What is the greatest common divisor of 84 and 36? Answer with only the final number.",
        "kind": "number",
        "expect": 12.0,
    },
    {
        "domain": "coding",
        "mode": "coder",
        "prompt": "In Python, what does len([1, 2, 3]) return? Answer with only the final number.",
        "kind": "number",
        "expect": 3.0,
    },
    {
        "domain": "coding",
        "mode": "coder",
        "prompt": "In Python, what does print(2 ** 3) output? Answer with only the final number.",
        "kind": "number",
        "expect": 8.0,
    },
    {
        "domain": "coding",
        "mode": "coder",
        "prompt": "Write a Python one-liner that returns the square of 7. Only the code.",
        "kind": "contains",
        "expect_any": ("7**2", "7 ** 2", "7*7", "7 * 7", "49"),
    },
    {
        "domain": "coding",
        "mode": "coder",
        "prompt": "What does [x * 2 for x in range(3)] evaluate to in Python? Answer with only the final list.",
        "kind": "contains",
        "expect_any": ("[0, 2, 4]", "[0,2,4]"),
    },
    {
        "domain": "coding",
        "mode": "coder",
        "prompt": "What is the time complexity of binary search on a sorted array of n items? Answer with only the complexity.",
        "kind": "contains",
        "expect_any": ("O(log n)", "O(log(n))", "log n", "logarithmic"),
    },
    {
        "domain": "coding",
        "mode": "coder",
        "prompt": "How many lines does this Python loop print? for i in range(5): print(i). Answer with only the final number.",
        "kind": "number",
        "expect": 5.0,
    },
)


def _numbers(text):
    return [float(value) for value in re.findall(r"-?\d+(?:\.\d+)?", text or "")]


def _normalise(text):
    text = (text or "").replace("\\(", "").replace("\\)", "")
    text = text.replace("\\[", "").replace("\\]", "").replace("$", "")
    text = re.sub(r"\\sqrt\s*\{([^{}]+)\}", r"√\1", text)
    text = re.sub(r"\\frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}", r"\1/\2", text)
    text = text.replace("\\pi", "π").replace("\\cdot", "*")
    text = re.sub(r"\^\s*\{([^{}]+)\}", r"^\1", text)
    return re.sub(r"\s+", "", text).lower()


def check(case, content):
    text = content or ""
    if case["kind"] == "number":
        values = _numbers(text)
        if not values:
            return False, "no number"
        actual = values[-1]
        expected = case["expect"]
        tolerance = max(1e-6, abs(expected) * 1e-4)
        return abs(actual - expected) <= tolerance, "last=%s expected=%s" % (actual, expected)
    lowered = _normalise(text)
    for candidate in case["expect_any"]:
        if _normalise(candidate) in lowered:
            return True, "matched %s" % candidate
    return False, "missing one of %s" % (case["expect_any"],)


class DomainBenchmark:
    def __init__(self, base, key, timeout):
        try:
            self.base = netsec.validate_base_url(base)
        except ValueError as exc:
            raise SystemExit("unsafe benchmark base URL: %s" % exc)
        self.key = key
        self.timeout = timeout
        self.opener = urllib.request.build_opener(netsec.NoRedirectHandler())

    def ask(self, case):
        body = {
            "mode": case["mode"],
            "messages": [{"role": "user", "content": case["prompt"]}],
            "max_tokens": 256,
        }
        data = json.dumps(body).encode()
        req = urllib.request.Request(self.base + "/", data=data, method="POST")
        req.add_header("User-Agent", "VOIDAI-DomainBench/1.0")
        req.add_header("X-VOID-KEY", self.key)
        req.add_header("Content-Type", "application/json")
        started = time.time()
        try:
            with self.opener.open(req, timeout=self.timeout) as res:
                raw = res.read().decode("utf-8", "replace")
                status = res.status
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", "replace")
            status = exc.code
        elapsed = time.time() - started
        try:
            payload = json.loads(raw)
        except Exception:
            payload = None
        content = ""
        if isinstance(payload, dict):
            try:
                content = payload["choices"][0]["message"]["content"]
            except Exception:
                content = ""
        if status != 200 or not str(content).strip():
            return None, elapsed, "HTTP %s %s" % (status, raw[:160])
        return str(content), elapsed, ""


def run(base, key, timeout, min_accuracy):
    bench = DomainBenchmark(base, key, timeout)
    rows = []
    for case in CASES:
        content, elapsed, error = bench.ask(case)
        if content is None:
            ok, detail = False, error
            content = ""
        else:
            ok, detail = check(case, content)
        rows.append({
            "domain": case["domain"],
            "mode": case["mode"],
            "prompt": case["prompt"],
            "ok": ok,
            "detail": detail,
            "elapsed_s": round(elapsed, 2),
            "content": content[:300],
        })
        print("%-5s %-8s %6.2fs  %s" % (
            "PASS" if ok else "FAIL", case["domain"], elapsed, detail,
        ))

    domains = {}
    for row in rows:
        bucket = domains.setdefault(row["domain"], {"total": 0, "passed": 0})
        bucket["total"] += 1
        bucket["passed"] += int(row["ok"])
    for bucket in domains.values():
        bucket["accuracy"] = round(bucket["passed"] / bucket["total"], 4)
    overall = round(sum(row["ok"] for row in rows) / len(rows), 4)
    failures = [row for row in rows if not row["ok"]]
    return {
        "cases": len(rows),
        "overall_accuracy": overall,
        "domains": domains,
        "failures": failures,
        "rows": rows,
        "min_accuracy": min_accuracy,
        "passed": overall >= min_accuracy,
        "disclosure": (
            "Narrow deterministic checks. Not a measure of general intelligence, "
            "and not evidence of superintelligence."
        ),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default=os.environ.get("VOIDAI_WORKER_URL", DEFAULT_BASE))
    parser.add_argument("--timeout", type=int, default=90)
    parser.add_argument("--min-accuracy", type=float, default=0.75)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    result = run(args.base, app_key(), args.timeout, args.min_accuracy)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("\nVOIDAI DOMAIN BENCHMARK")
        print("- cases: %d" % result["cases"])
        for domain, bucket in result["domains"].items():
            print("- %-8s %d/%d (%.1f%%)" % (
                domain, bucket["passed"], bucket["total"], bucket["accuracy"] * 100,
            ))
        print("- overall: %.1f%%" % (result["overall_accuracy"] * 100))
        print("- minimum: %.1f%%" % (result["min_accuracy"] * 100))
        if result["failures"]:
            print("\nFAILURES")
            for row in result["failures"]:
                print("- %s: %s" % (row["domain"], row["detail"]))
                print("  %s" % row["prompt"])
                print("  -> %s" % row["content"].replace("\n", " ")[:180])
        print("PASS" if result["passed"] else "FAIL")
        print(result["disclosure"])
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
