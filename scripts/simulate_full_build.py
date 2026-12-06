#!/usr/bin/env python3
"""Run the full GPT and Astra pipelines in tiny simulation mode on CPU.

This exercises the same corpus, training, evaluation, packaging, and metadata
steps as the full build. It does not produce production weights.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run(command: list[str]) -> None:
    print("+ " + " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def collect(label: str, root: Path) -> dict:
    weights = sorted(
        path for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in {".pt", ".pth", ".safetensors"}
    )
    if not weights:
        raise SystemExit("simulation produced no %s weight file" % label)
    return {
        "path": str(root),
        "files": {
            path.name: {"bytes": path.stat().st_size, "sha256": sha256(path)}
            for path in weights
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default="dist/simulate")
    parser.add_argument("--steps", type=int, default=5)
    parser.add_argument("--gpt-data", default="", help="Optional extra corpus for the GPT simulation")
    parser.add_argument("--astra-data", default="", help="Optional conversation data for the Astra simulation")
    args = parser.parse_args(argv)

    out = Path(args.out_dir).expanduser().resolve()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    started = time.time()

    gpt_cmd = [
        sys.executable, "scripts/voidai_gpt_build.py",
        "--mode", "tiny",
        "--steps", str(args.steps),
        "--batch-size", "4",
        "--grad-accum", "1",
        "--out-dir", str(out / "gpt"),
    ]
    if args.gpt_data:
        gpt_cmd.extend(["--data", args.gpt_data])
    run(gpt_cmd)

    astra_cmd = [
        sys.executable, "scripts/astra_full_build.py",
        "--mode", "tiny",
        "--steps", str(args.steps),
        "--skip-scan",
        "--out-dir", str(out / "astra"),
    ]
    if args.astra_data:
        astra_cmd.extend(["--data", args.astra_data])
    run(astra_cmd)

    gpt_dir = (out / "gpt" / "model-dir.txt").read_text(encoding="utf-8").strip()
    gpt_root = Path(gpt_dir)
    if not gpt_root.is_absolute():
        gpt_root = ROOT / gpt_root
    manifest = {
        "mode": "simulation",
        "production_weights": False,
        "steps": args.steps,
        "duration_seconds": round(time.time() - started, 1),
        "gpt": collect("GPT", gpt_root),
        "astra": collect("Astra", out / "astra"),
        "commands": {"gpt": gpt_cmd, "astra": astra_cmd},
        "boundaries": [
            "Tiny CPU simulation, not a production model.",
            "Full weights need a CUDA runner and reviewed data.",
        ],
    }
    manifest_path = out / "simulate-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("wrote %s" % manifest_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
