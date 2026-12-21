#!/usr/bin/env python3
"""Restore checkpoint directories from a Hugging Face model repository."""

from __future__ import annotations

import argparse
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-id", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    from huggingface_hub import snapshot_download

    target = Path(args.out)
    target.mkdir(parents=True, exist_ok=True)
    try:
        snapshot_download(
            repo_id=args.repo_id,
            local_dir=str(target),
            allow_patterns=["checkpoint-*/**"],
        )
    except Exception as error:
        print("no checkpoint restored:", type(error).__name__, str(error)[:160])
        return 0
    found = sorted(target.glob("checkpoint-*"))
    print("restored %d checkpoint directories into %s" % (len(found), target))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
