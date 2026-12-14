#!/usr/bin/env python3
"""Build a full VOIDASI student model from an open-weight DeepSeek base.

The pipeline is:

1. an open-weight DeepSeek teacher generates SFT data from owned prompts,
2. QLoRA trains a DeepSeek student base,
3. the adapter is merged into a normal Transformers checkpoint,
4. the merged model gets a model card, manifest, and file hashes.

The default is a dry run. Use ``--run`` on a CUDA host with the training
dependencies and a teacher API key. This script never downloads closed weights
and never publishes anything by itself.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import ownmodel  # noqa: E402

TRAINING_DEPS = ("torch", "transformers", "datasets", "trl", "peft", "accelerate", "bitsandbytes", "unsloth")


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def count_jsonl(path):
    target = Path(path)
    if not target.exists():
        return 0
    with target.open(encoding="utf-8") as handle:
        return sum(1 for line in handle if line.strip())


def run(command, execute):
    print("+ " + " ".join(str(part) for part in command), flush=True)
    if not execute:
        return None
    return subprocess.run(
        [str(part) for part in command],
        cwd=str(ROOT),
        check=True,
        text=True,
        capture_output=True,
    )


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def cuda_ready():
    try:
        import torch

        return bool(torch.cuda.is_available())
    except Exception:
        return False


def missing_training_deps():
    import importlib.util

    return [name for name in TRAINING_DEPS if importlib.util.find_spec(name) is None]


def teacher_command(args, teacher_dir):
    command = [
        sys.executable,
        "training/teacher_dataset.py",
        str(args.prompts),
        "--out-dir",
        str(teacher_dir),
        "--base-url",
        args.teacher_base_url or "<teacher-base-url>",
        "--model",
        args.teacher_model,
        "--api-key-env",
        args.teacher_api_key_env,
        "--system-prompt-file",
        "astra/system_prompt.txt",
        "--prompt-source",
        "owned_prompts",
        "--teacher-license",
        args.teacher_license,
        "--max-tokens",
        str(args.teacher_max_tokens),
        "--temperature",
        str(args.teacher_temperature),
        "--limit",
        str(args.teacher_limit),
    ]
    for enabled, flag in (
        (args.consent, "--consent"),
        (args.attest_open_weight_teacher, "--attest-open-weight-teacher"),
        (args.attest_output_review, "--attest-output-review"),
    ):
        if enabled:
            command.append(flag)
    return command


def train_command(args, teacher_dir, adapter_dir):
    command = [
        sys.executable,
        "training/train_qlora.py",
        "--base-model",
        args.base_model_id,
        "--train",
        str(teacher_dir / "train.jsonl"),
        "--val",
        str(teacher_dir / "val.jsonl"),
        "--output",
        str(adapter_dir),
        "--epochs",
        str(args.epochs),
        "--max-seq-length",
        str(args.max_seq_length),
        "--batch-size",
        str(args.batch_size),
        "--grad-accum",
        str(args.grad_accum),
        "--learning-rate",
        str(args.learning_rate),
        "--rank",
        str(args.rank),
        "--alpha",
        str(args.alpha),
        "--merge",
    ]
    return command


def write_model_card(merged_dir, args, base, teacher_counts):
    license_id = base["license"].lower()
    card = """---
library_name: transformers
pipeline_tag: text-generation
license: %s
base_model: %s
---

# VOIDASI full model

This is a VOIDASI behaviour and voice fine-tune of `%s`.

- Base: `%s`
- Base licence: %s
- Teacher: `%s`
- Training examples: %s
- Weightless layer: symbolic calibration and replay labels, not neural weights
- Boundary: not sentient, not conscious, not a medical device, and not a claim of
  general intelligence

The model was trained with QLoRA and merged to a 16-bit Transformers checkpoint.
Use the VOIDAI Astra system prompt at inference time:

```python
from transformers import AutoModelForCausalLM, AutoTokenizer

model = AutoModelForCausalLM.from_pretrained("PATH")
tokenizer = AutoTokenizer.from_pretrained("PATH")
```

