#!/usr/bin/env python3
"""Build a full VOIDAI GPT checkpoint from licensed repository and user data.

This is the from-scratch GPT pipeline in ``voidai-gpt/``. It is separate from
the Astra QLoRA path. ``--mode auto`` picks ``tiny`` on CPU and ``base`` on a
CUDA host. A production-quality model also needs a large, reviewed corpus
passed with ``--data``; the repository docs alone are only a smoke corpus.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = {
    "tiny": ROOT / "voidai-gpt" / "configs" / "tiny.json",
    "small": ROOT / "voidai-gpt" / "configs" / "small.json",
    "base": ROOT / "voidai-gpt" / "configs" / "base.json",
    "medium": ROOT / "voidai-gpt" / "configs" / "medium.json",
    "1b": ROOT / "voidai-gpt" / "configs" / "1b.json",
}
DEFAULT_STEPS = {
    "tiny": 1200,
    "small": 5000,
    "base": 20000,
    "medium": 50000,
    "1b": 100000,
}
DEFAULT_BATCH = {"tiny": 8, "small": 8, "base": 8, "medium": 4, "1b": 1}
DEFAULT_GRAD_ACCUM = {"tiny": 1, "small": 1, "base": 4, "medium": 8, "1b": 16}
REPO_CORPUS = (
    "astra/system_prompt.txt",
    "README.md",
    "AGENTS.md",
    "CHANGELOG.md",
    "docs/BOT.md",
    "docs/QUANTUM.md",
    "docs/VOIDAI_GPT_REPO_SCAN.md",
    "voidai-gpt/data/sample.txt",
)
TEXT_SUFFIXES = {".txt", ".md", ".rst", ".json", ".jsonl", ".ndjson"}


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


def cuda_available() -> bool:
    try:
        import torch

        return bool(torch.cuda.is_available())
    except Exception:
        return False


def resolve_mode(requested: str) -> str:
    if requested != "auto":
        return requested
    return "base" if cuda_available() else "tiny"


def resolve_dtype(requested: str) -> str:
    if requested != "auto":
        return requested
    return "bfloat16" if cuda_available() else "float32"


def _document_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix not in {".json", ".jsonl", ".ndjson"}:
        return path.read_text(encoding="utf-8")
    parts = []
    if suffix in {".jsonl", ".ndjson"}:
        lines = path.read_text(encoding="utf-8").splitlines()
    else:
        raw = json.loads(path.read_text(encoding="utf-8"))
        lines = [json.dumps(raw)]
    for line in lines:
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            parts.append(line)
            continue
        if isinstance(item, str):
            parts.append(item)
        elif isinstance(item, dict) and isinstance(item.get("text"), str):
            parts.append(item["text"])
        elif isinstance(item, dict) and isinstance(item.get("messages"), list):
            turns = []
            for message in item["messages"]:
                if not isinstance(message, dict):
                    continue
                content = message.get("content")
                if isinstance(content, list):
                    content = " ".join(
                        str(part.get("text", "")) for part in content if isinstance(part, dict)
                    )
                if content:
                    turns.append("<|%s|>\n%s\n" % (message.get("role") or "user", content))
            if turns:
                parts.append("".join(turns))
        elif isinstance(item, dict) and isinstance(item.get("content"), str):
            parts.append(item["content"])
    return "\n".join(parts)


def build_corpus(seed_path: Path, extra_paths: list[str], out_path: Path) -> dict:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    documents = 0
    chars = 0
    with out_path.open("w", encoding="utf-8") as handle:
        for relative in REPO_CORPUS:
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
                    handle.write(line if line.endswith("\n") else line + "\n")
                    documents += 1
        for value in extra_paths:
            path = Path(value).expanduser()
            if not path.exists():
                raise SystemExit("extra corpus path does not exist: %s" % path)
            files = [path] if path.is_file() else sorted(
                item for item in path.rglob("*") if item.is_file() and item.suffix.lower() in TEXT_SUFFIXES
            )
            for item in files:
                text = _document_text(item).strip()
                if not text:
                    continue
                handle.write(json.dumps({"text": text}, ensure_ascii=False) + "\n")
                documents += 1
                chars += len(text)
    return {"documents": documents, "chars": chars, "path": path_label(out_path)}


def build_gpt(
    out_dir: Path,
    mode: str,
    steps: int,
    batch_size: int,
    grad_accum: int,
    dtype: str,
    tokenizer: str,
    corpus: Path,
    resume: str | None,
    compile_model: bool,
) -> dict:
    if mode not in CONFIGS:
        raise SystemExit("unknown GPT mode: %s" % mode)
    if mode in {"base", "medium", "1b"} and not cuda_available():
        raise SystemExit(
            "%s needs CUDA for a practical run. Use --mode tiny or small on CPU, "
            "or run on a GPU host." % mode
        )
    work = out_dir / mode
    if work.exists():
        shutil.rmtree(work)
    data_dir = work / "data"
    ckpt_dir = work / "checkpoint"
    work.mkdir(parents=True, exist_ok=True)
    run([
        sys.executable, "voidai-gpt/prepare.py",
        "--input", str(corpus),
        "--out-dir", str(data_dir),
        "--val-fraction", "0.05",
        "--tokenizer", tokenizer,
    ])
    train = [
        sys.executable, "voidai-gpt/train.py",
        "--config", str(CONFIGS[mode]),
        "--data-dir", str(data_dir),
        "--out-dir", str(ckpt_dir),
        "--max-steps", str(steps),
        "--batch-size", str(batch_size),
        "--grad-accum", str(grad_accum),
        "--dtype", dtype,
        "--eval-interval", str(max(50, steps // 4)),
        "--eval-iters", "5",
        "--log-interval", "25",
        "--save-interval", str(max(100, steps // 2)),
        "--sample", "User: Who are you?\nAssistant:",
        "--sample-tokens", "80",
    ]
    if resume:
        train.extend(["--resume", resume])
    if compile_model:
        train.append("--compile")
    run(train)

    checkpoint = ckpt_dir / "ckpt.pt"
    tokenizer_path = data_dir / "tokenizer.json"
    if not checkpoint.exists():
        raise SystemExit("training did not produce %s" % checkpoint)
    model_dir = out_dir / ("voidai-gpt-%s" % mode)
    model_dir.mkdir(parents=True, exist_ok=True)
    artifact = model_dir / "pytorch_model.pt"
    artifact_tokenizer = model_dir / "tokenizer.json"
    artifact_config = model_dir / "config.json"
    shutil.copy2(checkpoint, artifact)
    shutil.copy2(tokenizer_path, artifact_tokenizer)
    shutil.copy2(CONFIGS[mode], artifact_config)
    for name in ("model.py", "tokenizer.py", "serve.py"):
        shutil.copy2(ROOT / "voidai-gpt" / name, model_dir / name)
    (model_dir / (artifact.name + ".sha256")).write_text(sha256(artifact) + "\n", encoding="utf-8")
    (model_dir / "README.md").write_text(
        "# VOIDAI GPT (%s)\n\n"
        "From-scratch VOIDAI GPT checkpoint trained with the repository pipeline.\n"
        "This is a custom PyTorch architecture, not a Transformers/TGI model.\n"
        "Serve it with the included `serve.py`, or use the `voidai-gpt` server.\n" % mode,
        encoding="utf-8",
    )

    generated = run([
        sys.executable, "voidai-gpt/generate.py",
        "--ckpt", str(artifact),
        "--tokenizer", str(artifact_tokenizer),
        "--prompt", "User: Who are you?\nAssistant:",
        "--max-new-tokens", "80",
        "--temperature", "0.7",
    ], capture=True)
    (out_dir / ("voidai-gpt-%s-sample.txt" % mode)).write_text(generated.stdout, encoding="utf-8")
    print(generated.stdout.strip())

    eval_path = out_dir / ("voidai-gpt-%s-eval.json" % mode)
    run([
        sys.executable, "voidai-gpt/eval.py",
        "--ckpt", str(artifact),
        "--data-dir", str(data_dir),
        "--out", str(eval_path),
        "--max-new-tokens", "40",
    ])
    return {
        "artifact": path_label(artifact),
        "tokenizer": path_label(artifact_tokenizer),
        "config": path_label(artifact_config),
        "sample": path_label(out_dir / ("voidai-gpt-%s-sample.txt" % mode)),
        "eval": path_label(eval_path),
        "sha256": sha256(artifact),
        "steps": steps,
        "batch_size": batch_size,
        "grad_accum": grad_accum,
        "dtype": dtype,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("auto", "tiny", "small", "base", "medium", "1b"), default="auto")
    parser.add_argument("--out-dir", default="dist/voidai-gpt-build")
    parser.add_argument("--steps", type=int, default=None)
    parser.add_argument("--batch-size", type=int, default=None)
    parser.add_argument("--grad-accum", type=int, default=None)
    parser.add_argument("--dtype", choices=("auto", "float32", "bfloat16", "float16"), default="auto")
    parser.add_argument("--tokenizer", choices=("byte", "gpt2"), default="byte")
    parser.add_argument("--data", action="append", default=[], help="extra licensed text/JSON/JSONL file or directory")
    parser.add_argument("--resume", default=None)
    parser.add_argument("--compile", action="store_true")
    parser.add_argument("--skip-seed", action="store_true")
    args = parser.parse_args(argv)

    started = time.time()
    out_dir = ROOT / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    mode = resolve_mode(args.mode)
    steps = args.steps if args.steps is not None else DEFAULT_STEPS[mode]
    batch_size = args.batch_size if args.batch_size is not None else DEFAULT_BATCH[mode]
    grad_accum = args.grad_accum if args.grad_accum is not None else DEFAULT_GRAD_ACCUM[mode]
    dtype = resolve_dtype(args.dtype)
    print("mode: %s steps: %s dtype: %s" % (mode, steps, dtype))

    seed_path = ROOT / "astra" / "data" / "seed_conversations.jsonl"
    if not args.skip_seed or not seed_path.exists():
        run([sys.executable, "scripts/astra_seed_data.py", "--out", str(seed_path)])
    corpus = out_dir / "corpus.jsonl"
    corpus_info = build_corpus(seed_path, args.data, corpus)
    result = build_gpt(
        out_dir=out_dir,
        mode=mode,
        steps=steps,
        batch_size=batch_size,
        grad_accum=grad_accum,
        dtype=dtype,
        tokenizer=args.tokenizer,
        corpus=corpus,
        resume=args.resume,
        compile_model=args.compile,
    )

    manifest = {
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "mode": mode,
        "config": str(CONFIGS[mode].relative_to(ROOT)),
        "steps": steps,
        "batch_size": batch_size,
        "grad_accum": grad_accum,
        "dtype": dtype,
        "tokenizer": args.tokenizer,
        "corpus": corpus_info,
        "extra_data": list(args.data),
        "result": result,
        "duration_seconds": round(time.time() - started, 1),
        "boundaries": [
            "This is a from-scratch VOIDAI GPT checkpoint, not GPT-6 Astra.",
            "Repository docs are a smoke corpus. A production model needs a large, reviewed dataset.",
            "No closed-model weights or outputs were downloaded.",
            "The tiny mode is a CPU pipeline test, not a production assistant.",
        ],
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (out_dir / "model-dir.txt").write_text(path_label(out_dir / ("voidai-gpt-%s" % mode)) + "\n", encoding="utf-8")
    report = [
        "# VOIDAI GPT build",
        "",
        f"- Mode: `{mode}`",
        f"- Config: `{manifest['config']}`",
        f"- Steps: `{steps}`",
        f"- Corpus documents: `{corpus_info['documents']}`",
        f"- Corpus characters: `{corpus_info['chars']}`",
        f"- Duration: `{manifest['duration_seconds']}s`",
        f"- Artifact: `{result['artifact']}`",
        f"- SHA-256: `{result['sha256']}`",
        "",
        "## Boundaries",
        "",
    ]
    report.extend("- " + line for line in manifest["boundaries"])
    (out_dir / "BUILD.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("wrote %s" % (out_dir / "manifest.json"))
    print("wrote %s" % (out_dir / "BUILD.md"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
