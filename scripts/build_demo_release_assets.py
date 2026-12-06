#!/usr/bin/env python3
"""Build the tiny GPT/Astra demo assets attached to a VOIDAI release.

The release manifest must cover every published artifact, so the demo files are
generated before the manifest is signed instead of being uploaded by hand.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DEMO_FILES = {
    "voidai-gpt-tiny-demo.pt": ("gpt/voidai-gpt-tiny/pytorch_model.pt",),
    "voidai-gpt-tiny-demo-tokenizer.json": ("gpt/voidai-gpt-tiny/tokenizer.json",),
    "voidai-astra-tiny-demo.pt": ("astra/voidai-astra-tiny.pt",),
    "voidai-astra-tiny-demo-tokenizer.json": ("astra/voidai-astra-tiny-tokenizer.json",),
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default="release-assets")
    parser.add_argument("--simulate-dir", default="", help="Reuse an existing simulation output")
    parser.add_argument("--steps", type=int, default=50)
    args = parser.parse_args(argv)

    out = Path(args.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    if args.simulate_dir:
        work = Path(args.simulate_dir).resolve()
    else:
        work = Path(tempfile.mkdtemp(prefix="voidai-demo-"))
        subprocess.run(
            [
                sys.executable,
                "scripts/simulate_full_build.py",
                "--out-dir",
                str(work),
                "--steps",
                str(args.steps),
            ],
            cwd=ROOT,
            check=True,
        )

    for dest_name, source_parts in DEMO_FILES.items():
        source = work.joinpath(*source_parts)
        if not source.is_file():
            raise SystemExit("missing demo source: %s" % source)
        shutil.copy2(source, out / dest_name)

    manifest = {
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": "pipeline-demo",
        "note": (
            "%d-step CPU demos from the current release pipeline. Not production "
            "weights. Full GPT/Astra builds require a CUDA runner and a reviewed corpus."
            % args.steps
        ),
        "files": {
            name: {"bytes": (out / name).stat().st_size, "sha256": sha256(out / name)}
            for name in sorted(DEMO_FILES)
        },
    }
    manifest_path = out / "voidai-models-demo.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    for name in sorted(DEMO_FILES) + ["voidai-models-demo.json"]:
        write_sidecar(out / name)

    print("demo assets written to %s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
