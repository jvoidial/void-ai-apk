#!/usr/bin/env python3
"""Create or update the VOIDASI production Gradio Space."""

from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPACE_DIR = ROOT / "hf-spaces" / "voidasi-production"
REQUIRED = ("README.md", "requirements.txt", "app.py")
SECRETS = ("GROQ_API_KEY", "OPENROUTER_API_KEY")
MODEL_SETTINGS = ("GROQ_MODEL", "OPENROUTER_MODEL")


def files() -> list[Path]:
    return sorted(
        item for item in SPACE_DIR.rglob("*")
        if item.is_file() and "__pycache__" not in item.parts
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-id", default="VOIDASI/voidasi-production")
    parser.add_argument("--private", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--wait-seconds", type=int, default=600)
    parser.add_argument("--token-env", default="HF_TOKEN")
    parser.add_argument(
        "--space-sdk",
        default="gradio",
        choices=("gradio", "docker", "static"),
        help="Space runtime. Gradio and Docker need a paid plan on a free account; static does not.",
    )
    args = parser.parse_args(argv)

    missing = [name for name in REQUIRED if not (SPACE_DIR / name).is_file()]
    if missing:
        raise SystemExit("missing Space files: %s" % ", ".join(missing))
    present = [name for name in SECRETS + MODEL_SETTINGS if os.environ.get(name)]
    credentials = [name for name in SECRETS if os.environ.get(name)]
    plan = {
        "space_dir": str(SPACE_DIR),
        "repo_id": args.repo_id,
        "private": bool(args.private),
        "space_sdk": args.space_sdk,
        "files": [str(item.relative_to(SPACE_DIR)) for item in files()],
        "secrets_present": present,
        "dry_run": bool(args.dry_run),
    }
    if args.dry_run:
        print(json.dumps(plan, indent=2))
        return 0

    token = os.environ.get(args.token_env, "")
    if not token:
        raise SystemExit("%s is required for upload" % args.token_env)
    if not credentials:
        raise SystemExit("set GROQ_API_KEY or OPENROUTER_API_KEY for the Space")
    try:
        from huggingface_hub import HfApi
    except ImportError:
        raise SystemExit("install huggingface_hub first: pip install huggingface_hub")
    api = HfApi(token=token)
    try:
        identity = api.whoami()
    except Exception as exc:
        raise SystemExit("%s is not a valid Hugging Face token: %s" % (args.token_env, exc))
    account = identity.get("name") or "unknown"
    orgs = sorted(item.get("name") or "" for item in identity.get("orgs") or [])
    try:
        api.create_repo(
            args.repo_id,
            repo_type="space",
            space_sdk=args.space_sdk,
            private=args.private,
            exist_ok=True,
        )
    except Exception as exc:
        status = getattr(getattr(exc, "response", None), "status_code", None)
        if status == 402:
            print(
                "cannot host %s here: a %s Space needs a paid plan on this account. "
                "The bundle, the token and %s are all fine; only the plan is missing."
                % (args.repo_id, args.space_sdk, ", ".join(present))
            )
            return 3
        if status not in (401, 403):
            raise
        raise SystemExit(
            "%s authenticates as %s (orgs: %s) but the repository create call "
            "answered %s. A read-only or fine-grained token does that: it needs "
            "write access to %s. Create the Space once at "
            "https://huggingface.co/new-space and rerun."
            % (args.token_env, account, ", ".join(orgs) or "none", status,
               args.repo_id.split("/")[0])
        )
    for name in present:
        api.add_space_secret(args.repo_id, name, os.environ[name])
    for name in [name for name in MODEL_SETTINGS if os.environ.get(name)]:
        api.add_space_variable(args.repo_id, name, os.environ[name])
    api.upload_folder(
        repo_id=args.repo_id,
        repo_type="space",
        folder_path=str(SPACE_DIR),
        commit_message="Deploy VOIDASI production Space",
    )
    deadline = time.time() + max(args.wait_seconds, 30)
    stage = "unknown"
    while time.time() < deadline:
        info = api.space_info(args.repo_id)
        stage = (info.runtime.stage if info.runtime else "unknown") or "unknown"
        print("stage:", stage)
        if stage in {"RUNNING", "SLEEPING"}:
            break
        if stage in {"BUILD_ERROR", "RUNTIME_ERROR", "CONFIG_ERROR"}:
            raise SystemExit("Space failed to start: " + stage)
        time.sleep(10)
    print("space: https://huggingface.co/spaces/%s" % args.repo_id)
    print("stage:", stage)
    return 0 if stage in {"RUNNING", "SLEEPING"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
