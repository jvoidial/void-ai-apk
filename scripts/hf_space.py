#!/usr/bin/env python3
"""Terminal console for the Hugging Face Spaces that serve VOIDASI.

One command per job, no browser:

    python3 scripts/hf_space.py plan   --bundle deploy/hf-space-gguf
    python3 scripts/hf_space.py deploy --bundle deploy/hf-space-gguf --repo-id VOIDASI/voidasi-gguf
    python3 scripts/hf_space.py status --repo-id VOIDASI/voidasi-gguf
    python3 scripts/hf_space.py verify --repo-id VOIDASI/voidasi-gguf
    python3 scripts/hf_space.py all    --bundle deploy/hf-space-gguf --repo-id VOIDASI/voidasi-gguf

`all` is the whole production run: build the artifact with the terminal
notebook, upload the Space, wait for it to run, then send it a real prompt and
print the tokens per second.

Hugging Face answers 402 Payment Required when a free account creates a Docker
or Gradio Space on cpu-basic hardware. The console reports that as a plain
sentence with the two ways forward, not as a traceback, and exits with code 3.
Static Spaces remain free.

The SDK comes from the bundle's card (`sdk: docker`, `sdk: gradio`, or
`sdk: static`), so the same command deploys any bundle in the repository.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BUNDLE = ROOT / "deploy" / "hf-space-gguf"
USER_AGENT = "VOIDASI/hf-space-console (+https://github.com/jvoidial/void-ai-apk)"
EXIT_PAYMENT_REQUIRED = 3


def say(text: str = "") -> None:
    print(text, flush=True)


def sdk_of(bundle: Path) -> str:
    """Read the SDK from the bundle's card, defaulting to docker."""
    card = bundle / "README.md"
    if card.is_file():
        for line in card.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("sdk:"):
                return line.split(":", 1)[1].strip()
    return "docker"


def parse_vars(pairs) -> dict:
    values = {}
    for pair in pairs or []:
        name, sep, value = pair.partition("=")
        if not sep or not name.strip():
            raise SystemExit("expected NAME=VALUE, got %r" % pair)
        values[name.strip()] = value.strip()
    return values


def bundle_files(bundle: Path):
    return sorted(
        item for item in bundle.rglob("*")
        if item.is_file() and "__pycache__" not in item.parts
        and item.suffix not in (".pyc", ".pyo")
    )


def api_for(token: str):
    try:
        from huggingface_hub import HfApi
    except ImportError:
        raise SystemExit("install huggingface_hub first: pip install huggingface_hub")
    return HfApi(token=token)


def token_for(args) -> str:
    token = os.environ.get(args.token_env, "")
    if not token:
        raise SystemExit("%s is required; export it or pass --token-env" % args.token_env)
    return token


def payment_required(repo_id: str) -> int:
    say("")
    say("Hugging Face answered 402 Payment Required for %s." % repo_id)
    say("Docker and Gradio Spaces need a PRO subscription on free cpu-basic;")
    say("static Spaces stay free for everyone.")
    say("")
    say("Two ways forward:")
    say("  1. with PRO, rerun the same command and it deploys;")
    say("  2. without PRO, run the bundle anywhere Docker runs:")
    say("       docker build -t voidasi-gguf deploy/hf-space-gguf")
    say("       docker run -p 7860:7860 voidasi-gguf")
    say("     then verify it with:")
    say("       python3 scripts/hf_space.py verify --url http://127.0.0.1:7860")
    return EXIT_PAYMENT_REQUIRED


def handle_hf_error(error, repo_id: str) -> int:
    status = getattr(getattr(error, "response", None), "status_code", None)
    if status == 402:
        return payment_required(repo_id)
    say("Hugging Face refused the request: %s" % error)
    return 1


def probe(url: str, payload=None, timeout=120):
    """GET, or POST JSON when a payload is given. Returns (status, body)."""
    data = None
    headers = {"User-Agent": USER_AGENT}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8", "replace")
    except Exception as error:
        return 0, str(error)


def plan(args) -> int:
    bundle = Path(args.bundle)
    if not bundle.is_dir():
        raise SystemExit("no bundle at %s" % bundle)
    files = bundle_files(bundle)
    say(json.dumps({
        "bundle": str(bundle),
        "sdk": sdk_of(bundle),
        "repo_id": args.repo_id,
        "files": [str(item.relative_to(bundle)) for item in files],
        "bytes": sum(item.stat().st_size for item in files),
        "variables": parse_vars(args.set_var),
    }, indent=2))
    return 0


