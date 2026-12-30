#!/usr/bin/env python3
"""Create or update the VOIDASI GPT 0.6B Docker Space.

Use ``--dry-run`` to inspect the upload without a token. Uploading requires
``huggingface_hub`` and an HF token with write access to the organisation.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

SPACE_DIR = Path(__file__).resolve().parents[1] / "deploy" / "hf-space-0.6b"
REQUIRED = ("README.md", "Dockerfile", "requirements.txt", "app.py")


def files() -> list[Path]:
    return sorted(
        item for item in SPACE_DIR.rglob("*")
        if item.is_file()
        and "__pycache__" not in item.parts
        and item.suffix not in (".pyc", ".pyo")
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-id", default="VOIDASI/voidasi-gpt-0.6b-space")
    parser.add_argument("--model-id", default="VOIDASI/voidasi-gpt-0.6b")
    parser.add_argument("--served-name", default="voidasi-gpt-0.6b")
    parser.add_argument("--private", action="store_true")
    parser.add_argument("--message", default="Deploy VOIDASI GPT 0.6B Space")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--token-env", default="HF_TOKEN")
    parser.add_argument(
        "--space-sdk",
        default="docker",
        choices=("docker", "gradio", "static"),
        help="Space runtime. Docker and Gradio need a paid plan on a free account; static does not.",
    )
    args = parser.parse_args(argv)

    missing = [name for name in REQUIRED if not (SPACE_DIR / name).is_file()]
    if missing:
        raise SystemExit("missing Space files: %s" % ", ".join(missing))
    plan = {
        "space_dir": str(SPACE_DIR),
        "repo_id": args.repo_id,
        "model_id": args.model_id,
        "served_name": args.served_name,
        "private": bool(args.private),
        "space_sdk": args.space_sdk,
        "files": [str(item.relative_to(SPACE_DIR)) for item in files()],
        "dry_run": bool(args.dry_run),
    }
    if args.dry_run:
        print(json.dumps(plan, indent=2))
        return 0

    token = os.environ.get(args.token_env, "")
    if not token:
        raise SystemExit("%s is required for upload" % args.token_env)
    try:
        from huggingface_hub import HfApi
    except ImportError:
        raise SystemExit("install huggingface_hub first: pip install huggingface_hub")

    api = HfApi(token=token)
    try:
        api.create_repo(
            args.repo_id,
            repo_type="space",
            space_sdk=args.space_sdk,
            private=args.private,
            exist_ok=True,
        )
    except Exception as error:
        status = getattr(getattr(error, "response", None), "status_code", None)
        if status == 402:
            print(
                "cannot host %s here: a %s Space needs a paid plan on this account. "
                "The bundle is ready and the account is free, so nothing was uploaded."
                % (args.repo_id, args.space_sdk)
            )
            return 3
        if status == 401:
            print(
                "cannot host %s here: the token is not accepted (401). Set HF_TOKEN to a "
                "token with write access to the organisation." % args.repo_id
            )
            return 4
        raise
    api.add_space_variable(args.repo_id, "MODEL_ID", args.model_id)
    api.add_space_variable(args.repo_id, "SERVED_NAME", args.served_name)
    api.upload_folder(
        repo_id=args.repo_id,
        repo_type="space",
        folder_path=str(SPACE_DIR),
        commit_message=args.message,
    )
    print("deployed https://huggingface.co/spaces/%s" % args.repo_id)
    print("set Worker OWN_MODEL_URL to the Space's direct https URL")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
