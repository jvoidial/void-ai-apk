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
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import hardware

ROOT = Path(__file__).resolve().parents[2]

BASE_MODELS = {
    "astra": {
        "id": "Qwen/Qwen3-8B",
        "family": "Qwen3-8B",
        "license": "Apache-2.0",
        "parameters": "8B dense",
        "params_b": 8.0,
        "qlora_vram": "12-16 GB",
        "min_vram_gb": 12,
        "serving": "vLLM",
        "note": "Apache-2.0 Qwen3 base. No OpenAI base is required.",
    },
    "qwen3-8b": {
        "id": "Qwen/Qwen3-8B",
        "family": "Qwen3-8B",
        "license": "Apache-2.0",
        "parameters": "8B dense",
        "params_b": 8.0,
        "qlora_vram": "12-16 GB",
        "min_vram_gb": 12,
        "serving": "vLLM",
        "note": "Strong general base that fits QLoRA on a 16 GB card.",
    },
    "qwen3-0.6b": {
        "id": "Qwen/Qwen3-0.6B",
        "family": "Qwen3-0.6B",
        "license": "Apache-2.0",
        "parameters": "0.6B dense",
        "params_b": 0.6,
        "qlora_vram": "CPU or 4 GB",
        "min_vram_gb": 0,
        "serving": "transformers or vLLM",
        "note": "CPU preview base for the public VOIDASI GPT 0.6B checkpoint.",
    },
    "qwen3-14b": {
        "id": "unsloth/Qwen3-14B",
        "family": "Qwen3-14B",
        "license": "Apache-2.0",
        "parameters": "14B dense",
        "params_b": 14.0,
        "qlora_vram": "16-24 GB",
        "min_vram_gb": 16,
        "serving": "vLLM",
        "note": "Higher quality than 8B with a larger memory floor.",
    },
    "deepseek-r1-1.5b": {
        "id": "deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B",
        "family": "DeepSeek-R1-Distill-Qwen-1.5B",
        "license": "MIT",
        "parameters": "1.5B dense",
        "params_b": 1.5,
        "qlora_vram": "CPU or 4 GB",
        "min_vram_gb": 0,
        "serving": "transformers or vLLM",
        "note": "MIT-licensed R1 distill. Smallest real reasoning fine-tune.",
    },
    "deepseek-r1-7b": {
        "id": "deepseek-ai/DeepSeek-R1-Distill-Qwen-7B",
        "family": "DeepSeek-R1-Distill-Qwen-7B",
        "license": "MIT",
        "parameters": "7B dense",
        "params_b": 7.0,
        "qlora_vram": "8-12 GB",
        "min_vram_gb": 8,
        "serving": "vLLM",
        "note": "Fits a free Colab or Kaggle T4 at 4-bit. Best free-tier target.",
    },
    "deepseek-r1-14b": {
        "id": "deepseek-ai/DeepSeek-R1-Distill-Qwen-14B",
        "family": "DeepSeek-R1-Distill-Qwen-14B",
        "license": "MIT",
        "parameters": "14B dense",
        "params_b": 14.0,
        "qlora_vram": "16 GB",
        "min_vram_gb": 16,
        "serving": "vLLM",
        "note": "Stronger reasoning than 7B; needs a 16 GB card at 4-bit.",
    },
    "deepseek-r1-32b": {
        "id": "deepseek-ai/DeepSeek-R1-Distill-Qwen-32B",
        "family": "DeepSeek-R1-Distill-Qwen-32B",
        "license": "MIT",
        "parameters": "32B dense",
        "params_b": 32.0,
        "qlora_vram": "24 GB",
        "min_vram_gb": 24,
        "serving": "vLLM",
        "note": "Largest MIT R1 distill that fits one 24 GB card at 4-bit.",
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
    "The public VOIDASI GPT 0.6B checkpoint is a CPU LoRA preview, not the full production 8B model.",
    "The from-scratch decoder in voidai-gpt/ is a CPU smoke test and research path, not the production basis.",
    "The on-device runtime and model file are not bundled in the APK or IPA. The app checks for a native bridge and falls back to deterministic offline answers.",
    "Full weights need a CUDA host, a reviewed 5k-20k example dataset, and licence review for the chosen base.",
    "Analog optical accelerators such as Microsoft's AOC are a research path: no unit, SDK, or hosted API is published, so training runs on CPU or CUDA only.",
    "No closed-model outputs, scraped weights, or other users' private conversations are used for training.",
    "Symbolic layers are control, diagnostic, and visualization constructs. They are not sentience, consciousness, feelings, or physical measurement.",
)


def _has_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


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


PREVIEW_BASE = "qwen3-0.6b"


def _newest_preview(root: Path) -> Path | None:
    """The most recently trained dist/voidasi-gpt-0.6b* run, if any."""
    best = None
    for path in sorted((Path(root) / "dist").glob("voidasi-gpt-0.6b*")):
        if not path.is_dir():
            continue
        report = path / "training_report.json"
        try:
            stamp = report.stat().st_mtime if report.is_file() else path.stat().st_mtime
        except OSError:
            continue
        if best is None or stamp > best[0]:
            best = (stamp, path)
    return best[1] if best else None


def _artifact_dir(root: Path, base: str = "astra") -> Path:
    """Where training writes adapter/ and merged/ for this base.

    The 0.6B preview lives under dist/ and every other base under training/out/,
    so a preview run must never stand in for a production base.
    """
    override = os.environ.get("VOIDAI_OWN_MODEL_DIR")
    if override:
        return Path(override)
    if base == PREVIEW_BASE:
        return _newest_preview(root) or Path(root) / "dist" / "voidasi-gpt-0.6b"
    return Path(root) / "training" / "out" / "voidai-own-model"


def _artifact_candidates(root: Path, base: str, kind: str) -> list[Path]:
    dirs = [_artifact_dir(root, base)]
    suffix = "-merged" if kind == "merged" else ""
    if base in ("astra", "qwen3-8b"):
        dirs += [
            Path(root) / "astra" / "out" / ("voidai-astra" + suffix),
            Path(root) / "training" / "out" / ("voidai-phb-8b" + suffix),
            Path(root) / "training" / "out" / ("voidai-own-model" + suffix),
        ]
    else:
        dirs.append(Path(root) / "training" / "out" / ("voidai-own-model" + suffix))
    return [path / kind for path in dirs]


def _artifact_base(path: Path) -> str | None:
    """Which base an artifact says it was built from.

    Training writes the report at the run root and the adapter in a subfolder,
    so the parent directory is checked as well.
    """
    path = Path(path)
    for directory in (path, path.parent):
        for name, key in (
            ("training_report.json", "base_model"),
            ("adapter_config.json", "base_model_name_or_path"),
            ("config.json", "_name_or_path"),
        ):
            file = directory / name
            if not file.is_file():
                continue
            try:
                data = json.loads(file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            value = data.get(key) if isinstance(data, dict) else None
            if isinstance(value, str) and value:
                return value
    return None


def _describe_artifact(path: Path | None, info: dict) -> dict | None:
    if path is None:
        return None
    found = _artifact_base(path)
    return {
        "path": str(path),
        "base": found,
        "matches_base": None if found is None else found == info["id"],
    }


def _split_candidates(root: Path, base: str) -> list[Path]:
    """Directories that may hold train/val/test, most specific first.

    The builder writes to training/data by default while train() historically
    read a per-base directory, so both are checked and the first that actually
    contains a train split wins.
    """
    candidates = []
    if base in ("astra", "qwen3-0.6b"):
        candidates.append(root / "astra" / "data")
    candidates.append(root / "training" / "data")
    if base not in ("astra", "qwen3-0.6b"):
        candidates.append(root / "astra" / "data")
    return candidates


def _dataset_dir(root: Path, base: str) -> Path:
    override = os.environ.get("VOIDAI_DATASET_DIR")
    if override:
        return Path(override)
    candidates = _split_candidates(root, base)
    for candidate in candidates:
        if (candidate / "train.jsonl").is_file():
            return candidate
    return candidates[0]


def _dataset_counts(root: Path, base: str) -> dict:
    out = _dataset_dir(root, base)
    return {split: _count_jsonl(out / ("%s.jsonl" % split)) for split in ("train", "val", "test")}


def status(root: Path = ROOT, base: str = "astra") -> dict:
    root = Path(root)
    if base not in BASE_MODELS:
        raise ValueError("unknown base model: %s" % base)
    info = BASE_MODELS[base]
    counts = _dataset_counts(root, base)
    adapter = _first_existing(_artifact_candidates(root, base, "adapter"))
    merged = _first_existing(_artifact_candidates(root, base, "merged"))
    artifacts = {
        "adapter": _describe_artifact(adapter, info),
        "merged": _describe_artifact(merged, info),
    }
    deps = {name: _has_module(name) for name in TRAINING_DEPS}
    serving = {name: _has_module(name) for name in SERVING_DEPS}
    probed = hardware.local()
    cuda = probed["devices"]["cuda"]["available"]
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
    for kind in ("adapter", "merged"):
        found = artifacts[kind]
        if found and found["matches_base"] is False:
            missing.append(
                "%s at %s was built from %s, not %s (train this base or point "
                "VOIDAI_OWN_MODEL_DIR at it)" % (kind, found["path"], found["base"], info["id"])
            )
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
        "artifacts": artifacts,
        "cuda": cuda,
        "hardware": hardware.summary(probed),
        "dependencies": {"training": deps, "serving": serving},
        "ondevice_bridge": bridge,
        "ready": {
            "train": cuda and all(deps.values()) and counts["train"] >= 10,
            "serve": bool(merged)
            and artifacts["merged"]["matches_base"] is not False
            and all(serving.values()),
            "ondevice": bridge,
        },
        "missing": missing,
        "boundaries": list(BOUNDARIES),
    }


def fit(vram_gb: float | None = None, probed: dict | None = None) -> dict:
    """Which bases fit a card of this size at 4-bit, largest first.

    Without a size, the local CUDA device is used. Without a GPU, only the bases
    that run on CPU are trainable, which is the 0.6B and 1.5B previews.
    """
    if vram_gb is None:
        info = probed or hardware.local()
        cuda = info["devices"]["cuda"]
        vram_gb = cuda.get("vram_gb_max") if cuda.get("available") else None

    order = sorted(BASE_MODELS, key=lambda key: (-BASE_MODELS[key]["params_b"], key != "astra"))
    trainable, too_big, seen = [], [], set()
    for key in order:
        info = BASE_MODELS[key]
        if info["id"] in seen:
            continue
        seen.add(info["id"])
        if vram_gb is None:
            (trainable if info["min_vram_gb"] == 0 else too_big).append(key)
        else:
            (trainable if info["min_vram_gb"] <= vram_gb else too_big).append(key)

    return {
        "vram_gb": vram_gb,
        "trainable": [
            {
                "base": key,
                "id": BASE_MODELS[key]["id"],
                "license": BASE_MODELS[key]["license"],
                "params_b": BASE_MODELS[key]["params_b"],
                "min_vram_gb": BASE_MODELS[key]["min_vram_gb"],
                "qlora_vram": BASE_MODELS[key]["qlora_vram"],
                "note": BASE_MODELS[key]["note"],
            }
            for key in trainable
        ],
        "too_big": too_big,
        "recommended": trainable[0] if trainable else None,
        "production_default": "astra",
    }


def fit_text(data: dict) -> str:
    if data["vram_gb"] is None:
        card = "no CUDA device"
    else:
        card = "%s GB" % data["vram_gb"]
    lines = ["GPU FIT", "- card: %s" % card]
    if data["trainable"]:
        lines.append("- recommended: %s (%s)" % (data["recommended"], BASE_MODELS[data["recommended"]]["id"]))
    else:
        lines.append("- recommended: none; this card fits no registered base")
    lines.append("- trainable, largest first:")
    for row in data["trainable"]:
        lines.append(
            "  - %s: %s, %s, %s" % (row["base"], row["id"], row["license"], row["qlora_vram"])
        )
    if data["too_big"]:
        lines.append("- too big: %s" % ", ".join(data["too_big"]))
    lines.append("- production default: astra (Qwen/Qwen3-8B), 12 GB or more")
    return "\n".join(lines)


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


def train(
    base: str = "astra",
    train_path: str | Path | None = None,
    val_path: str | Path | None = None,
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
    data_dir = _dataset_dir(ROOT, base)
    train_path = Path(train_path) if train_path else data_dir / "train.jsonl"
    val_path = Path(val_path) if val_path else data_dir / "val.jsonl"
    warnings = []
    for label, path in (("train", train_path), ("val", val_path)):
        if not Path(path).is_file():
            warnings.append(
                "%s split does not exist: %s (run `voidai own-model dataset` first)" % (label, path)
            )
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
        return {"ok": True, "dry_run": True, "command": command, "warnings": warnings}
    if warnings:
        raise FileNotFoundError(warnings[0])
    subprocess.run(command, cwd=str(ROOT), check=True, text=True)
    return {"ok": True, "dry_run": False, "command": command, "output": str(output), "warnings": warnings}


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
        size_gb = round(path.stat().st_size / (1024 ** 3), 3)
        declared_gb = float(info.get("size_gb") or 0.0)
        warnings = []
        if info.get("file") and path.name != info["file"]:
            warnings.append("file is named %s; the registry expects %s" % (path.name, info["file"]))
        if declared_gb and abs(size_gb - declared_gb) > max(0.25 * declared_gb, 0.25):
            warnings.append(
                "file is %.3f GB; the registry expects about %.2f GB" % (size_gb, declared_gb)
            )
        result.update({
            "file": str(path),
            "bytes": path.stat().st_size,
            "size_gb": size_gb,
            "declared_file": info.get("file"),
            "declared_file_match": None if not info.get("file") else path.name == info["file"],
            "sha256": digest,
            "expected_sha256": expected_sha256,
            "verified": expected_sha256 is None or digest.lower() == expected_sha256.lower(),
            "warnings": warnings,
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
        "hardware": data["hardware"],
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
        "- accelerator: %s for training, %s for serving" % (
            data["hardware"]["plan"]["train"]["backend"],
            data["hardware"]["plan"]["serve"]["backend"],
        ),
    ]
    if data["missing"]:
        lines.append("- missing:")
        lines.extend("  - %s" % item for item in data["missing"])
    lines.append("")
    lines.append("Boundaries:")
    lines.extend("- %s" % item for item in data["boundaries"])
    return "\n".join(lines)
