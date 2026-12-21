#!/usr/bin/env python3
"""Upload a local directory to a Hugging Face Space.

The upload uses ``HF_TOKEN`` and never prints the token. Files already on the
Space that are not in the local directory are left in place.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-id", required=True, help="owner/space on the Hugging Face Hub")
    parser.add_argument("--folder", required=True, help="local directory to upload")
    parser.add_argument("--message", default="Sync VOIDASI Space")
    parser.add_argument("--token-env", default="HF_TOKEN")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    folder = Path(args.folder).expanduser().resolve()
    if not folder.is_dir():
        raise SystemExit("folder does not exist: %s" % folder)
    files = sorted(path for path in folder.rglob("*") if path.is_file())
    if not files:
        raise SystemExit("folder has no files: %s" % folder)

    for path in files:
        print(path.relative_to(folder))
    if args.dry_run:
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
        api.repo_info(repo_id=args.repo_id, repo_type="space")
    except Exception:
        try:
            api.create_repo(repo_id=args.repo_id, repo_type="space", space_sdk="docker", private=False)
        except Exception as exc:
            if "402" in str(exc) or "Payment Required" in str(exc):
                raise SystemExit(
                    "Hugging Face requires a PRO subscription to create a Docker or "
                    "Gradio Space on free cpu-basic. Static Spaces are free. Use a "
                    "PRO account, an existing Space, or a self-hosted CPU endpoint."
                )
            raise
    api.upload_folder(
        repo_id=args.repo_id,
        repo_type="space",
        folder_path=str(folder),
        commit_message=args.message,
    )
    print("uploaded %d files to https://huggingface.co/spaces/%s" % (len(files), args.repo_id))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
