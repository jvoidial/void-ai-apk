#!/usr/bin/env python3
"""Publish a reviewed adapter model card and MODEL_STATUS.json to the Hub."""

import argparse
import os
from pathlib import Path

from huggingface_hub import HfApi

DEFAULT_SOURCE = (
    Path(__file__).resolve().parents[1]
    / "training"
    / "publish"
    / "voidasi-gpt-8b-adapter"
)
FILES = ("README.md", "MODEL_STATUS.json")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default="VOIDASI/voidasi-gpt-8b-adapter")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--token", default=os.environ.get("HF_TOKEN", ""))
    args = parser.parse_args()
    if not args.token:
        raise SystemExit("HF_TOKEN is required")
    api = HfApi(token=args.token)
    for name in FILES:
        path = args.source / name
        if not path.is_file():
            raise SystemExit(f"missing {path}")
        api.upload_file(
            path_or_fileobj=path,
            path_in_repo=name,
            repo_id=args.repo,
            repo_type="model",
            commit_message=f"Update adapter metadata: {name}",
        )
        print("uploaded", name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
