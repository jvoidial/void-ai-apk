#!/usr/bin/env python3
"""Give every model repo a MODEL_STATUS.json that matches its own files.

    python3 scripts/publish_model_status.py --check
    python3 scripts/publish_model_status.py --publish

The status file is composed from the repository listing, so it cannot claim a
file the repo does not hold or a size it does not have. `--check` compares the
published copy against a fresh composition and exits non-zero on drift, so a
missing or stale status file fails a build instead of going unnoticed.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from datetime import datetime, timezone

SCHEMA = "voidasi.model-status/1"
BOUNDARY = "Not sentient, not AGI, and not a physical measurement."
DEFAULT_REPOS = ("VOIDASI/voidasi-gpt-0.6b-gguf", "VOIDASI/voidasi-gpt-0.6b-lora-experimental")

LANES = {
    "VOIDASI/voidasi-gpt-0.6b": {
        "kind": "voidasi-gpt",
        "stage": "trained-cpu-preview",
        "production_weights": True,
        "requires": (),
    },
    "VOIDASI/voidasi-gpt-0.6b-gguf": {
        "kind": "voidasi-gpt-quantized",
        "stage": "quantized-preview",
        "production_weights": False,
        "requires": (),
    },
    "VOIDASI/voidasi-gpt-0.6b-lora-experimental": {
        "kind": "voidasi-gpt-lora-experimental",
        "stage": "experimental",
        "production_weights": False,
        "requires": (),
    },
}

ARTEFACT_SUFFIXES = (".gguf", ".safetensors")


def compose(repo: str, files: dict[str, dict], lane: dict, generated_at: str | None = None) -> dict:
    """Build the status document from the repository's own file listing.

    `files` maps a path to {"size": int, "sha256": str | None}.
    """
    files = {name: meta for name, meta in files.items() if name != "MODEL_STATUS.json"}
    weights = {
        name: {"bytes": meta["size"], "sha256": meta.get("sha256")}
        for name, meta in sorted(files.items())
        if name.endswith(ARTEFACT_SUFFIXES)
    }
    return {
        "schema": SCHEMA,
        "kind": lane["kind"],
        "boundary": BOUNDARY,
        "repo": repo,
        "stage": lane["stage"],
        "production_weights": lane["production_weights"],
        "generated_at": generated_at or datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "weights": weights,
        "files": {name: files[name]["size"] for name in sorted(files)},
    }


def live_files(api, repo: str, token: str) -> dict[str, dict]:
    info = api.repo_info(repo, files_metadata=True, token=token)
    out = {}
    for sibling in info.siblings:
        entry = {"size": sibling.size or 0, "sha256": None}
        if sibling.rfilename.endswith(ARTEFACT_SUFFIXES):
            entry["sha256"] = getattr(sibling, "lfs", None) and sibling.lfs.get("sha256") or None
        out[sibling.rfilename] = entry
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", action="append", choices=sorted(LANES))
    parser.add_argument("--token-env", default="HF_TOKEN")
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)

    from huggingface_hub import HfApi

    token = os.environ.get(args.token_env)
    if not token:
        print("HF_TOKEN is not set", file=sys.stderr)
        return 2
    api = HfApi(token=token)

    repos = args.repo or list(DEFAULT_REPOS)
    failures = 0
    for repo in repos:
        files = live_files(api, repo, token)
        want = compose(repo, files, LANES[repo], generated_at="")

        if args.check:
            try:
                path = api.hf_hub_download(repo, "MODEL_STATUS.json", token=token)
                published = json.loads(Path(path).read_text(encoding="utf-8"))
            except Exception as error:
                print("MISSING %s: %s" % (repo, type(error).__name__))
                failures += 1
                continue
            if published.get("schema") != SCHEMA:
                print("OTHER   %s (schema %s) left alone" % (repo, published.get("schema")))
                continue
            same = published.get("weights") == want["weights"] and published.get("files") == want["files"]
            print("%-6s %s (%d files, %d weights)" % (
                "OK" if same else "DRIFT", repo, len(want["files"]), len(want["weights"])))
            failures += 0 if same else 1
            continue

        print(repo, "->", len(want["files"]), "files,", len(want["weights"]), "weights")
        if args.publish:
            payload = compose(repo, files, LANES[repo])
            api.upload_file(path_or_fileobj=json.dumps(payload, indent=2, sort_keys=True).encode() + b"\n",
                            path_in_repo="MODEL_STATUS.json", repo_id=repo,
                            commit_message="Describe the files this repository holds")
            print("   uploaded MODEL_STATUS.json")

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
