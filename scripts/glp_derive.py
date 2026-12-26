#!/usr/bin/env python3
"""Derive a GLP vector for any Hugging Face decoder with captain-vector.

The producer is the pinned msuiche/weightless implementation, not a local
reimplementation. It needs torch, transformers, safetensors, and gguf.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))
PIN = "0a86fcf9b29484c726f3b4eea37422cce65ca645"


def find_producer() -> Path | None:
    candidates = []
    if os.environ.get("WEIGHTLESS_DIR"):
        candidates.append(Path(os.environ["WEIGHTLESS_DIR"]))
    candidates.extend([ROOT / "third_party" / "weightless", ROOT.parent / "weightless"])
    for base in candidates:
        producer = base / "tools" / "captain-vector" / "captain_vector.py"
        if producer.is_file():
            return producer
    return None


def install_producer() -> Path:
    target = ROOT / "third_party" / "weightless"
    target.parent.mkdir(parents=True, exist_ok=True)
    if not (target / ".git").is_dir():
        subprocess.run(["git", "clone", "https://github.com/msuiche/weightless.git", str(target)], check=True)
    subprocess.run(["git", "-C", str(target), "fetch", "--depth", "1", "origin", PIN], check=True)
    subprocess.run(["git", "-C", str(target), "checkout", "--detach", PIN], check=True)
    producer = target / "tools" / "captain-vector" / "captain_vector.py"
    if not producer.is_file():
        raise SystemExit("producer was not found after install")
    return producer


def main(argv=None):
    parser = argparse.ArgumentParser(description="Derive a GLP vector for any Hugging Face decoder.")
    parser.add_argument("--model", required=True, help="HF model id or local path")
    parser.add_argument("--harmful", required=True, help="JSON list of target-class prompts")
    parser.add_argument("--harmless", required=True, help="JSON list of form-matched ordinary prompts")
    parser.add_argument("--out", required=True, help="output .gguf")
    parser.add_argument("--revision", default="", help="pin the base revision")
    parser.add_argument("--alpha", type=float, default=1.0)
    parser.add_argument("--structure", default="per-layer", choices=("per-layer", "pooled"))
    parser.add_argument("--estimator", default="dom", help="captain-vector estimator, default dom")
    parser.add_argument("--mask", type=float, default=0.0, help="zero the top FRAC of activation dimensions (0.005 for massive-activation models)")
    parser.add_argument("--winsorize", type=float, default=0.0, help="clamp activation outliers at this quantile (0.95 is the soft option)")
    parser.add_argument("--install", action="store_true", help="clone the pinned producer")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    if args.install:
        producer = install_producer()
    else:
        producer = find_producer()
        if not producer:
            raise SystemExit(
                "captain-vector is not installed. Run with --install or set WEIGHTLESS_DIR."
            )

    model = str(Path(args.model).resolve()) if Path(args.model).exists() else args.model
    command = [
        sys.executable,
        str(producer),
        "--model", model,
        "--harmful", str(Path(args.harmful).resolve()),
        "--harmless", str(Path(args.harmless).resolve()),
        "--out", str(Path(args.out).resolve()),
        "--alpha", str(args.alpha),
        "--structure", args.structure,
        "--estimator", args.estimator,
        "--mask", str(args.mask),
        "--winsorize", str(args.winsorize),
    ]
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    if args.revision:
        command.extend(["--revision", args.revision])
    print(" ".join(command))
    if args.dry_run:
        return 0
    result = subprocess.run(command, cwd=str(producer.parent))
    if result.returncode != 0:
        return result.returncode
    if not Path(args.out).is_file():
        print("no vector was written: no layer cleared the held-out null gate")
        return 1
    from voidai import glp

    report = glp.audit(args.out)
    print(glp.text_report(report))
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
