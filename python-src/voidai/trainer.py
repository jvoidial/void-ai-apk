"""Readiness checks and orchestration for training a VOIDASI own model.

The point of this module is that training becomes a command with preconditions
rather than a sequence of things someone remembers to do: is the hardware there,
is the data clean, what will it cost, and only then run it.
"""

from __future__ import annotations

import json
import platform
import shutil
import subprocess
import sys
from importlib import import_module
from pathlib import Path

from . import compute_estimate

ROOT = Path(__file__).resolve().parents[2]
TRAIN_SCRIPT = ROOT / "scripts" / "train_cpu_lora.py"

REQUIRED = ("torch", "transformers", "peft", "datasets")


def load_jsonl(path: str | Path) -> list[dict]:
    file = Path(path)
    if not file.is_absolute() and not file.exists():
        file = ROOT / file
    if not file.exists():
        raise FileNotFoundError("missing dataset: %s" % file)
    rows = []
    with file.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def environment() -> dict:
    """What this machine can actually do, without assuming any package exists."""
    info = {
        "python": platform.python_version(),
        "executable": sys.executable,
        "platform": platform.platform(),
        "machine": platform.machine(),
    }

    for name in REQUIRED + ("trl",):
        try:
            info[name] = getattr(import_module(name), "__version__", "unknown")
        except Exception:
            info[name] = None

    info["cuda"] = False
    info["devices"] = []
    if info["torch"]:
        try:
            torch = import_module("torch")
            info["cuda"] = bool(torch.cuda.is_available())
            if info["cuda"]:
                info["devices"] = [
                    torch.cuda.get_device_name(index)
                    for index in range(torch.cuda.device_count())
                ]
        except Exception as exc:
            info["torch_error"] = str(exc)

    free = shutil.disk_usage(ROOT)
    info["disk_free_gb"] = round(free.free / 1e9, 1)
    info["missing"] = [name for name in REQUIRED if not info.get(name)]
    info["ready_for_gpu_training"] = bool(
        info["cuda"] and not info["missing"] and info["disk_free_gb"] > 20
    )
    return info


def data_check(train_path: str | Path, val_path: str | Path, n: int = 8) -> dict:
    from . import contamination, facets

    train_rows = load_jsonl(train_path)
    val_rows = load_jsonl(val_path)
    overlap = contamination.report(train_rows, val_rows, n=n)
    train_report = facets.validate_dataset(str(train_path), strict=True)
    val_report = facets.validate_dataset(str(val_path), strict=True)

    return {
        "train_examples": len(train_rows),
        "val_examples": len(val_rows),
        "train_strict": train_report["ok"],
        "val_strict": val_report["ok"],
        "train_errors": train_report.get("errors", [])[:5],
        "val_errors": val_report.get("errors", [])[:5],
        "contaminated_val_rows": overlap["contaminated"],
        "overlap_n": overlap["n"],
        "overlap_hits": overlap["hits"][:5],
        "ok": overlap["clean"] and train_report["ok"] and val_report["ok"],
    }


def plan(params: float, tokens: float | None = None, gpu: str = "a100",
         count: int = 8, mfu: float = 0.40, price: float | None = None) -> dict:
    if tokens is None:
        tokens = compute_estimate.chinchilla_tokens(params)
    result = compute_estimate.estimate(params, tokens, gpu, count, mfu, price)
    result["chinchilla"] = tokens == compute_estimate.chinchilla_tokens(params)
    return result


def training_command(train: str, val: str, output: str, extra: list[str] | None = None) -> list[str]:
    return [
        sys.executable, "-u", str(TRAIN_SCRIPT),
        "--train", str(train),
        "--val", str(val),
        "--output", str(output),
    ] + list(extra or [])


def run_training(train: str, val: str, output: str, extra: list[str] | None = None,
                 dry_run: bool = False) -> dict:
    check = data_check(train, val)
    if not check["ok"]:
        return {"started": False, "reason": "data check failed", "check": check}

    command = training_command(train, val, output, extra)
    if dry_run:
        return {"started": False, "reason": "dry run", "command": command, "check": check}

    completed = subprocess.run(command, cwd=str(ROOT))
    return {
        "started": True,
        "command": command,
        "exit_code": completed.returncode,
        "check": check,
    }


def text_environment(info: dict) -> str:
    lines = [
        "TRAINING ENVIRONMENT",
        "python:      %s (%s)" % (info["python"], info["executable"]),
        "platform:    %s %s" % (info["platform"], info["machine"]),
        "cuda:        %s" % ("yes" if info["cuda"] else "no"),
        "devices:     %s" % (", ".join(info["devices"]) or "none"),
        "disk free:   %.1f GB" % info["disk_free_gb"],
        "packages:    " + ", ".join(
            "%s=%s" % (name, info.get(name) or "MISSING")
            for name in REQUIRED + ("trl",)
        ),
        "ready:       %s" % ("yes" if info["ready_for_gpu_training"] else "no"),
    ]
    if info["missing"]:
        lines.append("install:     pip install " + " ".join(info["missing"]))
    return "\n".join(lines)