Keep the base licence and NOTICE files with the merged weights. Do not describe
this checkpoint as sentient, omniscient, or medically diagnostic.
""" % (
        license_id,
        base["id"],
        base["family"],
        base["id"],
        base["license"],
        args.teacher_model,
        teacher_counts.get("accepted", "unknown"),
    )
    (Path(merged_dir) / "README.md").write_text(card, encoding="utf-8")
    shutil.copy2(ROOT / "astra" / "system_prompt.txt", Path(merged_dir) / "SYSTEM_PROMPT.txt")
    (Path(merged_dir) / "WEIGHTLESS_DISCLOSURE.txt").write_text(
        "Weightless symbolic calibration only. No neural weights, no gradient "
        "updates, no sentience, no brain measurement, and no quantum cognition.\n",
        encoding="utf-8",
    )


def build(args):
    base = ownmodel.BASE_MODELS[args.base]
    out_dir = Path(args.out_dir)
    teacher_dir = Path(args.teacher_data)
    adapter_dir = Path(args.adapter_dir)
    merged_dir = Path(str(adapter_dir) + "-merged")
    execute = bool(args.run)

    plan = {
        "kind": "voidasi-full-build",
        "dry_run": not execute,
        "base": base,
        "teacher": {
            "model": args.teacher_model,
            "license": args.teacher_license,
            "base_url": args.teacher_base_url or None,
            "api_key_env": args.teacher_api_key_env,
        },
        "paths": {
            "out_dir": str(out_dir),
            "teacher_data": str(teacher_dir),
            "adapter": str(adapter_dir),
            "merged": str(merged_dir),
        },
        "stages": [],
    }

    if not execute:
        plan["stages"] = [
            {"name": "teacher", "command": teacher_command(args, teacher_dir)},
            {"name": "train", "command": train_command(args, teacher_dir, adapter_dir)},
            {"name": "package", "merged": str(merged_dir)},
        ]
        return plan

    require(args.consent, "--consent is required")
    require(args.attest_open_weight_teacher, "--attest-open-weight-teacher is required")
    require(args.attest_output_review, "--attest-output-review is required")
    if not args.skip_teacher:
        require(args.teacher_base_url, "--teacher-base-url is required with --run")
        require(Path(args.prompts).is_file(), "prompt file does not exist: %s" % args.prompts)
        require(
            os.environ.get(args.teacher_api_key_env),
            "teacher API key env var is empty: %s" % args.teacher_api_key_env,
        )
    if not args.skip_train:
        require(cuda_ready(), "QLoRA needs CUDA; run this on a GPU host")
        missing = missing_training_deps()
        require(not missing, "missing training dependencies: %s" % ", ".join(missing))

    out_dir.mkdir(parents=True, exist_ok=True)

    if not args.skip_teacher:
        result = run(teacher_command(args, teacher_dir), execute)
        plan["stages"].append({
            "name": "teacher",
            "returncode": result.returncode,
            "stdout": result.stdout[-2000:],
        })
    teacher_manifest = teacher_dir / "teacher-manifest.json"
    require(teacher_manifest.is_file(), "teacher manifest is missing: %s" % teacher_manifest)
    teacher_counts = json.loads(teacher_manifest.read_text(encoding="utf-8"))["counts"]

    if not args.skip_train:
        result = run(train_command(args, teacher_dir, adapter_dir), execute)
        plan["stages"].append({
            "name": "train",
            "returncode": result.returncode,
            "stdout": result.stdout[-2000:],
        })

    require(merged_dir.is_dir(), "merged model directory is missing: %s" % merged_dir)
    weight_files = list(merged_dir.glob("*.safetensors")) + list(merged_dir.glob("pytorch_model*.bin"))
    require(weight_files, "merged model has no weight file: %s" % merged_dir)
    require((merged_dir / "config.json").is_file(), "merged model has no config.json")

    write_model_card(merged_dir, args, base, teacher_counts)
    artifacts = {}
    for path in sorted(merged_dir.iterdir()):
        if path.is_file() and path.suffix in {".json", ".safetensors", ".bin", ".txt", ".md"}:
            artifacts[path.name] = sha256(path)
    manifest = {
        **plan,
        "dry_run": False,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "teacher_counts": teacher_counts,
        "artifacts": artifacts,
        "boundaries": list(ownmodel.BOUNDARIES),
    }
    (out_dir / "voidasi-full-manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (out_dir / "README.md").write_text(
        "# VOIDASI full build\n\n"
        "Model: `%s`\n\n"
        "Merged model: `%s`\n\n"
        "Manifest: `voidasi-full-manifest.json`\n" % (base["id"], merged_dir),
        encoding="utf-8",
    )
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", choices=sorted(ownmodel.BASE_MODELS),
                        default="deepseek-r1-qwen3-8b")
    parser.add_argument("--teacher-base-url", default="")
    parser.add_argument("--teacher-model", default="deepseek-v4.1-flash-1214")
    parser.add_argument("--teacher-api-key-env", default="DEEPSEEK_API_KEY")
    parser.add_argument("--teacher-license", default="MIT")
    parser.add_argument("--teacher-max-tokens", type=int, default=2048)
    parser.add_argument("--teacher-temperature", type=float, default=0.7)
    parser.add_argument("--teacher-limit", type=int, default=0)
    parser.add_argument("--prompts", default="training/eval_prompts.jsonl")
    parser.add_argument("--out-dir", default="dist/voidasi-full")
    parser.add_argument("--teacher-data", default="dist/voidasi-full/teacher")
    parser.add_argument("--adapter-dir", default="dist/voidasi-full/adapter")
    parser.add_argument("--epochs", type=float, default=2.0)
    parser.add_argument("--max-seq-length", type=int, default=4096)
    parser.add_argument("--batch-size", type=int, default=2)
    parser.add_argument("--grad-accum", type=int, default=4)
    parser.add_argument("--learning-rate", type=float, default=2e-4)
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--alpha", type=int, default=32)
    parser.add_argument("--skip-teacher", action="store_true")
    parser.add_argument("--skip-train", action="store_true")
    parser.add_argument("--consent", action="store_true")
    parser.add_argument("--attest-open-weight-teacher", action="store_true")
    parser.add_argument("--attest-output-review", action="store_true")
    parser.add_argument("--run", action="store_true",
                        help="execute; the default is a dry-run plan")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    args.base_model_id = ownmodel.BASE_MODELS[args.base]["id"]

    result = build(args)
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else
          ("dry run; pass --run on a CUDA host\n" + json.dumps(result, indent=2, sort_keys=True)
           if result.get("dry_run") else "wrote %s" % (Path(args.out_dir) / "voidasi-full-manifest.json")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
