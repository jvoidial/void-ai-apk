#!/usr/bin/env python3
"""Declare explicit configs for VOIDASI datasets with mixed JSONL schemas.

Hugging Face's viewer treats every JSONL file as one default config unless the
README names the files. A prompt-only file beside a conversation split then
fails with ``DatasetGenerationError: CastError``. This script adds the missing
config block and can upload it with ``HF_TOKEN``.
"""

from __future__ import annotations

import argparse
import os
import sys
import urllib.request

CONFIGS = {
    "VOIDASI/voidasi-curriculum": """configs:
- config_name: default
  data_files:
  - split: train
    path: train.jsonl
  - split: validation
    path: val.jsonl
  - split: test
    path: test.jsonl
- config_name: all
  data_files:
  - split: train
    path: curriculum.jsonl
- config_name: eval
  data_files:
  - split: train
    path: eval_prompts.jsonl""",
    "VOIDASI/voidasi-astra-seed": """configs:
- config_name: default
  data_files:
  - split: train
    path: train.jsonl
  - split: validation
    path: val.jsonl
  - split: test
    path: test.jsonl
- config_name: seed
  data_files:
  - split: train
    path: seed_conversations.jsonl
- config_name: eval
  data_files:
  - split: train
    path: eval_prompts.jsonl""",
    "VOIDASI/voidasi-production-prompts": """configs:
- config_name: default
  data_files:
  - split: train
    path: prompts.jsonl
- config_name: eval
  data_files:
  - split: train
    path: eval_prompts.jsonl""",
}


def add_configs(readme: str, block: str) -> str:
    """Insert ``block`` before the closing YAML delimiter, once."""
    if not readme.startswith("---"):
        return block + "\n" + readme
    end = readme.find("\n---", 3)
    if end < 0:
        return readme
    if "configs:" in readme[:end]:
        return readme
    return readme[:end] + "\n" + block + readme[end:]


def fetch_readme(repo_id: str, token: str = "") -> str:
    url = "https://huggingface.co/datasets/%s/raw/main/README.md" % repo_id
    headers = {"User-Agent": "voidai-dataset-config"}
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", action="append", choices=sorted(CONFIGS))
    parser.add_argument("--apply", action="store_true", help="upload the repaired README")
    args = parser.parse_args(argv)

    token = os.environ.get("HF_TOKEN", "")
    if args.apply and not token:
        print("error: HF_TOKEN is required with --apply", file=sys.stderr)
        return 2
    if args.apply:
        from huggingface_hub import HfApi

        api = HfApi(token=token)

    failed = False
    for repo_id in args.dataset or sorted(CONFIGS):
        try:
            readme = fetch_readme(repo_id, token)
        except Exception as exc:
            print("error: %s: %s" % (repo_id, exc), file=sys.stderr)
            failed = True
            continue
        repaired = add_configs(readme, CONFIGS[repo_id])
        if repaired == readme:
            print("ok: %s" % repo_id)
            continue
        if args.apply:
            api.upload_file(
                path_or_fileobj=repaired.encode("utf-8"),
                path_in_repo="README.md",
                repo_id=repo_id,
                repo_type="dataset",
                commit_message="Declare dataset configs for mixed JSONL schemas",
            )
            print("updated: %s" % repo_id)
        else:
            print("missing configs: %s (rerun with --apply)" % repo_id)
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
