#!/usr/bin/env python3
"""Publish built splits to the curriculum dataset and make the manifest true.

    python3 scripts/publish_curriculum.py --check
    python3 scripts/publish_curriculum.py --from-dir /tmp/v2 --publish

The manifest on the Hub drifted before this existed: it listed split counts and
one file hash while the repository held four files. The manifest written here is
composed from the bytes that are actually uploaded, and `--check` compares the
published copy against a fresh composition so staleness is visible.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "voidasi-curriculum-v1"
FILES = ("curriculum.jsonl", "train.jsonl", "val.jsonl", "test.jsonl")


def read_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def normalise(rows: list[dict], system: str) -> list[dict]:
    """Give every row the same system prompt.

    The corpus began without one and the builders add one, which left the model
    seeing two different framings in the same dataset. One prompt, applied here,
    is the smaller surprise at training time.
    """
    fixed = []
    for row in rows:
        messages = [m for m in row.get("messages", []) if m.get("role") != "system"]
        fixed.append(dict(row, messages=[{"role": "system", "content": system}] + messages))
    return fixed


def compose(blobs: dict[str, bytes]) -> dict:
    """Build the manifest from the exact bytes that will be published."""
    rows = {}
    for name in ("curriculum.jsonl", "train.jsonl", "val.jsonl"):
        rows[name] = [json.loads(line) for line in blobs[name].decode("utf-8").splitlines() if line.strip()]
    facets = collections.Counter(row.get("facet") or "missing" for row in rows["curriculum.jsonl"])
    split_total = sum(
        len([line for line in blobs[name].decode("utf-8").splitlines() if line.strip()])
        for name in ("train.jsonl", "val.jsonl", "test.jsonl")
    )
    if len(rows["curriculum.jsonl"]) != split_total:
        raise SystemExit(
            "error: curriculum.jsonl holds %d rows but the splits hold %d; the combined file "
            "must contain every split" % (len(rows["curriculum.jsonl"]), split_total)
        )
    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "examples": len(rows["curriculum.jsonl"]),
        "facets": dict(sorted(facets.items())),
        "splits": {
            "train": len(rows["train.jsonl"]),
            "val": len(rows["val.jsonl"]),
            "test": len([line for line in blobs["test.jsonl"].decode("utf-8").splitlines() if line.strip()]),
        },
        "files": {
            name: {"bytes": len(blobs[name]), "sha256": digest(blobs[name])}
            for name in FILES
        },
    }


def to_jsonl(rows: list[dict]) -> bytes:
    return ("".join(json.dumps(row) + "\n" for row in rows)).encode("utf-8")


def build_blobs(from_dir: Path, system: str) -> dict[str, bytes]:
    train = normalise(read_rows(from_dir / "train.jsonl"), system)
    val = normalise(read_rows(from_dir / "val.jsonl"), system)
    test = normalise(read_rows(from_dir / "test.jsonl"), system)
    return {
        "curriculum.jsonl": to_jsonl(train + val + test),
        "train.jsonl": to_jsonl(train),
        "val.jsonl": to_jsonl(val),
        "test.jsonl": to_jsonl(test),
    }


SPLIT_DIRS = ("astra/data", "training/data", "data/v2")


def _split_dir() -> Path | None:
    """The first checkout directory that actually holds a train split."""
    for relative in SPLIT_DIRS:
        candidate = Path(relative)
        if (candidate / "train.jsonl").is_file():
            return candidate
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-dir", default=None,
                        help="directory holding train.jsonl and val.jsonl; "
                             "defaults to the first split directory that exists")
    parser.add_argument("--repo", default="VOIDASI/voidasi-curriculum")
    parser.add_argument("--token-env", default="HF_TOKEN")
    parser.add_argument("--system-prompt", default="astra/system_prompt.txt")
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--check", action="store_true", help="compare the published manifest with a fresh one")
    args = parser.parse_args(argv)

    from huggingface_hub import HfApi, hf_hub_download

    token = os.environ.get(args.token_env)
    if not token:
        print("HF_TOKEN is not set", file=sys.stderr)
        return 2
    api = HfApi(token=token)

    source = Path(args.from_dir) if args.from_dir else _split_dir()
    if source is None or not (source / "train.jsonl").is_file():
        print("no train.jsonl in %s; pass --from-dir" % (source or "the split directories"),
              file=sys.stderr)
        return 2
    system = Path(args.system_prompt).read_text(encoding="utf-8").strip()
    blobs = build_blobs(source, system)
    manifest = compose(blobs)

    if args.check:
        published = json.loads(Path(hf_hub_download(
            args.repo, "manifest.json", repo_type="dataset", token=token)).read_text())
        same = published.get("files") == manifest["files"]
        print("published examples:", published.get("examples"), "| rebuilt:", manifest["examples"])
        print("published splits:  ", published.get("splits"))
        print("rebuilt splits:    ", manifest["splits"])
        print("file hashes match: ", same)
        return 0 if same else 1

    print("examples:", manifest["examples"], "| splits:", manifest["splits"])
    print("facets:", ", ".join("%s=%d" % pair for pair in manifest["facets"].items()))
    if not args.publish:
        print("dry run; pass --publish to upload")
        return 0

    for name in FILES:
        api.upload_file(path_or_fileobj=blobs[name], path_in_repo=name, repo_id=args.repo,
                        repo_type="dataset", commit_message="Rebuild %s from the current facets" % name)
        print("uploaded", name)
    api.upload_file(path_or_fileobj=json.dumps(manifest, indent=2, sort_keys=True).encode() + b"\n",
                    path_in_repo="manifest.json", repo_id=args.repo, repo_type="dataset",
                    commit_message="Describe the files that were just published")
    print("uploaded manifest.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