def text_data_check(report: dict) -> str:
    lines = [
        "DATASET CHECK",
        "train:            %d examples (strict %s)"
        % (report["train_examples"], "ok" if report["train_strict"] else "FAILED"),
        "val:              %d examples (strict %s)"
        % (report["val_examples"], "ok" if report["val_strict"] else "FAILED"),
        "contaminated val: %d of %d (%d-gram overlap)"
        % (report["contaminated_val_rows"], report["val_examples"], report["overlap_n"]),
        "verdict:          %s" % ("ready to train" if report["ok"] else "fix before training"),
    ]
    for error in report["train_errors"] + report["val_errors"]:
        lines.append("  error: %s" % (error,))
    for hit in report["overlap_hits"]:
        lines.append("  overlap: val[%d] shares %d n-grams"
                     % (hit["val_index"], hit["shared_ngrams"]))
    return "\n".join(lines)


def text_plan(row: dict) -> str:
    return "\n".join([
        "TRAINING PLAN",
        "model:       %.2fB parameters" % (row["params"] / 1e9),
        "tokens:      %.1fB%s" % (
            row["tokens"] / 1e9, " (Chinchilla-optimal)" if row.get("chinchilla") else ""),
        "compute:     %.2e FLOPs" % row["flops"],
        "device-hours: %.1f on %d x %s" % (row["gpu_hours"], row["count"], row["gpu"]),
        "wall clock:  %.1f h (%.2f days)" % (row["wall_clock_hours"], row["wall_clock_days"]),
        "cost:        $%.0f" % row["cost_usd"],
    ])


HOST_MARKERS = ("/tmp/", "/workspace/", "/home/", "/Users/", "C:\\Users")
CARD_FILES = ("README.md", "MODEL_STATUS.json", "TRAINING.md", "training_report.json")
RENDERER = ROOT / "scripts" / "render_own_model_card.py"


def scan_host_paths(directory: str | Path) -> list[dict]:
    """Find lines that would publish someone's local filesystem layout."""
    found = []
    for path in sorted(Path(directory).rglob("*")):
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if any(marker in line for marker in HOST_MARKERS):
                found.append({"file": path.name, "line": number, "text": line.strip()[:120]})
    return found


def publish(report: str, out_dir: str, repo_id: str = "VOIDASI/voidasi-gpt-0.6b",
            upload: bool = False, eval_path: str = "", manifest: str = "") -> dict:
    command = [sys.executable, str(RENDERER), "--report", str(report), "--out-dir", str(out_dir)]
    if eval_path:
        command += ["--eval", str(eval_path)]
    if manifest:
        command += ["--manifest", str(manifest)]
    rendered = subprocess.run(command, cwd=str(ROOT), capture_output=True, text=True)
    result = {
        "repo": repo_id,
        "out_dir": str(out_dir),
        "rendered": rendered.returncode == 0,
        "eval_included": bool(eval_path),
        "host_path_leaks": [],
        "uploaded": False,
    }
    if rendered.returncode != 0:
        result["error"] = (rendered.stderr or rendered.stdout).strip()[-500:]
        return result

    leaks = scan_host_paths(out_dir)
    result["host_path_leaks"] = leaks
    if leaks:
        result["error"] = "refusing to publish: rendered card contains host paths"
        return result
    if not upload:
        return result

    try:
        from huggingface_hub import HfApi
    except Exception as exc:
        result["error"] = "huggingface_hub unavailable: %s" % exc
        return result

    api = HfApi()
    files = []
    for name in CARD_FILES:
        path = Path(out_dir) / name
        if path.exists():
            api.upload_file(path_or_fileobj=str(path), path_in_repo=name,
                            repo_id=repo_id, repo_type="model")
            files.append(name)
    result["uploaded"] = True
    result["files"] = files
    return result


def text_publish(result: dict) -> str:
    lines = [
        "PUBLISH",
        "repo:     %s" % result["repo"],
        "rendered: %s" % ("yes" if result["rendered"] else "no"),
        "eval:     %s" % ("included" if result.get("eval_included") else "not provided"),
        "leaks:    %d" % len(result["host_path_leaks"]),
        "uploaded: %s" % ("yes" if result["uploaded"] else "no"),
    ]
    for leak in result["host_path_leaks"][:5]:
        lines.append("  %s:%d %s" % (leak["file"], leak["line"], leak["text"]))
    if result.get("error"):
        lines.append("error:    %s" % result["error"])
    return "\n".join(lines)
