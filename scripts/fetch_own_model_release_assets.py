#!/usr/bin/env python3
"""Attach the published VOIDASI GPT 0.6B checkpoint to a GitHub release.

The model repository is public, so the release job can download it without a
token. Every copied file gets a SHA-256 sidecar, and the signed release manifest
then covers the checkpoint with the rest of the release assets.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

REPO_ID = "VOIDASI/voidasi-gpt-0.6b"
ASSETS = {
    "model.safetensors": "voidasi-gpt-0.6b-model.safetensors",
    "adapter/adapter_model.safetensors": "voidasi-gpt-0.6b-adapter.safetensors",
    "README.md": "voidasi-gpt-0.6b-README.md",
    "MODEL_STATUS.json": "voidasi-gpt-0.6b-MODEL_STATUS.json",
    "TRAINING.md": "voidasi-gpt-0.6b-TRAINING.md",
    "training_report.json": "voidasi-gpt-0.6b-training_report.json",
    "LICENSE": "voidasi-gpt-0.6b-LICENSE",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_sidecar(path: Path) -> None:
    path.with_name(path.name + ".sha256").write_text(
        "%s  %s\n" % (sha256(path), path.name), encoding="utf-8"
    )


def validate_status(path: Path) -> None:
    status = json.loads(path.read_text(encoding="utf-8"))
    if status.get("trained") is not True:
        raise SystemExit("error: own model is not marked trained")
    if status.get("base_model") != "Qwen/Qwen3-0.6B":
        raise SystemExit("error: unexpected own-model base: %s" % status.get("base_model"))
    if status.get("production_weights") is not False:
        raise SystemExit("error: preview checkpoint must not claim production weights")


def fetch(filename: str, source_dir: Path | None, revision: str) -> Path:
    if source_dir is not None:
        path = source_dir / filename
        if not path.is_file():
            raise SystemExit("error: missing source file: %s" % path)
        return path
    try:
        from huggingface_hub import hf_hub_download
    except ImportError:
        raise SystemExit("error: install huggingface_hub to fetch the own model")
    return Path(
        hf_hub_download(
            repo_id=REPO_ID,
            filename=filename,
            revision=revision,
            token=os.environ.get("HF_TOKEN") or None,
        )
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default="release-assets")
    parser.add_argument("--source-dir", default="", help="Reuse a local model checkout")
    parser.add_argument("--revision", default="main")
    args = parser.parse_args(argv)

    out = Path(args.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    source = Path(args.source_dir).resolve() if args.source_dir else None

    for filename, asset_name in ASSETS.items():
        src = fetch(filename, source, args.revision)
        dest = out / asset_name
        shutil.copy2(src, dest)
        write_sidecar(dest)
        print("%s  %d bytes" % (dest.name, dest.stat().st_size))

    validate_status(out / "voidasi-gpt-0.6b-MODEL_STATUS.json")
    print("own-model assets written to %s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
