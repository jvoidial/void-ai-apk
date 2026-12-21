#!/usr/bin/env python3
"""Publish a model directory to the Hugging Face Hub.

Use ``--dry-run`` to inspect the upload plan without credentials. Uploading
requires ``huggingface_hub`` and an ``HF_TOKEN`` with write access. The script
never prints the token and does not create public repositories unless
``--public`` is passed.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

WEIGHT_SUFFIXES = (".safetensors", ".bin", ".pt", ".pth", ".gguf")


def model_files(path: Path, include_checkpoints: bool = False) -> list[Path]:
    files = []
    for item in path.rglob("*"):
        if not item.is_file() or ".git" in item.parts or ".cache" in item.parts:
            continue
        if not include_checkpoints and any(part.startswith("checkpoint-") for part in item.parts):
            continue
        files.append(item)
    return sorted(files)


def validate_model_dir(path: Path, include_checkpoints: bool = False) -> list[Path]:
    if not path.is_dir():
        raise SystemExit("model directory does not exist: %s" % path)
    files = model_files(path, include_checkpoints=include_checkpoints)
    names = {item.name for item in files}
    is_adapter = "adapter_config.json" in names
    if is_adapter:
        has_adapter_weight = any(
            item.name.startswith("adapter_model")
            and item.suffix.lower() in WEIGHT_SUFFIXES
            for item in files
        )
        if not has_adapter_weight:
            raise SystemExit("adapter directory needs adapter_model.safetensors or adapter_model.bin")
        return files
    if "config.json" not in names:
        raise SystemExit("model directory needs config.json or adapter_config.json")
    if not any(item.suffix.lower() in WEIGHT_SUFFIXES for item in files):
        raise SystemExit("model directory needs a weight file (%s)" % ", ".join(WEIGHT_SUFFIXES))
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--repo-id", required=True, help="owner/name on the Hugging Face Hub")
    parser.add_argument("--private", action="store_true", default=True)
    parser.add_argument("--public", action="store_true", help="create a public repository")
    parser.add_argument("--message", default="Upload VOIDAI model")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--include-checkpoints", action="store_true")
    parser.add_argument("--token-env", default="HF_TOKEN")
    args = parser.parse_args(argv)

    path = Path(args.model_dir).expanduser().resolve()
    files = validate_model_dir(path, include_checkpoints=args.include_checkpoints)
    total = sum(item.stat().st_size for item in files)
    plan = {
        "model_dir": str(path),
        "repo_id": args.repo_id,
        "private": not args.public,
        "kind": "adapter" if (path / "adapter_config.json").is_file() else "model",
        "files": [str(item.relative_to(path)) for item in files],
        "bytes": total,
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
    api.create_repo(args.repo_id, repo_type="model", private=not args.public, exist_ok=True)
    api.upload_folder(
        repo_id=args.repo_id,
        repo_type="model",
        folder_path=str(path),
        commit_message=args.message,
        ignore_patterns=[] if args.include_checkpoints else ["checkpoint-*/*"],
    )
    print("uploaded %d files (%d bytes) to https://huggingface.co/%s" % (
        len(files), total, args.repo_id,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
