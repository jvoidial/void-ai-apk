#!/usr/bin/env python3
"""Assemble a VOIDASI GPT model repository and upload it to Hugging Face.

The training run writes ``merged/``, ``adapter/``, and ``training_report.json``.
This script renders the card, stages the complete repository, refuses host-path
leaks, and uploads the staged folder. It never prints the token.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RENDERER = ROOT / "scripts" / "render_own_model_card.py"
HOST_MARKERS = ("/tmp/", "/workspace/", "/home/", "/Users/")


def stage(model_dir: Path, card_dir: Path, output: Path) -> list[Path]:
    merged = model_dir / "merged"
    adapter = model_dir / "adapter"
    report = model_dir / "training_report.json"
    if not (merged / "config.json").is_file():
        raise SystemExit("merged model is missing config.json: %s" % merged)
    if not report.is_file():
        raise SystemExit("training report is missing: %s" % report)
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    for item in merged.iterdir():
        if item.is_file():
            shutil.copy2(item, output / item.name)
    if adapter.is_dir():
        shutil.copytree(adapter, output / "adapter")
    for name in ("README.md", "MODEL_STATUS.json", "TRAINING.md", "training_report.json"):
        source = card_dir / name
        if source.is_file():
            shutil.copy2(source, output / name)
    return sorted(item for item in output.rglob("*") if item.is_file())


def scan_host_paths(path: Path) -> list[dict]:
    found = []
    for item in path.rglob("*"):
        if not item.is_file() or item.suffix in {".safetensors", ".bin", ".pt"}:
            continue
        try:
            text = item.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if any(marker in line for marker in HOST_MARKERS):
                found.append({"file": str(item.relative_to(path)), "line": number, "text": line[:120]})
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", default="dist/voidasi-gpt-0.6b-v3")
    parser.add_argument("--eval", default="", help="eval_local.py result JSON")
    parser.add_argument("--repo-id", default="VOIDASI/voidasi-gpt-0.6b")
    parser.add_argument("--stage", default="", help="staging directory (default: <model-dir>/publish)")
    parser.add_argument("--public", action="store_true", help="make the repository public")
    parser.add_argument("--dry-run", action="store_true", help="render and stage, but do not upload")
    args = parser.parse_args(argv)

    model_dir = Path(args.model_dir).resolve()
    stage_dir = Path(args.stage).resolve() if args.stage else model_dir / "publish"
    card_dir = model_dir / "card"
    command = [sys.executable, str(RENDERER), "--report", str(model_dir / "training_report.json"),
               "--out-dir", str(card_dir)]
    if args.eval:
        command += ["--eval", str(Path(args.eval).resolve())]
    rendered = subprocess.run(command, cwd=str(ROOT), capture_output=True, text=True)
    if rendered.returncode != 0:
        raise SystemExit("card render failed: %s" % (rendered.stderr or rendered.stdout).strip()[-500:])

    files = stage(model_dir, card_dir, stage_dir)
    leaks = scan_host_paths(stage_dir)
    plan = {
        "model_dir": str(model_dir),
        "stage": str(stage_dir),
        "repo_id": args.repo_id,
        "public": bool(args.public),
        "files": [str(item.relative_to(stage_dir)) for item in files],
        "bytes": sum(item.stat().st_size for item in files),
        "host_path_leaks": leaks,
        "uploaded": False,
    }
    if leaks:
        print(json.dumps(plan, indent=2))
        raise SystemExit("refusing to publish: staged card contains host paths")
    if args.dry_run:
        print(json.dumps(plan, indent=2))
        return 0

    token = os.environ.get("HF_TOKEN", "")
    if not token:
        raise SystemExit("HF_TOKEN is required for upload")
    try:
        from huggingface_hub import HfApi
    except ImportError:
        raise SystemExit("install huggingface_hub first: pip install huggingface_hub")

    api = HfApi(token=token)
    api.create_repo(args.repo_id, repo_type="model", private=not args.public, exist_ok=True)
    api.upload_folder(
        repo_id=args.repo_id,
        repo_type="model",
        folder_path=str(stage_dir),
        commit_message="Publish VOIDASI GPT 0.6B preview",
        ignore_patterns=["*.log", "*.pid", "checkpoint-*/*"],
    )
    plan["uploaded"] = True
    plan["url"] = "https://huggingface.co/%s" % args.repo_id
    print(json.dumps(plan, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
