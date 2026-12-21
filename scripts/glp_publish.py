#!/usr/bin/env python3
"""Publish a GLP vector and its provenance card to a Hugging Face repo.

The vector is the artifact. The card states the base model, revision, layer
coverage, alpha, and the runtime-only boundary. Uploads are checked by
re-downloading the file and comparing SHA-256.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import glp  # noqa: E402


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def card(report: dict, base: str, revision: str, notes: str) -> str:
    lines = [
        "---",
        "license: apache-2.0",
        "tags:",
        "- glp",
        "- voidai",
        "- runtime-steering",
        "base_model: %s" % base,
        "---",
        "",
        "# GLP vector: %s" % Path(report["path"]).stem,
        "",
        "This repository contains a GLP (GGUF Layer Projection) runtime steering",
        "vector. It does **not** contain model weights.",
        "",
        "## Contract",
        "",
        "| Field | Value |",
        "|---|---|",
        "| base model | `%s` |" % base,
        "| base revision | `%s` |" % (revision or "unpinned"),
        "| mode | `%s` |" % report["mode"],
        "| hook point | `%s` |" % report["hook_point"],
        "| spec version | `%s` |" % report["spec_version"],
        "| layers | `%s` |" % (
            "%s..%s (%s)" % (report["layers"][0], report["layers"][-1], report["layer_count"])
            if report["layers"] else "none"),
        "| rank | `%s` |" % report["rank"],
        "| width | `%s` |" % report["width"],
        "| alpha default | `%s` |" % report["alpha_default"],
        "| SHA-256 | `%s` |" % report["sha256"],
        "",
        "## Apply",
        "",
        "```sh",
        "voidai glp validate %s" % Path(report["path"]).name,
        "WEIGHTLESS_STEER_PATH=%s deploy/production-8b/serve.sh" % Path(report["path"]).name,
        "```",
        "",
        "For an architecture without a vLLM adapter, use",
        "`deploy/glp-universal/serve.py`.",
        "",
        "## Boundary",
        "",
        "GLP is runtime activation steering: `h <- h - alpha * (h . d) d` at the",
        "listed residual layers. It is not a checkpoint, quantization, distillation,",
        "training, or a smaller model. The base weights stay on the serving host.",
        "",
        "The vector is a few hundred KB and changes behaviour only while loaded.",
        "Review the provenance and the paired evaluation before serving it.",
    ]
    if notes:
        lines.extend(["", "## Notes", "", notes])
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Publish a GLP vector to Hugging Face.")
    parser.add_argument("--vector", required=True)
    parser.add_argument("--repo", required=True, help="namespace/name")
    parser.add_argument("--base", required=True)
    parser.add_argument("--revision", default="")
    parser.add_argument("--notes", default="")
    parser.add_argument("--private", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    report = glp.inspect(args.vector)
    vector = Path(args.vector)
    manifest = {
        "format": "GLP",
        "spec_version": report["spec_version"],
        "mode": report["mode"],
        "hook_point": report["hook_point"],
        "base_model": args.base,
        "base_revision": args.revision or None,
        "layers": report["layers"],
        "layer_count": report["layer_count"],
        "width": report["width"],
        "rank": report["rank"],
        "alpha_default": report["alpha_default"],
        "sha256": report["sha256"],
        "file": vector.name,
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "tool": "voidai glp",
        "boundary": report["boundary"],
    }
    if args.dry_run:
        print(json.dumps(manifest, indent=2, sort_keys=True))
        return 0

    try:
        from huggingface_hub import HfApi, hf_hub_download
    except ImportError:
        raise SystemExit("huggingface_hub is required: pip install huggingface_hub")

    api = HfApi()
    api.create_repo(args.repo, repo_type="model", private=args.private, exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        card_path = folder / "README.md"
        card_path.write_text(card(report, args.base, args.revision, args.notes), encoding="utf-8")
        manifest_path = folder / "glp-manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        api.upload_file(path_or_fileobj=str(vector), path_in_repo=vector.name, repo_id=args.repo)
        api.upload_file(path_or_fileobj=str(card_path), path_in_repo="README.md", repo_id=args.repo)
        api.upload_file(path_or_fileobj=str(manifest_path), path_in_repo="glp-manifest.json", repo_id=args.repo)
    downloaded = hf_hub_download(args.repo, vector.name)
    if sha256(Path(downloaded)) != report["sha256"]:
        raise SystemExit("uploaded vector does not match the local SHA-256")
    print("published %s to %s (%s)" % (vector.name, args.repo, report["sha256"][:16]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
