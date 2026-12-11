#!/usr/bin/env python3
"""Build a VOIDAI Astra training artifact end to end.

The default CPU path trains the small from-scratch VOIDAI GPT demo so the
pipeline can be verified on any machine. The QLoRA path requires CUDA and the
training extras. This script never downloads closed weights.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS_FILES = (
    "astra/system_prompt.txt",
    "README.md",
    "AGENTS.md",
    "CHANGELOG.md",
    "docs/BOT.md",
    "docs/QUANTUM.md",
    "docs/VOIDAI_GPT_REPO_SCAN.md",
    "voidai-gpt/data/sample.txt",
)


def run(command: list[str], cwd: Path = ROOT, capture: bool = False) -> subprocess.CompletedProcess:
    print("+ " + " ".join(str(part) for part in command), flush=True)
    return subprocess.run(
        [str(part) for part in command],
        cwd=str(cwd),
        check=True,
        text=True,
        capture_output=capture,
    )


def path_label(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def has_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def cuda_available() -> bool:
    try:
        import torch

        return bool(torch.cuda.is_available())
    except Exception:
        return False


def resolve_mode(requested: str) -> str:
    if requested != "auto":
        return requested
    if cuda_available() and has_module("unsloth") and has_module("trl"):
        return "qlora"
    return "tiny"


def ensure_scan(refresh: bool) -> None:
    scan_path = ROOT / "astra" / "sources" / "latest.json"
    if refresh or not scan_path.exists():
        run(
            [
                sys.executable,
                "scripts/astra_source_scan.py",
                "--limit-per-org",
                "10",
                "--delay",
                "0.35",
            ]
        )
    else:
        print(f"using existing source scan: {scan_path}")


def build_seed() -> Path:
    seed_path = ROOT / "astra" / "data" / "seed_conversations.jsonl"
    run([sys.executable, "scripts/astra_seed_data.py", "--out", str(seed_path)])
    return seed_path


def build_dataset(seed_path: Path, data_path: str | None = None) -> dict:
    out_dir = ROOT / "astra" / "data"
    input_path = Path(data_path).expanduser() if data_path else seed_path
    if not input_path.exists():
        raise SystemExit("dataset path does not exist: %s" % input_path)
    run(
        [
            sys.executable,
            "training/build_dataset.py",
            str(input_path),
            "--system-prompt-file",
            "astra/system_prompt.txt",
            "--out-dir",
            str(out_dir),
        ]
    )
    counts = {}
    for split in ("train", "val", "test"):
        path = out_dir / f"{split}.jsonl"
        counts[split] = sum(1 for line in path.open(encoding="utf-8") if line.strip())
    return counts


def build_corpus(seed_path: Path, out_path: Path) -> dict:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    documents = 0
    chars = 0
    with out_path.open("w", encoding="utf-8") as handle:
        for relative in CORPUS_FILES:
            path = ROOT / relative
            if not path.exists():
                continue
            text = path.read_text(encoding="utf-8").strip()
            if not text:
                continue
            handle.write(json.dumps({"text": text}, ensure_ascii=False) + "\n")
            documents += 1
            chars += len(text)
        with seed_path.open(encoding="utf-8") as seed:
            for line in seed:
                if line.strip():
                    handle.write(line)
                    documents += 1
    return {"documents": documents, "chars": chars, "path": path_label(out_path)}


def build_tiny(out_dir: Path, corpus: Path, steps: int) -> dict:
    work = out_dir / "tiny"
    data_dir = work / "data"
    ckpt_dir = work / "checkpoint"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)

    run(
        [
            sys.executable,
            "voidai-gpt/prepare.py",
            "--input",
            str(corpus),
            "--out-dir",
            str(data_dir),
            "--val-fraction",
            "0.05",
        ]
    )
    run(
        [
            sys.executable,
            "voidai-gpt/train.py",
            "--config",
            "voidai-gpt/configs/tiny.json",
            "--data-dir",
            str(data_dir),
            "--out-dir",
            str(ckpt_dir),
            "--max-steps",
            str(steps),
            "--batch-size",
            "8",
            "--eval-interval",
            str(max(50, steps // 4)),
            "--eval-iters",
            "5",
            "--log-interval",
            "25",
            "--save-interval",
            str(max(100, steps // 2)),
            "--sample",
            "User: Who are you?\nAssistant:",
            "--sample-tokens",
            "80",
        ]
    )

    checkpoint = ckpt_dir / "ckpt.pt"
    tokenizer = data_dir / "tokenizer.json"
    if not checkpoint.exists():
        raise SystemExit(f"training did not produce {checkpoint}")
    artifact = out_dir / "voidai-astra-tiny.pt"
    artifact_tokenizer = out_dir / "voidai-astra-tiny-tokenizer.json"
    shutil.copy2(checkpoint, artifact)
    shutil.copy2(tokenizer, artifact_tokenizer)

    generated = run(
        [
            sys.executable,
            "voidai-gpt/generate.py",
            "--ckpt",
            str(artifact),
            "--tokenizer",
            str(artifact_tokenizer),
            "--prompt",
            "User: Who are you?\nAssistant:",
            "--max-new-tokens",
            "80",
            "--temperature",
            "0.7",
        ],
        capture=True,
    )
    sample_path = out_dir / "sample.txt"
    sample_path.write_text(generated.stdout, encoding="utf-8")
    print(generated.stdout.strip())
    return {
        "artifact": path_label(artifact),
        "tokenizer": path_label(artifact_tokenizer),
        "sample": path_label(sample_path),
        "sha256": {artifact.name: sha256(artifact), artifact_tokenizer.name: sha256(artifact_tokenizer)},
        "steps": steps,
    }


def build_qlora(out_dir: Path, base_model: str, epochs: float) -> dict:
    if not cuda_available():
        raise SystemExit(
            "QLoRA needs CUDA. No GPU is visible in this environment. "
            "Run this on a 24 GB GPU host, or use --mode tiny for the CPU smoke build."
        )
    for module in ("unsloth", "trl", "transformers", "datasets", "peft"):
        if not has_module(module):
            raise SystemExit(
                f"missing training dependency: {module}. "
                "Install training/requirements.txt on the GPU host."
            )
    work = out_dir / "qlora"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)
    run(
        [
            sys.executable,
            "training/train_qlora.py",
            "--base-model",
            base_model,
            "--train",
            "astra/data/train.jsonl",
            "--val",
            "astra/data/val.jsonl",
            "--output",
            str(work / "adapter"),
            "--epochs",
            str(epochs),
            "--max-seq-length",
            "2048",
            "--batch-size",
            "1",
            "--grad-accum",
            "16",
            "--learning-rate",
            "1e-4",
            "--rank",
            "32",
            "--alpha",
            "64",
            "--merge",
        ]
    )
    return {
        "base_model": base_model,
        "adapter": path_label(work / "adapter"),
        "merged": path_label(work / "adapter-merged"),
        "epochs": epochs,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("auto", "tiny", "qlora"), default="auto")
    parser.add_argument("--out-dir", default="dist/astra-build")
    parser.add_argument("--steps", type=int, default=1200, help="Tiny build training steps")
    parser.add_argument("--qlora-base", default="unsloth/gpt-oss-20b")
    parser.add_argument("--qlora-epochs", type=float, default=1.0)
    parser.add_argument(
        "--data",
        default="",
        help="Reviewed conversation JSON/JSONL for QLoRA. Empty uses the repository seed set.",
    )
    parser.add_argument("--refresh-scan", action="store_true")
    parser.add_argument("--skip-scan", action="store_true")
    args = parser.parse_args(argv)

    started = time.time()
    out_dir = ROOT / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    mode = resolve_mode(args.mode)
    print(f"mode: {mode}")

    if not args.skip_scan:
        ensure_scan(args.refresh_scan)

    seed_path = build_seed()
    dataset_counts = build_dataset(seed_path, args.data or None)
    corpus = out_dir / "corpus.jsonl"
    corpus_info = build_corpus(seed_path, corpus)

    if mode == "tiny":
        result = build_tiny(out_dir, corpus, args.steps)
    else:
        result = build_qlora(out_dir, args.qlora_base, args.qlora_epochs)

    manifest = {
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "mode": mode,
        "seed_examples": sum(1 for line in seed_path.open(encoding="utf-8") if line.strip()),
        "dataset": dataset_counts,
        "dataset_source": args.data or str(seed_path),
        "corpus": corpus_info,
        "result": result,
        "duration_seconds": round(time.time() - started, 1),
        "boundaries": [
            "No closed-model weights were downloaded.",
            "No closed-model outputs were scraped.",
            "The tiny build is a pipeline demo, not a production assistant.",
            "QLoRA requires a CUDA host and a reviewed 5k-20k example dataset.",
        ],
    }
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    # Hugging Face reads README.md as the model card. Keep the source card and
    # the staged copy in sync so an upload does not lose the licence metadata.
    model_card = out_dir / "README.md"
    shutil.copy2(ROOT / "astra" / "MODEL_CARD.md", model_card)

    report = [
        "# VOIDAI Astra build",
        "",
        f"- Mode: `{mode}`",
        f"- Seed examples: `{manifest['seed_examples']}`",
        f"- Dataset: `{dataset_counts}`",
        f"- Corpus documents: `{corpus_info['documents']}`",
        f"- Duration: `{manifest['duration_seconds']}s`",
        f"- Artifact: `{result.get('artifact') or result.get('adapter')}`",
        "",
        "## Boundaries",
        "",
    ]
    report.extend(f"- {line}" for line in manifest["boundaries"])
    (out_dir / "BUILD.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"\nwrote {manifest_path}")
    print(f"wrote {out_dir / 'BUILD.md'}")
    print(f"wrote {model_card}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
