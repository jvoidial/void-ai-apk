"""Plan a full production build, then hand it to a compute node.

The caller plans here and dispatches there: the plan is the same JSON the node's
`build` kind accepts, so a phone can print it, store it, or post it unchanged.
"""

from __future__ import annotations

from pathlib import Path

from . import compute, hardware as hardware_mod, ownmodel

ROOT = Path(__file__).resolve().parents[2]


def _count(path: Path) -> int:
    if not path.is_file():
        return 0
    with path.open(encoding="utf-8") as handle:
        return sum(1 for line in handle if line.strip())


def _resolve(path: str | Path) -> Path:
    candidate = Path(path)
    return candidate if candidate.is_absolute() else ROOT / candidate


def plan(base: str = "astra", gpu_id: str = "rtx4090", epochs: float = 2.0, seq: int = 2048,
         dataset: str = "training/data/v2", output: str = "", repo_id: str = "",
         dry_run: bool = False, merge: bool = True, max_steps: int | None = None,
         save_steps: int = 25, eval_steps: int = 50, hub_model_id: str = "") -> dict:
    if base not in ownmodel.BASE_MODELS:
        raise ValueError("unknown base %r; choose from %s" % (base, ", ".join(sorted(ownmodel.BASE_MODELS))))
    info = ownmodel.BASE_MODELS[base]
    hardware = compute.gpu(gpu_id)

    dataset_dir = _resolve(dataset)
    train_path = dataset_dir / "train.jsonl"
    val_path = dataset_dir / "val.jsonl"
    examples = _count(train_path)
    tokens_b = examples * int(seq) * float(epochs) / 1e9

    estimate = compute.estimate(info["params_b"], tokens_b, "qlora", gpu_id) if tokens_b > 0 else None
    output_dir = output or "dist/voidai-%s" % base
    fits = hardware["vram_gb"] >= info["min_vram_gb"]

    artifacts = ["%s/adapter" % output_dir, "manifest.json"]
    if merge:
        artifacts.insert(1, "%s-merged" % output_dir)
    job_params = {
        "base": base,
        "epochs": float(epochs),
        "seq": int(seq),
        "train": str(train_path.relative_to(ROOT)) if ROOT in train_path.parents else str(train_path),
        "val": str(val_path.relative_to(ROOT)) if ROOT in val_path.parents else str(val_path),
        "output": output_dir,
        "dry_run": bool(dry_run),
        "merge": bool(merge),
        "save_steps": int(save_steps),
        "eval_steps": int(eval_steps),
    }
    if max_steps is not None:
        job_params["max_steps"] = int(max_steps)
    if hub_model_id:
        job_params["hub_model_id"] = hub_model_id
    job = {"kind": "build", "params": job_params}
    model_dir = "%s-merged" % output_dir if merge else output_dir
    publish = [
        "python", "scripts/hf_publish.py",
        "--model-dir", model_dir,
        "--repo-id", repo_id or "YOURNAME/voidasi-%s" % base,
    ]
    if merge:
        publish.append("--public")

    notes = []
    if not fits:
        notes.append(
            "%s has %s GB and %s needs %s GB at 4-bit; pick a larger card or a smaller base"
            % (hardware["name"], hardware["vram_gb"], base, info["min_vram_gb"])
        )
    if examples == 0:
        notes.append("no train.jsonl under %s; build the dataset before dispatching" % dataset_dir)
    if not merge:
        notes.append("adapter-only build; use seq 768 and max_steps 300 on a 16 GB T4")
    local = hardware_mod.plan("train")
    if local["backend"] != "cuda":
        notes.append(
            "this host is CPU-only; generate the plan here, then dispatch it to a CUDA node "
            "with `voidai build dispatch --plan plan.json --endpoint URL`"
        )
    notes.append("GPU-hours are a planning range; measure tokens/s on the host before committing budget")

    return {
        "base": base,
        "base_model": info["id"],
        "license": info["license"],
        "params_b": info["params_b"],
        "min_vram_gb": info["min_vram_gb"],
        "gpu": {key: hardware[key] for key in ("id", "name", "vram_gb", "price_low", "price_high")},
        "fits": fits,
        "dataset": str(dataset_dir),
        "train_examples": examples,
        "val_examples": _count(val_path),
        "epochs": float(epochs),
        "seq": int(seq),
        "tokens_b": tokens_b,
        "gpu_hours": estimate["gpu_hours"] if estimate else None,
        "cost_low": estimate["cost_low"] if estimate else None,
        "cost_high": estimate["cost_high"] if estimate else None,
        "output": output_dir,
        "artifacts": artifacts,
        "job": job,
        "publish": publish,
        "notes": notes,
    }


def text_plan(data: dict) -> str:
    lines = [
        "PRODUCTION BUILD PLAN",
        "- base: %s (%s, %s)" % (data["base"], data["base_model"], data["license"]),
        "- card: %s, %s GB (%s)" % (data["gpu"]["name"], data["gpu"]["vram_gb"], "fits" if data["fits"] else "too small"),
        "- dataset: %s (%d train, %d val)" % (data["dataset"], data["train_examples"], data["val_examples"]),
        "- recipe: %s epochs, %s tokens per example" % (data["epochs"], data["seq"]),
    ]
    if data["gpu_hours"] is not None:
        lines.append(
            "- estimate: %.2f GPU-hours, $%.2f-%.2f at $%s-%s per hour"
            % (data["gpu_hours"], data["cost_low"], data["cost_high"], data["gpu"]["price_low"], data["gpu"]["price_high"])
        )
    lines.append("- output: %s" % data["output"])
    lines.append("- artifacts: %s" % ", ".join(data["artifacts"]))
    lines.append("- dispatch:")
    lines.append("    voidai build dispatch --plan plan.json --endpoint URL")
    lines.append("- publish: %s" % " ".join(data["publish"]))
    for note in data["notes"]:
        lines.append("- note: %s" % note)
    return "\n".join(lines)
