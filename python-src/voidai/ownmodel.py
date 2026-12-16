"""Control surface for the full VOIDAI own-model basis.

The production path is a QLoRA fine-tune of a permissively licensed base model
served with vLLM, plus a small on-device LiteRT-LM or llama.cpp fallback. The
from-scratch decoder in ``voidai-gpt/`` stays available as a CPU smoke test and
research path; it is not the production basis.

This module is standard-library only. It reports what is present, prints the
exact training and serving commands, and never downloads weights or reads
credentials.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

BASE_MODELS = {
    "astra": {
        "id": "unsloth/gpt-oss-20b",
        "family": "gpt-oss-20b",
        "license": "Apache-2.0",
        "parameters": "21B MoE, about 3.6B active",
        "qlora_vram": "16-24 GB",
        "serving": "vLLM",
        "note": "OpenAI open-weight base. The closest legal custom GPT basis.",
    },
    "qwen3-8b": {
        "id": "unsloth/Qwen3-8B",
        "family": "Qwen3-8B",
        "license": "Apache-2.0",
        "parameters": "8B dense",
        "qlora_vram": "12-16 GB",
        "serving": "vLLM",
        "note": "Strong general base that fits QLoRA on a 16 GB card.",
    },
    "qwen3-14b": {
        "id": "unsloth/Qwen3-14B",
        "family": "Qwen3-14B",
        "license": "Apache-2.0",
        "parameters": "14B dense",
        "qlora_vram": "16-24 GB",
        "serving": "vLLM",
        "note": "Higher quality than 8B with a larger memory floor.",
    },
    "deepseek-r1-qwen3-8b": {
        "id": "deepseek-ai/DeepSeek-R1-0528-Qwen3-8B",
        "family": "DeepSeek R1 Distill Qwen3 8B",
        "license": "MIT",
        "parameters": "8B dense",
        "qlora_vram": "12-16 GB",
        "serving": "vLLM",
        "note": "MIT-licensed DeepSeek reasoning distillation. Fits QLoRA on a 16 GB card.",
    },
    "deepseek-r1-qwen-32b": {
        "id": "deepseek-ai/DeepSeek-R1-Distill-Qwen-32B",
        "family": "DeepSeek R1 Distill Qwen 32B",
        "license": "MIT",
        "parameters": "32B dense",
        "qlora_vram": "24-48 GB",
        "serving": "vLLM",
        "note": "Higher-quality DeepSeek distillation; needs a larger GPU host.",
    },
}

ONDEVICE_MODELS = {
    "gemma-4-e2b": {
        "runtime": "LiteRT-LM",
        "file": "gemma-4-e2b.litertlm",
        "size_gb": 2.58,
        "text_only_gb": 0.8,
        "license": "Gemma Terms",
        "platforms": ["android"],
        "note": "Best local quality. Download on first run; do not bundle in the APK.",
    },
    "gemma-3-1b": {
        "runtime": "LiteRT-LM or llama.cpp",
        "file": "gemma-3-1b.litertlm",
        "size_gb": 1.0,
        "text_only_gb": 0.55,
        "license": "Gemma Terms",
        "platforms": ["android", "ios"],
        "note": "Smaller fallback for upper-mid-range devices.",
    },
    "qwen3-0.6b": {
        "runtime": "llama.cpp GGUF",
        "file": "qwen3-0.6b-q4_k_m.gguf",
        "size_gb": 0.5,
        "text_only_gb": 0.5,
        "license": "Apache-2.0",
        "platforms": ["android", "ios", "desktop"],
        "note": "Classification and short offline replies. Weakest general quality.",
    },
}

TRAINING_DEPS = (
    "torch",
    "transformers",
    "datasets",
    "trl",
    "peft",
    "accelerate",
    "bitsandbytes",
    "unsloth",
)
SERVING_DEPS = ("vllm",)

BRIDGE_CONTRACT = """window.voidaiLocalModel = {
  available: true,
  generate: function (request) {
    // request: { messages, mode, maxTokens, onToken? }
    // return: Promise<{ text, model, provider: 'on-device' }>
  }
};"""

BOUNDARIES = (
    "The production own model is a QLoRA fine-tune of a permissively licensed base, served with vLLM.",
    "The from-scratch decoder in voidai-gpt/ is a CPU smoke test and research path, not the production basis.",
    "The on-device runtime and model file are not bundled in the APK or IPA. The app checks for a native bridge and falls back to deterministic offline answers.",
    "Full weights need a CUDA host, a reviewed 5k-20k example dataset, and licence review for the chosen base.",
    "No closed-model outputs, scraped weights, or other users' private conversations are used for training.",
    "Teacher-generated data is allowed only from open-weight teachers with reviewed output terms; every record carries provenance and a weightless label.",
    "Symbolic layers are control, diagnostic, and visualization constructs. They are not sentience, consciousness, feelings, or physical measurement.",
)


def _has_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def _cuda_available() -> bool:
    if not _has_module("torch"):
        return False
    try:
        import torch
        return bool(torch.cuda.is_available())
    except Exception:
        return False


def _count_jsonl(path: Path) -> int:
    if not path.is_file():
        return 0
    with path.open(encoding="utf-8") as handle:
        return sum(1 for line in handle if line.strip())


def _first_existing(paths: list[Path]) -> Path | None:
    for path in paths:
        if path.exists():
            return path
    return None


def _dataset_dir(root: Path, base: str) -> Path:
    if base == "astra":
        return root / "astra" / "data"
    return root / "training" / "data"


def _dataset_counts(root: Path, base: str) -> dict:
    out = _dataset_dir(root, base)
    return {split: _count_jsonl(out / ("%s.jsonl" % split)) for split in ("train", "val", "test")}


def status(root: Path = ROOT, base: str = "astra") -> dict:
    root = Path(root)
    if base not in BASE_MODELS:
        raise ValueError("unknown base model: %s" % base)
    info = BASE_MODELS[base]
    counts = _dataset_counts(root, base)
    adapter = _first_existing([
        root / "astra" / "out" / "voidai-astra",
        root / "training" / "out" / "voidai-phb-8b",
        root / "training" / "out" / "voidai-own-model",
    ])
    merged = _first_existing([
        root / "astra" / "out" / "voidai-astra-merged",
        root / "training" / "out" / "voidai-phb-8b-merged",
        root / "training" / "out" / "voidai-own-model-merged",
    ])
    deps = {name: _has_module(name) for name in TRAINING_DEPS}
    serving = {name: _has_module(name) for name in SERVING_DEPS}
    cuda = _cuda_available()
    index_html = root / "android-app" / "app" / "src" / "main" / "assets" / "index.html"
    bridge = index_html.is_file() and "voidaiLocalModel" in index_html.read_text(encoding="utf-8")

    missing = []
    if not cuda:
        missing.append("CUDA GPU with %s VRAM" % info["qlora_vram"])
    for name, present in deps.items():
        if not present:
            missing.append("training dependency: %s" % name)
    if counts["train"] < 10:
        missing.append("reviewed dataset with at least 10 training examples (target 5k-20k)")
    if not adapter:
        missing.append("QLoRA adapter (run `voidai own-model train --run`)")
    if not merged:
        missing.append("merged 16-bit model (train with `--merge`)")
    for name, present in serving.items():
        if not present:
            missing.append("serving dependency: %s" % name)
    if not bridge:
        missing.append("on-device bridge in the shared WebView UI")

    return {
        "ok": True,
        "root": str(root),
        "base": base,
        "base_model": info,
        "dataset": counts,
        "adapter": str(adapter) if adapter else None,
        "merged": str(merged) if merged else None,
        "cuda": cuda,
        "dependencies": {"training": deps, "serving": serving},
        "ondevice_bridge": bridge,
        "ready": {
            "train": cuda and all(deps.values()) and counts["train"] >= 10,
            "serve": bool(merged) and all(serving.values()),
            "ondevice": bridge,
        },
        "missing": missing,
        "boundaries": list(BOUNDARIES),
    }


def dataset(
    input_path: str | Path,
    out_dir: str | Path,
    system_prompt_file: str | Path | None = None,
    facet: str = "",
    source: str = "owned_conversations",
    license: str = "owned",
    consent: bool = False,
    attest_no_closed_model_outputs: bool = False,
    min_messages: int = 2,
    val_ratio: float = 0.1,
    test_ratio: float = 0.1,
    seed: int = 7,
) -> dict:
    input_path = Path(input_path).expanduser()
    out_dir = Path(out_dir).expanduser()
    if not input_path.exists():
        raise FileNotFoundError("dataset input does not exist: %s" % input_path)
    command = [
        sys.executable,
        "training/build_dataset.py",
        str(input_path),
        "--out-dir",
        str(out_dir),
        "--facet",
        facet,
        "--source",
        source,
        "--license",
        license,
        "--min-messages",
        str(min_messages),
        "--val-ratio",
        str(val_ratio),
        "--test-ratio",
        str(test_ratio),
        "--seed",
        str(seed),
    ]
    if system_prompt_file:
        command.extend(["--system-prompt-file", str(system_prompt_file)])
    if consent:
        command.append("--consent")
    if attest_no_closed_model_outputs:
        command.append("--attest-no-closed-model-outputs")
    subprocess.run(command, cwd=str(ROOT), check=True, text=True)
    return {
        "ok": True,
        "out_dir": str(out_dir),
        "counts": {split: _count_jsonl(out_dir / ("%s.jsonl" % split)) for split in ("train", "val", "test")},
        "command": command,
    }


def teacher_dataset(
    prompts: str | Path,
    out_dir: str | Path = "training/data/teacher",
    base_url: str = "",
    model: str = "",
    api_key_env: str = "OPENAI_API_KEY",
    system_prompt_file: str | Path = "astra/system_prompt.txt",
    prompt_source: str = "owned_prompts",
    teacher_license: str = "MIT",
    consent: bool = False,
    attest_open_weight_teacher: bool = False,
    attest_output_review: bool = False,
    max_tokens: int = 2048,
    temperature: float = 0.7,
    timeout: int = 120,
    limit: int = 0,
    val_ratio: float = 0.1,
    test_ratio: float = 0.1,
    seed: int = 7,
) -> dict:
    prompts = Path(prompts).expanduser()
    if not prompts.is_absolute():
        prompts = ROOT / prompts
    out_dir = Path(out_dir).expanduser()
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    command = [
        sys.executable,
        "training/teacher_dataset.py",
        str(prompts),
        "--out-dir",
        str(out_dir),
        "--base-url",
        base_url,
        "--model",
        model,
        "--api-key-env",
        api_key_env,
        "--system-prompt-file",
        str(system_prompt_file),
        "--prompt-source",
        prompt_source,
        "--teacher-license",
        teacher_license,
        "--max-tokens",
        str(max_tokens),
        "--temperature",
        str(temperature),
        "--timeout",
        str(timeout),
        "--limit",
        str(limit),
        "--val-ratio",
        str(val_ratio),
        "--test-ratio",
        str(test_ratio),
        "--seed",
        str(seed),
    ]
    for enabled, flag in (
        (consent, "--consent"),
        (attest_open_weight_teacher, "--attest-open-weight-teacher"),
        (attest_output_review, "--attest-output-review"),
    ):
        if enabled:
            command.append(flag)
    subprocess.run(
        command, cwd=str(ROOT), check=True, text=True,
        stdout=subprocess.DEVNULL,
    )
    manifest_path = out_dir / "teacher-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return {
        "ok": True,
        "out_dir": str(out_dir),
        "manifest": str(manifest_path),
        "counts": manifest["counts"],
        "command": command,
    }


def train(
    base: str = "astra",
    train_path: str | Path = "astra/data/train.jsonl",
    val_path: str | Path = "astra/data/val.jsonl",
    output: str | Path = "training/out/voidai-own-model",
    epochs: float = 2.0,
    max_seq_length: int = 4096,
    batch_size: int = 2,
    grad_accum: int = 4,
    learning_rate: float = 2e-4,
    rank: int = 16,
    alpha: int = 32,
    merge: bool = True,
    dry_run: bool = True,
) -> dict:
    if base not in BASE_MODELS:
        raise ValueError("unknown base model: %s" % base)
    command = [
        sys.executable,
        "training/train_qlora.py",
        "--base-model",
        BASE_MODELS[base]["id"],
        "--train",
        str(train_path),
        "--val",
        str(val_path),
        "--output",
        str(output),
        "--epochs",
        str(epochs),
        "--max-seq-length",
        str(max_seq_length),
        "--batch-size",
        str(batch_size),
        "--grad-accum",
        str(grad_accum),
        "--learning-rate",
        str(learning_rate),
        "--rank",
        str(rank),
        "--alpha",
        str(alpha),
    ]
    if merge:
        command.append("--merge")
    if dry_run:
        command.append("--dry-run")
        return {"ok": True, "dry_run": True, "command": command}
    subprocess.run(command, cwd=str(ROOT), check=True, text=True)
    return {"ok": True, "dry_run": False, "command": command, "output": str(output)}


def serve_command(
    model_path: str | Path = "training/out/voidai-own-model-merged",
    served_name: str = "voidai-own",
    host: str = "0.0.0.0",
    port: int = 8000,
    max_model_len: int = 8192,
    gpu_memory_utilization: float = 0.90,
) -> list[str]:
    return [
        "vllm",
        "serve",
        str(model_path),
        "--served-model-name",
        served_name,
        "--host",
        host,
        "--port",
        str(port),
        "--max-model-len",
        str(max_model_len),
        "--gpu-memory-utilization",
        str(gpu_memory_utilization),
    ]


def serve(
    model_path: str | Path = "training/out/voidai-own-model-merged",
    served_name: str = "voidai-own",
    host: str = "0.0.0.0",
    port: int = 8000,
    max_model_len: int = 8192,
    gpu_memory_utilization: float = 0.90,
    dry_run: bool = True,
) -> dict:
    command = serve_command(
        model_path, served_name, host, port, max_model_len, gpu_memory_utilization
    )
    if dry_run:
        return {"ok": True, "dry_run": True, "command": command}
    if shutil.which("vllm") is None:
        raise RuntimeError("vllm is not installed; install it on the serving host")
    subprocess.run(command, check=True, text=True)
    return {"ok": True, "dry_run": False, "command": command}


def evaluate(
    base_url: str = "http://localhost:8000",
    model: str = "voidai-own",
    prompts: str | Path = "training/eval_prompts.jsonl",
    out: str | Path = "training/out/eval.json",
    max_tokens: int = 512,
    dry_run: bool = True,
) -> dict:
    command = [
        sys.executable,
        "training/eval_local.py",
        "--base-url",
        base_url,
        "--model",
        model,
        "--prompts",
        str(prompts),
        "--out",
        str(out),
        "--max-tokens",
        str(max_tokens),
    ]
    if dry_run:
        return {"ok": True, "dry_run": True, "command": command}
    subprocess.run(command, cwd=str(ROOT), check=True, text=True)
    return {"ok": True, "dry_run": False, "command": command, "out": str(out)}


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ondevice(
    model: str = "gemma-4-e2b",
    file: str | Path | None = None,
    expected_sha256: str | None = None,
) -> dict:
    if model not in ONDEVICE_MODELS:
        raise ValueError("unknown on-device model: %s" % model)
    info = dict(ONDEVICE_MODELS[model])
    result = {
        "ok": True,
        "model": model,
        "info": info,
        "bridge": BRIDGE_CONTRACT,
        "verified": None,
    }
    if file:
        path = Path(file).expanduser()
        if not path.is_file():
            raise FileNotFoundError("on-device model file does not exist: %s" % path)
        digest = sha256_file(path)
        result.update({
            "file": str(path),
            "bytes": path.stat().st_size,
            "sha256": digest,
            "expected_sha256": expected_sha256,
            "verified": expected_sha256 is None or digest.lower() == expected_sha256.lower(),
        })
    return result


def manifest(
    out: str | Path = "training/out/own-model-manifest.json",
    base: str = "astra",
    root: Path = ROOT,
) -> dict:
    root = Path(root)
    data = status(root, base)
    payload = {
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "kind": "own-model-plan",
        "base": base,
        "base_model": data["base_model"],
        "dataset": data["dataset"],
        "adapter": data["adapter"],
        "merged": data["merged"],
        "ready": data["ready"],
        "missing": data["missing"],
        "ondevice": ONDEVICE_MODELS,
        "bridge": BRIDGE_CONTRACT,
        "boundaries": list(BOUNDARIES),
    }
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "out": str(path), "manifest": payload}


def text(data: dict | None = None) -> str:
    data = data if isinstance(data, dict) else status()
    base = data["base_model"]
    lines = [
        "VOIDAI OWN MODEL",
        "- base: %s (%s, %s)" % (data["base"], base["id"], base["license"]),
        "- family: %s" % base["family"],
        "- training ready: %s" % ("yes" if data["ready"]["train"] else "no"),
        "- serving ready: %s" % ("yes" if data["ready"]["serve"] else "no"),
        "- on-device bridge: %s" % ("yes" if data["ready"]["ondevice"] else "no"),
        "- dataset: train %d, val %d, test %d" % (
            data["dataset"]["train"], data["dataset"]["val"], data["dataset"]["test"]
        ),
        "- adapter: %s" % (data["adapter"] or "missing"),
        "- merged: %s" % (data["merged"] or "missing"),
        "- CUDA: %s" % ("yes" if data["cuda"] else "no"),
    ]
    if data["missing"]:
        lines.append("- missing:")
        lines.extend("  - %s" % item for item in data["missing"])
    lines.append("")
    lines.append("Boundaries:")
    lines.extend("- %s" % item for item in data["boundaries"])
    return "\n".join(lines)
