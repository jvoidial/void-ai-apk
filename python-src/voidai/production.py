"""Production model sizing and the runtime-steering deployment contract."""

from __future__ import annotations

LANES = {
    "0.6b": {
        "base": "Qwen/Qwen3-0.6B",
        "params": "0.6B dense",
        "training": "CPU LoRA or 4 GB GPU",
        "serving": "CPU or 8 GB GPU",
        "steering": "GLP runtime, optional",
        "status": "preview",
    },
    "8b": {
        "base": "Qwen/Qwen3-8B",
        "params": "8B dense",
        "training": "24 GB GPU, QLoRA 4-bit",
        "serving": "24 GB GPU at 8k context",
        "steering": "GLP runtime, few hundred KB",
        "status": "production",
    },
    "14b": {
        "base": "unsloth/Qwen3-14B",
        "params": "14B dense",
        "training": "32-48 GB GPU, QLoRA 4-bit",
        "serving": "48 GB GPU at 8k context",
        "steering": "GLP runtime, few hundred KB",
        "status": "production",
    },
    "27b": {
        "base": "Qwen/Qwen3.8-27B",
        "params": "27B dense",
        "training": "2 x 48 GB or 1 x 80 GB, QLoRA",
        "serving": "1 x 80 GB or 2 x 48 GB, vLLM",
        "steering": "GLP runtime, few hundred KB",
        "status": "scale-out",
    },
    "70b": {
        "base": "meta-llama/Llama-3.3-70B-Instruct",
        "params": "70B dense",
        "training": "4 x 80 GB or 8 x 48 GB",
        "serving": "2 x 80 GB at 4-bit, tensor parallel",
        "steering": "GLP runtime, few hundred KB",
        "status": "scale-out",
    },
    "422b": {
        "base": "mistralai/NemoChonk-Flash-422B-A24B-Preview",
        "params": "422B MoE, 24B active",
        "training": "multi-node H100/B300; not a single-card job",
        "serving": "8 x H100 80 GB or 4 x B300, quantized",
        "steering": "GLP runtime; MoE-safe, no weight bake",
        "status": "research",
    },
}

GLP_RUNTIME = {
    "format": "GLP v4 (GGUF Layer Projection)",
    "operation": "h <- h - alpha * (h . d) d",
    "size": "a few hundred KB for a full layer span",
    "weights_changed": False,
    "quantized_base_safe": True,
    "moe_safe": True,
    "serves": "vLLM with the weightless-steer plugin",
    "reference": "https://github.com/msuiche/weightless",
}

BOUNDARY = (
    "GLP is runtime activation steering. It is not a checkpoint, quantization, "
    "distillation, training, or a smaller model. The base weights stay on the "
    "serving host and the vector changes behaviour only while it is loaded."
)


def plan(lane: str = "8b") -> dict:
    key = str(lane).lower()
    if key not in LANES:
        raise ValueError("unknown lane %r; choose %s" % (lane, ", ".join(LANES)))
    item = dict(LANES[key])
    item["steering_note"] = item.pop("steering")
    item.update({
        "lane": key,
        "build_workflow": "build-astra.yml",
        "serve": "deploy/production-8b/serve.sh",
        "steering": GLP_RUNTIME,
        "commands": [
            "voidai build plan --base %s --gpu %s" % ("astra" if key == "8b" else key, "rtx4090" if key == "8b" else "gpu"),
            "voidai glp inspect VECTOR.gguf",
            "WEIGHTLESS_STEER_PATH=VECTOR.gguf %s" % ("deploy/production-8b/serve.sh" if key == "8b" else "vllm serve BASE"),
        ],
        "boundary": BOUNDARY,
    })
    if key in ("27b", "70b", "422b"):
        item["warning"] = "This lane needs multi-GPU or multi-node serving; it is not a free CPU endpoint."
    return item


def text_plan(report: dict) -> str:
    lines = [
        "PRODUCTION LANE  %s" % report["lane"],
        "  base          %s" % report["base"],
        "  parameters    %s" % report["params"],
        "  training      %s" % report["training"],
        "  serving       %s" % report["serving"],
        "  steering      %s" % report["steering_note"],
        "  status        %s" % report["status"],
        "  workflow      %s" % report["build_workflow"],
        "",
        "GLP RUNTIME",
        "  format        %s" % GLP_RUNTIME["format"],
        "  operation     %s" % GLP_RUNTIME["operation"],
        "  size          %s" % GLP_RUNTIME["size"],
        "  weights       unchanged" if not GLP_RUNTIME["weights_changed"] else "  weights       changed",
        "  reference     %s" % GLP_RUNTIME["reference"],
    ]
    if report.get("warning"):
        lines.extend(["", "WARNING  " + report["warning"]])
    lines.extend(["", "BOUNDARY  " + report["boundary"]])
    return "\n".join(lines)
