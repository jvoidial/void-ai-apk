#!/usr/bin/env python3
"""Live VOIDAI fire test: all 13 modes, PHB brain, vortex, and registry."""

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

MODES = [
    ("fast", "Reply with exactly FAST_OK."),
    ("deep", "In one short sentence, why does a mirror flip left-right but not up-down?"),
    ("research", "In one sentence, why is the sky blue?"),
    ("companion", "Say one warm sentence to someone starting a long day."),
    ("ultra", "Answer in one word: capital of France?"),
    ("coder", "Write a Python one-liner that returns the square of 7. Only the code."),
    ("mini", "Return exactly MINI_OK."),
    ("github", "Write a minimal GitHub patch description for fixing a README typo."),
    ("predict", "Give one falsifiable prediction about AI agents in 2027 with a confidence number."),
    ("protein", "In one sentence, what makes a protein target benign for computational design?"),
    ("builder", "Give a one-sentence spec for a bouncing-ball simulation."),
    ("geometric", "Name one deterministic symbolic geometry family and its gate."),
    ("mythic", "Give one INDEX and one GAP line for a question about folklore."),
]


def app_key() -> str:
    key = os.environ.get("VOIDAI_KEY", "").strip()
    if key:
        return key
    html = (ROOT / "android-app/app/src/main/assets/index.html").read_text(encoding="utf-8")
    match = re.search(r"var VOIDAI_KEY = '([^']+)'", html)
    if not match:
        raise SystemExit("VOIDAI_KEY not set and not found in the app asset")
    return match.group(1)