def deploy(args) -> int:
    bundle = Path(args.bundle)
    if not bundle.is_dir():
        raise SystemExit("no bundle at %s" % bundle)
    sdk = sdk_of(bundle)
    variables = parse_vars(args.set_var)
    say("bundle %s | sdk %s | repo %s" % (bundle, sdk, args.repo_id))
    for name, value in variables.items():
        say("  %s=%s" % (name, value))
    if args.dry_run:
        say("dry run: nothing uploaded")
        return 0

    api = api_for(token_for(args))
    try:
        api.create_repo(args.repo_id, repo_type="space", space_sdk=sdk,
                        private=args.private, exist_ok=True)
        for name, value in variables.items():
            api.add_space_variable(args.repo_id, name, value)
        api.upload_folder(repo_id=args.repo_id, repo_type="space",
                          folder_path=str(bundle), commit_message=args.message)
    except Exception as error:
        return handle_hf_error(error, args.repo_id)

    say("uploaded https://huggingface.co/spaces/%s" % args.repo_id)
    if args.wait:
        return wait_for_running(api, args.repo_id, args.wait)
    return 0


def wait_for_running(api, repo_id: str, seconds: int) -> int:
    deadline = time.time() + seconds
    last = ""
    while time.time() < deadline:
        try:
            info = api.space_info(repo_id)
            stage = (info.runtime.stage if info.runtime else "") or "unknown"
        except Exception as error:
            say("status check failed: %s" % error)
            return 1
        if stage != last:
            say("stage: %s" % stage)
            last = stage
        if stage in ("RUNNING", "SLEEPING"):
            return 0
        if stage in ("BUILD_ERROR", "CONFIG_ERROR", "RUNTIME_ERROR", "DELETING"):
            say("the Space stopped at %s; open https://huggingface.co/spaces/%s/logs" % (stage, repo_id))
            return 1
        time.sleep(10)
    say("still %s after %d s; open https://huggingface.co/spaces/%s/logs" % (last, seconds, repo_id))
    return 1


def status(args) -> int:
    api = api_for(token_for(args))
    try:
        info = api.space_info(args.repo_id)
    except Exception as error:
        return handle_hf_error(error, args.repo_id)
    runtime = info.runtime
    raw = (getattr(runtime, "raw", None) or {}) if runtime else {}
    say(json.dumps({
        "repo_id": args.repo_id,
        "sdk": info.sdk,
        "stage": getattr(runtime, "stage", None),
        "hardware": getattr(runtime, "hardware", None),
        "host": (raw.get("domains") or [None])[0],
        "url": "https://huggingface.co/spaces/%s" % args.repo_id,
    }, indent=2))
    return 0


def verify(args) -> int:
    url = (args.url or space_url(args)).rstrip("/")
    say("checking %s" % url)
    status_code, body = probe(url + "/health", timeout=args.timeout)
    say("  /health -> %s %s" % (status_code, body[:200]))
    if status_code != 200:
        return 1
    payload = {
        "messages": [{"role": "user", "content": "Say hello in five words."}],
        "max_tokens": args.max_tokens,
    }
    started = time.time()
    status_code, body = probe(url + "/v1/chat/completions", payload, timeout=args.timeout)
    elapsed = time.time() - started
    if status_code != 200:
        say("  /v1/chat/completions -> %s %s" % (status_code, body[:400]))
        return 1
    try:
        data = json.loads(body)
        reply = data["choices"][0]["message"]["content"]
        timings = data.get("timings", {})
    except (KeyError, IndexError, json.JSONDecodeError):
        say("  unreadable answer: %s" % body[:400])
        return 1
    say("  answer: %s" % reply.strip().replace("\n", " ")[:200])
    say("  wall clock: %.2fs | %s tokens | %.1f tok/s on the server"
        % (elapsed, timings.get("tokens", timings.get("completion_tokens", "?")),
           timings.get("tokens_per_second", 0.0)))
    return 0


def space_url(args) -> str:
    api = api_for(token_for(args))
    info = api.space_info(args.repo_id)
    raw = (getattr(info.runtime, "raw", None) or {}) if info.runtime else {}
    host = (raw.get("domains") or [""])[0]
    if not host:
        raise SystemExit("the Space has no host yet; run status to see the stage")
    return "https://" + host


