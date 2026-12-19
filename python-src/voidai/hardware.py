"""Accelerator inventory and backend selection for the own-model path.

Only accelerators that this machine can reach are reported as available.
Research hardware is described with its citation and access status so that a
training plan never implies a device that does not exist here.

Standard library only, except for an optional torch probe. Nothing here
downloads weights, reads credentials, or contacts a network.
"""

from __future__ import annotations

import importlib.util
import os
import platform

LOCAL_BACKENDS = {
    "cpu": {
        "name": "CPU",
        "detail": "LoRA preview path via scripts/train_cpu_lora.py",
    },
    "cuda": {
        "name": "CUDA GPU",
        "detail": "Production QLoRA path via training/train_qlora.py, served with vLLM",
    },
    "mps": {
        "name": "Apple Metal (MPS)",
        "detail": "Usable for experiments; no vLLM serving and no QLoRA bitsandbytes path",
    },
}

# Accelerators that exist in the literature but are not reachable from this
# machine. They are listed so the inventory is complete and honest, and they are
# never selected by plan().
RESEARCH_BACKENDS = {
    "aoc": {
        "name": "Analog optical computer (AOC)",
        "vendor": "Microsoft Research",
        "citation": (
            "Kalinin, K. P., Gladrow, J., Chu, J., Clegg, J. H. et al. "
            "Analog optical computer for AI inference and combinatorial optimization. "
            "Nature 645, 354-361 (2025)."
        ),
        "doi": "10.1038/s41586-025-09430-z",
        "paper_license": "CC BY 4.0",
        "accelerates": [
            "AI inference",
            "combinatorial optimization",
            "gradient descent",
        ],
        "access": "none published: research prototype, no SDK, no hosted endpoint, not for sale",
        "not_supported": "LoRA or QLoRA fine-tuning; the paper publishes no training interface",
        "detail": (
            "Analog electronics plus three-dimensional optics, driven by a rapid "
            "fixed-point search that converges without per-step digital conversion."
        ),
    },
}

WORKLOADS = ("train", "serve", "optimize")


def _torch():
    if importlib.util.find_spec("torch") is None:
        return None
    try:
        import torch
    except Exception:
        return None
    return torch


def local() -> dict:
    """Probe the accelerators this process can actually use."""
    torch = _torch()
    devices = {"cpu": {"available": True, "cores": os.cpu_count() or 1}}

    if torch is None:
        for name in ("cuda", "mps"):
            devices[name] = {"available": False, "reason": "torch not installed"}
        return {"torch": None, "platform": platform.platform(), "devices": devices}

    devices["cuda"] = {"available": False, "reason": "no CUDA device"}
    try:
        if torch.cuda.is_available():
            count = torch.cuda.device_count()
            props = [torch.cuda.get_device_properties(i) for i in range(count)]
            devices["cuda"] = {
                "available": True,
                "count": count,
                "names": [prop.name for prop in props],
                "vram_gb": [round(prop.total_memory / 1e9, 1) for prop in props],
                "vram_gb_max": round(max(prop.total_memory for prop in props) / 1e9, 1),
            }
    except Exception as exc:  # driver mismatch, broken install
        devices["cuda"] = {"available": False, "reason": str(exc)}

    devices["mps"] = {"available": False, "reason": "no Metal device"}
    try:
        mps = getattr(torch.backends, "mps", None)
        if mps is not None and mps.is_available():
            devices["mps"] = {"available": True}
    except Exception as exc:
        devices["mps"] = {"available": False, "reason": str(exc)}

    return {
        "torch": getattr(torch, "__version__", "unknown"),
        "platform": platform.platform(),
        "devices": devices,
    }


def plan(workload: str = "train", probed: dict | None = None) -> dict:
    """Pick the backend a workload would run on here, with the reason why."""
    if workload not in WORKLOADS:
        raise ValueError("unknown workload: %s" % workload)
    info = probed or local()
    devices = info["devices"]
    cuda = devices["cuda"]["available"]
    missing_torch = info["torch"] is None

    if workload == "train":
        if cuda:
            return {
                "workload": "train",
                "backend": "cuda",
                "command": "training/train_qlora.py",
                "reason": "CUDA device present; QLoRA fits the production path",
            }
        return {
            "workload": "train",
            "backend": "cpu",
            "command": "scripts/train_cpu_lora.py",
            "reason": (
                "torch is not installed; install CPU torch to run the LoRA preview"
                if missing_torch
                else "no CUDA device; CPU LoRA preview is the only runnable path"
            ),
        }

    if workload == "serve":
        if cuda:
            return {
                "workload": "serve",
                "backend": "cuda",
                "command": "vllm serve",
                "reason": "CUDA device present; vLLM serves the merged weights",
            }
        return {
            "workload": "serve",
            "backend": "cpu",
            "command": "scripts/serve_hf_model.py",
            "reason": (
                "torch is not installed; install CPU torch to serve the 0.6B preview"
                if missing_torch
                else "no CUDA device; transformers on CPU serves the 0.6B preview"
            ),
        }

    return {
        "workload": "optimize",
        "backend": "cpu",
        "command": "",
        "reason": (
            "AOC-class hardware is the published accelerator for this workload, "
            "but no unit or API is reachable; solve on CPU with scipy or numpy"
        ),
        "research_backend": "aoc",
    }


def summary(probed: dict | None = None) -> dict:
    """Compact view for own-model status and manifests."""
    info = probed or local()
    return {
        "torch": info["torch"],
        "accelerators": {name: info["devices"][name]["available"] for name in LOCAL_BACKENDS},
        "plan": {workload: plan(workload, info) for workload in WORKLOADS},
        "research_backends": sorted(RESEARCH_BACKENDS),
    }


def text(data: dict | None = None) -> str:
    data = data if isinstance(data, dict) else local()
    devices = data["devices"]
    lines = ["HARDWARE BACKENDS"]

    for name in ("cpu", "cuda", "mps"):
        entry = devices[name]
        if entry["available"]:
            extra = ""
            if name == "cpu":
                extra = " (%d cores)" % entry["cores"]
            elif entry.get("names"):
                extra = " (%s)" % ", ".join(entry["names"])
            lines.append("- %s: available%s" % (name, extra))
        else:
            lines.append("- %s: unavailable (%s)" % (name, entry.get("reason", "unknown")))
    lines.append("- torch: %s" % (data["torch"] or "not installed"))

    lines.append("")
    lines.append("RESEARCH BACKENDS (never selected)")
    for key, entry in sorted(RESEARCH_BACKENDS.items()):
        lines.append("- %s: %s, %s" % (key, entry["name"], entry["vendor"]))
        lines.append("  - accelerates: %s" % ", ".join(entry["accelerates"]))
        lines.append("  - access: %s" % entry["access"])
        lines.append("  - not supported: %s" % entry["not_supported"])
        lines.append("  - cite: %s doi:%s (%s)" % (entry["citation"], entry["doi"], entry["paper_license"]))

    lines.append("")
    lines.append("PLAN")
    for workload in WORKLOADS:
        chosen = plan(workload, data)
        lines.append("- %s: %s (%s)" % (workload, chosen["backend"], chosen["reason"]))
    return "\n".join(lines)
