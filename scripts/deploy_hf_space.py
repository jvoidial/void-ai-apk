#!/usr/bin/env python3
"""Create or update a VOIDASI Docker Space from a bundle directory.

Two bundles ship with the repository:

- ``deploy/hf-space-0.6b`` serves the checkpoint with torch and transformers;
- ``deploy/hf-space-gguf`` serves the published GGUF with llama.cpp, which
  starts faster and needs no torch.

Use ``--dry-run`` to inspect the upload without a token. Uploading requires
``huggingface_hub`` and an HF token with write access to the organisation.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPACE_DIR = ROOT / "deploy" / "hf-space-0.6b"
REQUIRED = ("README.md", "Dockerfile", "requirements.txt", "app.py")


def files(space_dir: Path = SPACE_DIR) -> list[Path]:
    return sorted(
        item for item in space_dir.rglob("*")
        if item.is_file()
        and "__pycache__" not in item.parts
        and item.suffix not in (".pyc", ".pyo")
    )


def parse_vars(pairs: list[str]) -> dict[str, str]:
    variables = {}
    for pair in pairs:
        name, _, value = pair.partition("=")
        if not name.strip() or not _:
            raise SystemExit("--set-var expects NAME=VALUE, got %r" % pair)
        variables[name.strip()] = value.strip()
    return variables


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--space-dir", default=str(SPACE_DIR),
                        help="bundle to upload (default: deploy/hf-space-0.6b)")
    parser.add_argument("--repo-id", default="VOIDASI/voidasi-gpt-0.6b-space")
    parser.add_argument("--model-id", default="VOIDASI/voidasi-gpt-0.6b")
    parser.add_argument("--served-name", default="voidasi-gpt-0.6b")
    parser.add_argument("--set-var", action="append", default=[], metavar="NAME=VALUE",
                        help="extra Space variable; repeatable")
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

    space_dir = Path(args.space_dir)
    if not space_dir.is_absolute():
        space_dir = ROOT / space_dir
    if not space_dir.is_dir():
        raise SystemExit("no Space bundle at %s" % space_dir)

    missing = [name for name in REQUIRED if not (space_dir / name).is_file()]
    if missing:
        raise SystemExit("missing Space files in %s: %s" % (space_dir, ", ".join(missing)))

    variables = {"MODEL_ID": args.model_id, "SERVED_NAME": args.served_name}
    variables.update(parse_vars(args.set_var))

    plan = {
        "space_dir": str(space_dir),
        "repo_id": args.repo_id,
        "variables": variables,
        "private": bool(args.private),
        "space_sdk": args.space_sdk,
        "files": [str(item.relative_to(space_dir)) for item in files(space_dir)],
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
    for name, value in variables.items():
        api.add_space_variable(args.repo_id, name, value)
    api.upload_folder(
        repo_id=args.repo_id,
        repo_type="space",
        folder_path=str(space_dir),
        commit_message=args.message,
    )
    print("deployed https://huggingface.co/spaces/%s" % args.repo_id)
    print("set Worker OWN_MODEL_URL to the Space's direct https URL")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