def set_values(args, kind: str) -> int:
    api = api_for(token_for(args))
    values = parse_vars(args.set)
    if not values:
        raise SystemExit("pass at least one NAME=VALUE")
    for name, value in values.items():
        if kind == "secret":
            api.add_space_secret(args.repo_id, name, value)
        else:
            api.add_space_variable(args.repo_id, name, value)
        say("set %s %s" % (kind, name))
    return 0


def lifecycle(args) -> int:
    api = api_for(token_for(args))
    action = args.command
    if action == "pause":
        api.pause_space(args.repo_id)
        say("paused %s" % args.repo_id)
    elif action == "restart":
        api.restart_space(args.repo_id)
        say("restarting %s" % args.repo_id)
    elif action == "delete":
        if not args.yes:
            raise SystemExit("pass --yes to delete %s" % args.repo_id)
        api.delete_repo(args.repo_id, repo_type="space")
        say("deleted %s" % args.repo_id)
    return 0


def everything(args) -> int:
    if not args.skip_build:
        say("=== build the artifact with the terminal notebook")
        notebook = ROOT / "notebooks" / "voidasi_production.py"
        command = [sys.executable, str(notebook), "--all", "--to", "convert",
                   "--model", args.model, "--quant", args.quant,
                   "--state", args.state, "--out", args.out]
        if args.bench:
            command.append("--bench")
        say("$ " + " ".join(command))
        code = os.spawnv(os.P_WAIT, sys.executable, command)
        if code != 0:
            raise SystemExit("the build failed; fix it before deploying")
    code = deploy(args)
    if code != 0:
        return code
    args.url = None
    return verify(args)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hf-space",
        description="Terminal console for the VOIDASI Hugging Face Spaces.",
    )
    parser.add_argument("--token-env", default="HF_TOKEN")
    sub = parser.add_subparsers(dest="command", required=True)

    def common(sub_parser):
        sub_parser.add_argument("--bundle", default=str(DEFAULT_BUNDLE))
        sub_parser.add_argument("--repo-id", default="VOIDASI/voidasi-gguf")
        sub_parser.add_argument("--set-var", action="append", default=[],
                                metavar="NAME=VALUE")
        sub_parser.add_argument("--private", action="store_true")
        sub_parser.add_argument("--message", default="Deploy VOIDASI Space")
        sub_parser.add_argument("--dry-run", action="store_true")
        sub_parser.add_argument("--wait", type=int, default=0,
                                help="seconds to wait for RUNNING")
        sub_parser.add_argument("--url", help="verify this URL instead of the Space host")
        sub_parser.add_argument("--timeout", type=int, default=180)
        sub_parser.add_argument("--max-tokens", type=int, default=48)
        sub_parser.add_argument("--model", default="VOIDASI/voidasi-gpt-0.6b")
        sub_parser.add_argument("--quant", default="Q4_K_M")
        sub_parser.add_argument("--state", default=".notebook")
        sub_parser.add_argument("--out", default="gguf")
        sub_parser.add_argument("--bench", action="store_true")
        sub_parser.add_argument("--skip-build", action="store_true")
        sub_parser.add_argument("--yes", action="store_true")
        return sub_parser

    common(sub.add_parser("plan", help="print what would be uploaded"))
    common(sub.add_parser("deploy", help="create or update the Space"))
    common(sub.add_parser("status", help="stage, hardware, host"))
    common(sub.add_parser("verify", help="health check and one real prompt"))
    common(sub.add_parser("all", help="build, deploy, wait, verify"))
    variables = common(sub.add_parser("vars", help="set Space variables"))
    variables.add_argument("--set", action="append", default=[], metavar="NAME=VALUE")
    secrets = common(sub.add_parser("secrets", help="set Space secrets"))
    secrets.add_argument("--set", action="append", default=[], metavar="NAME=VALUE")
    for name, help_text in (("pause", "stop the Space"),
                            ("restart", "restart the Space"),
                            ("delete", "delete the Space")):
        common(sub.add_parser(name, help=help_text))
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    handlers = {
        "plan": plan,
        "deploy": deploy,
        "status": status,
        "verify": verify,
        "all": everything,
        "pause": lifecycle,
        "restart": lifecycle,
        "delete": lifecycle,
    }
    if args.command in ("vars", "secrets"):
        return set_values(args, "secret" if args.command == "secrets" else "variable")
    return handlers[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())

