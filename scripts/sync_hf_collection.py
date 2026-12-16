#!/usr/bin/env python3
"""Ensure the public VOIDASI collection lists every published repository."""

from __future__ import annotations

import argparse
import os

COLLECTION = "VOIDASI/voidasi-system-6b225885bace62e7b130b2cb"
ITEMS = [
    ("VOIDASI/voidasi-gpt", "model"),
    ("VOIDASI/voidasi-astra", "model"),
    ("VOIDASI/voidasi-gpt-0.6b", "model"),
    ("VOIDASI/voidasi-astra-seed", "dataset"),
    ("VOIDASI/voidasi-gpt-corpus", "dataset"),
    ("VOIDASI/voidasi-coherence-curriculum", "dataset"),
    ("VOIDASI/voidasi-production-prompts", "dataset"),
    ("VOIDASI/voidasi-system", "space"),
    ("VOIDASI/voidasi-bot", "space"),
    ("VOIDASI/voidasi-gpt", "space"),
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collection", default=COLLECTION)
    parser.add_argument("--token-env", default="HF_TOKEN")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    try:
        from huggingface_hub import HfApi
    except ImportError:
        raise SystemExit("install huggingface_hub first: pip install huggingface_hub")

    token = os.environ.get(args.token_env, "")
    if not args.dry_run and not token:
        raise SystemExit("%s is required for collection updates" % args.token_env)

    api = HfApi(token=token or None)
    collection = api.get_collection(args.collection, token=token or None)
    existing = {(item.item_id, item.item_type) for item in collection.items}
    missing = [item for item in ITEMS if item not in existing]
    for item_id, item_type in missing:
        print("add %s %s" % (item_type, item_id))
        if not args.dry_run:
            api.add_collection_item(
                args.collection,
                item_id=item_id,
                item_type=item_type,
                exists_ok=True,
                token=token,
            )
    print("collection has %d items; %d missing" % (len(existing), len(missing)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
