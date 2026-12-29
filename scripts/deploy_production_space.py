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
    args = parser.parse_args(argv)

    missing = [name for name in REQUIRED if not (SPACE_DIR / name).is_file()]
    if missing:
        raise SystemExit("missing Space files: %s" % ", ".join(missing))
    present = [name for name in SECRETS if os.environ.get(name)]
    plan = {
        "space_dir": str(SPACE_DIR),
        "repo_id": args.repo_id,
        "private": bool(args.private),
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
    if not present:
        raise SystemExit("set GROQ_API_KEY or OPENROUTER_API_KEY for the Space")
    try:
        from huggingface_hub import HfApi
    except ImportError:
        raise SystemExit("install huggingface_hub first: pip install huggingface_hub")
    try:
        from huggingface_hub.errors import HfHubHTTPError
    except ImportError:  # huggingface_hub < 1.0
        from huggingface_hub.utils import HfHubHTTPError

    api = HfApi(token=token)
    try:
        identity = api.whoami()
    except HfHubHTTPError as exc:
        raise SystemExit("%s is not a valid Hugging Face token: %s" % (args.token_env, exc))
    account = identity.get("name") or "unknown"
    orgs = sorted(item.get("name") or "" for item in identity.get("orgs") or [])
    try:
        api.create_repo(
            args.repo_id,
            repo_type="space",
            space_sdk="gradio",
            private=args.private,
            exist_ok=True,
        )
    except HfHubHTTPError as exc:
        status = getattr(getattr(exc, "response", None), "status_code", None)
        if status not in (401, 403):
            raise
        raise SystemExit(
            "%s authenticates as %s (orgs: %s) but cannot create %s. Creating an "
            "org Space needs write access to the VOIDASI org, or create the Space "
            "once at https://huggingface.co/new-space?organization=VOIDASI and rerun."
            % (args.token_env, account, ", ".join(orgs) or "none", args.repo_id)
        )
    for name in present:
        api.add_space_secret(args.repo_id, name, os.environ[name])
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