class FireTest:
    def __init__(self, base: str, key: str, timeout: int):
        try:
            self.base = netsec.validate_base_url(base)
        except ValueError as exc:
            raise SystemExit("unsafe fire-test base URL: %s" % exc)
        self.key = key
        self.opener = urllib.request.build_opener(netsec.NoRedirectHandler())
        self.timeout = timeout
        self.results = []

    def detail(self, value, limit: int = 180) -> str:
        text = "" if value is None else str(value)
        if self.key:
            text = text.replace(self.key, "[redacted]")
        return voidai_config.redact(text)[:limit]

    def request(self, path: str, method: str = "GET", body=None, timeout=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method)
        req.add_header("User-Agent", "VOIDAI-FireTest/1.0")
        req.add_header("X-VOID-KEY", self.key)
        if data is not None:
            req.add_header("Content-Type", "application/json")
        started = time.time()
        try:
            with self.opener.open(req, timeout=timeout or self.timeout) as res:
                raw = res.read().decode("utf-8", "replace")
                return res.status, raw, time.time() - started
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", "replace")
            return exc.code, raw, time.time() - started

    def record(self, name: str, status: str, elapsed: float, detail: str):
        detail = self.detail(detail)
        self.results.append({"name": name, "status": status,
                             "elapsed_s": round(elapsed, 2), "detail": detail})
        print(f"{status:9s} {name:22s} {elapsed:6.2f}s  {detail}")

    def get_json(self, name: str, path: str):
        status, raw, elapsed = self.request(path)
        try:
            data = json.loads(raw)
        except Exception:
            data = None
        if status != 200 or not isinstance(data, dict):
            self.record(name, "FAIL", elapsed, f"HTTP {status} {raw[:180]}")
            return None
        self.record(name, "PASS", elapsed, "HTTP 200")
        return data

    def post_chat(self, name: str, path: str, body: dict, record=True):
        status, raw, elapsed = self.request(path, "POST", body, timeout=120)
        try:
            data = json.loads(raw)
        except Exception:
            data = None
        content = ""
        if isinstance(data, dict):
            try:
                content = data["choices"][0]["message"]["content"]
            except Exception:
                content = ""
        if status != 200 or not isinstance(data, dict) or not str(content).strip():
            if record:
                self.record(name, "FAIL", elapsed, f"HTTP {status} {raw[:180]}")
            return None
        return data, content, elapsed

    def endpoints(self):
        health = self.get_json("health", "/health")
        source_configured = bool(health and health.get("source_route"))

        caps = self.get_json("capabilities", "/capabilities")
        if caps:
            modes = caps.get("modes") or []
            if len(modes) == len(MODES) and set(modes) == {m for m, _ in MODES}:
                self.record("capabilities modes", "PASS", 0, ",".join(modes))
            else:
                self.record("capabilities modes", "FAIL", 0, str(modes))

        conn = self.get_json("connections", "/connections/status")
        if conn:
            required = ("github", "huggingface", "openhands", "cloudflare", "supabase", "own_model", "user_links")
            missing = [key for key in required if key not in conn]
            self.record("connections matrix", "PASS" if not missing else "FAIL", 0,
                        "services=" + ",".join(required) if not missing else "missing=" + ",".join(missing))

        diag = self.get_json("diagnose", "/diagnose")
        if diag:
            for key in ("brain_ok", "topology_ok"):
                state = "PASS" if diag.get(key) is True else "FAIL"
                self.record("diagnose " + key, state, 0, str(diag.get(key)))
            if source_configured:
                state = "PASS" if diag.get("source_route_ok") is True else "FAIL"
                self.record("diagnose source_route", state, 0, str(diag.get("source_route_ok")))
            else:
                self.record("diagnose source_route", "SKIP", 0,
                            "CF_ACCOUNT_ID / CF_SOURCE_TOKEN not configured")

        brain = self.get_json("brain", "/brain")
        if brain:
            layers = brain.get("layers") or []
            state = "PASS" if len(layers) == 6 else "FAIL"
            self.record("brain layers", state, 0, f"{len(layers)} layers")

        vortex = self.get_json("vortex", "/vortex?seed=fire-test&steps=24&attempts=6")
        if vortex:
            payload = vortex.get("vortex") or {}
            state = "PASS" if payload else "FAIL"
            self.record("vortex payload", state, 0, ",".join(sorted(payload.keys()))[:160])

        sync = self.get_json("sync status", "/sync/status")
        if sync:
            supa = sync.get("supabase") or {}
            state = "PASS" if supa.get("model_registry") == 2 and supa.get("model_registry_ready") else "FAIL"
            self.record("sync registry", state, 0,
                        f"count={supa.get('model_registry')} ready={supa.get('model_registry_ready')}")

        gpt_info = self.get_json("voidai-gpt GET", "/voidai-gpt")
        if gpt_info:
            self.record("voidai-gpt info", "PASS", 0,
                        f"model={gpt_info.get('model')} provider={gpt_info.get('provider')}")

        gpt = self.post_chat("voidai-gpt POST", "/voidai-gpt",
                             {"messages": [{"role": "user", "content": "Say VOIDAI_GPT_OK in two words."}],
                              "max_tokens": 80})
        if gpt:
            _, content, elapsed = gpt
            self.record("voidai-gpt reply", "PASS", elapsed, content[:120].replace("\n", " "))

    def modes(self):
        for mode, prompt in MODES:
            body = {"mode": mode, "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 256}
            result = self.post_chat("mode " + mode, "/", body, record=False)
            if not result:
                self.record("mode " + mode, "FAIL", 0, "request failed")
                continue
            data, content, elapsed = result
            model = data.get("model_used") or ""
            for _ in range(2):
                if model not in ("voidai-local", "voidai-forecast"):
                    break
                time.sleep(10)
                retry = self.post_chat("mode " + mode, "/", body, record=False)
                if not retry:
                    break
                retry_data, retry_content, retry_elapsed = retry
                retry_model = retry_data.get("model_used") or ""
                if (retry_data.get("mode") == mode and
                        retry_model not in ("voidai-local", "voidai-forecast", "voidai-self-model")):
                    data, content, elapsed = retry_data, retry_content, elapsed + retry_elapsed
                    model = retry_model
                    break
            returned = data.get("mode")
            if returned != mode:
                self.record("mode " + mode, "FAIL", elapsed,
                            f"returned={returned} model={model}")
                continue
            if model == "voidai-self-model":
                self.record("mode " + mode, "FAIL", elapsed, "self-model intercepted mode")
                continue
            if model in ("voidai-local", "voidai-forecast"):
                detail = ("local forecast fallback" if model == "voidai-forecast"
                          else "local fallback; provider quota exhausted")
                self.record("mode " + mode, "DEGRADED", elapsed, detail)
                continue
            self.record("mode " + mode, "PASS", elapsed,
                        f"model={model} chars={len(content)}")

    def summary(self):
        counts = {}
        for item in self.results:
            counts[item["status"]] = counts.get(item["status"], 0) + 1
        print("\nSUMMARY")
        print(json.dumps({"total": len(self.results), **counts}, indent=2))
        failures = [r for r in self.results if r["status"] == "FAIL"]
        if failures:
            print("FAILURES")
            print(json.dumps(failures, indent=2))
        return 1 if failures else 0


def local_mode_check():
    sys.path.insert(0, str(ROOT / "python-src"))
    from voidai import phb
    assert len(phb.MODES) == 13, len(phb.MODES)
    for alias, target in phb.MODE_ALIASES.items():
        assert phb.normalize_mode(alias) == target, (alias, target)
    print(f"PASS      local modes            0.00s  13 modes + {len(phb.MODE_ALIASES)} aliases")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default=os.environ.get("VOIDAI_WORKER_URL", DEFAULT_BASE))
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()

    local_mode_check()
    test = FireTest(args.base, app_key(), args.timeout)
    test.endpoints()
    test.modes()
    return test.summary()


if __name__ == "__main__":
    sys.exit(main())
