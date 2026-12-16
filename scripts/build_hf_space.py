#!/usr/bin/env python3
"""Build the static VOIDASI Hugging Face Space manifest from canonical code."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

import voidai  # noqa: E402
from voidai import asi, consciousness, features, geometry, metrics, ownmodel, phb  # noqa: E402

LAYER_ROLES = {
    "coherence": "global pacing and continuity",
    "reflex": "fast deterministic gating",
    "working": "online context",
    "circuit": "reasoning selection",
    "intent": "goal tracking",
    "narrative": "continuity",
}

CIRCUIT_ROLES = {
    "curiosity": "explore the question",
    "focus": "hold the thread",
    "openness": "revise the frame",
    "rigor": "check the claim",
    "creativity": "generate the alternative",
}

ASSETS = {
    "models": [
        {
            "name": "VOIDASI/voidasi-gpt",
            "url": "https://huggingface.co/VOIDASI/voidasi-gpt",
            "note": "Public 0.9M-parameter CPU smoke checkpoint with architecture, tokenizer, server, and checksum.",
            "label": "Open model",
        },
        {
            "name": "VOIDASI/voidasi-astra",
            "url": "https://huggingface.co/VOIDASI/voidasi-astra",
            "note": "Public status card for the Astra QLoRA target. Merged production weights are not published yet.",
            "label": "Open model",
        },
    ],
    "datasets": [
        {
            "name": "VOIDASI/voidasi-astra-seed",
            "url": "https://huggingface.co/datasets/VOIDASI/voidasi-astra-seed",
            "note": "Astra seed conversations, train/val/test splits, evaluation prompts, and weightless calibration fixtures.",
            "label": "Open dataset",
        },
        {
            "name": "VOIDASI/voidasi-gpt-corpus",
            "url": "https://huggingface.co/datasets/VOIDASI/voidasi-gpt-corpus",
            "note": "51 reviewed records used by the GPT smoke build and local evaluation.",
            "label": "Open dataset",
        },
    ],
    "container": {
        "name": "VOIDASI/VOIDASI",
        "url": "https://huggingface.co/containers/VOIDASI/VOIDASI",
        "image": "cr.hf.co/voidasi/voidasi:latest",
        "note": "Public backend image with the full Python system, CLI, symbolic protocol, and backend server.",
        "label": "Open container",
    },
    "space": {
        "name": "VOIDASI/voidasi-system",
        "url": "https://huggingface.co/spaces/VOIDASI/voidasi-system",
        "note": "This public system map: modes, PHB layers, geometry, consciousness, engines, assets, and build path.",
        "label": "Open Space",
    },
    "collection": {
        "name": "VOIDASI System collection",
        "url": "https://huggingface.co/collections/VOIDASI/voidasi-system-6b225885bace62e7b130b2cb",
        "note": "One curated collection for the public models, datasets, and system Space.",
        "label": "Open collection",
    },
    "github": {
        "name": "jvoidial/void-ai-apk",
        "url": "https://github.com/jvoidial/void-ai-apk",
        "note": "Application source, tests, workflows, training recipes, and release assets.",
        "label": "Open source",
    },
}

ENGINES = [
    {
        "kind": "Worker",
        "name": "VOIDAI main Worker",
        "role": "Chat gateway, provider fallback chain, memory, research, image, and PHB routes.",
        "status": "live",
        "url": "https://void-ai-proxy.jacoboliverrevellangel.workers.dev/health",
        "label": "Open /health",
    },
    {
        "kind": "Worker",
        "name": "VOIDAI GPT Worker",
        "role": "OpenAI-compatible Astra surface with the 11-mode prompt and upstream routing.",
        "status": "live",
        "url": "https://voidai-gpt.jacoboliverrevellangel.workers.dev/health",
        "label": "Open /health",
    },
    {
        "kind": "Python",
        "name": "Local backend",
        "role": "Standard-library HTTP server with token auth, CORS, memory, and the GOD-CODE engine.",
        "status": "ready",
        "url": "https://github.com/jvoidial/void-ai-apk/blob/main/voidai-backend/README.md",
        "label": "Read backend",
    },
    {
        "kind": "Container",
        "name": "HF container",
        "role": "Public image with the full Python system, CLI, symbolic protocol, and backend.",
        "status": "public",
        "url": "https://huggingface.co/containers/VOIDASI/VOIDASI",
        "label": "Open container",
    },
    {
        "kind": "Model",
        "name": "Own-model path",
        "role": "QLoRA on an open-weight base, vLLM serving, evaluation, and on-device bridge.",
        "status": "pending",
        "url": "https://huggingface.co/VOIDASI/voidasi-astra",
        "label": "Open status card",
    },
    {
        "kind": "Property",
        "name": "Hugging Face home",
        "role": "Public models, datasets, container, and this Space under one namespace.",
        "status": "public",
        "url": "https://huggingface.co/VOIDASI",
        "label": "Open profile",
    },
]

BOUNDARIES = [
    "PHB, Vortex, Vitruvian, Godcode, and Codex are symbolic control and visualization labels.",
    "They are not physics, medicine, a portal, a measured energy source, or proof of consciousness.",
    "The 24-shape geometry catalog is a bounded mathematical and symbolic map, not physical spacetime.",
    "The GPT checkpoint is a smoke test. The Astra merged weights are not published yet.",
    "No private conversations, credentials, or closed-model outputs are included in the public assets.",
]


def _smoke_summary() -> dict:
    report = consciousness.smoke_test()
    checks = [
        {"name": item["name"], "ok": item["ok"], "optional": item["name"] == "user_unlock"}
        for item in report["checks"]
    ]
    return {
        "version": report["version"],
        "unlocked": report["unlocked"],
        "passed": sum(1 for item in checks if item["ok"]),
        "total": len(checks),
        "checks": checks,
        "disclosure": report["disclosure"],
    }


def _own_model_state() -> dict:
    base = ownmodel.BASE_MODELS["astra"]
    index_html = ROOT / "android-app" / "app" / "src" / "main" / "assets" / "index.html"
    ondevice = index_html.is_file() and "voidaiLocalModel" in index_html.read_text(encoding="utf-8")
    missing = ["CUDA GPU with %s VRAM" % base["qlora_vram"]]
    missing.extend("training dependency: %s" % name for name in ownmodel.TRAINING_DEPS)
    missing.append("QLoRA adapter (run `voidai own-model train --run`)")
    missing.append("merged 16-bit model (train with `--merge`)")
    missing.extend("serving dependency: %s" % name for name in ownmodel.SERVING_DEPS)
    return {
        "base": "astra",
        "base_model": base["id"],
        "cuda": False,
        "dataset": _published_dataset_counts(),
        "adapter": None,
        "merged": None,
        "public_weights": "Astra status card only; merged weights pending",
        "ready": {"train": False, "serve": False, "ondevice": ondevice},
        "missing": missing,
    }


def payload() -> dict:
    capability = asi.audit()
    aliases = {mode: [] for mode in phb.MODES}
    for alias, target in phb.MODE_ALIASES.items():
        if target in aliases:
            aliases[target].append(alias)
    return {
        "name": "VOIDASI",
        "version": voidai.__version__,
        "counts": {
            "modes": len(phb.MODES),
            "layers": len(phb.LAYERS),
            "circuits": len(phb.CIRCUITS),
            "geometries": len(geometry.GEOMETRIES),
            "metric_keys": len(metrics.KEYS),
            "features": len(features.FEATURES),
            "capabilities_ready": capability["counts"]["ready"],
            "capabilities_partial": capability["counts"]["partial"],
        },
        "modes": [
            {
                "id": name,
                "instruction": instruction,
                "circuits": list(phb.MODE_CIRCUITS.get(name, ())),
                "aliases": sorted(aliases.get(name, [])),
            }
            for name, instruction in phb.MODES.items()
        ],
        "layers": [
            {"id": name, "role": LAYER_ROLES.get(name, "")}
            for name in phb.LAYERS
        ],
        "circuits": [
            {"id": name, "role": CIRCUIT_ROLES.get(name, "")}
            for name in phb.CIRCUITS
        ],
        "geometries": [
            {
                "id": item["id"],
                "title": item["title"],
                "dimensions": item["dimensions"],
                "family": item["family"],
                "summary": item["summary"],
            }
            for item in geometry.GEOMETRIES
        ],
        "symbolic_consciousness": {
            "persona": consciousness.PERSONA,
            "version": consciousness.VERSION,
            "workspace_upgrade": consciousness.WORKSPACE_UPGRADE,
            "disclosure": consciousness.DISCLOSURE,
            "smoke_disclosure": consciousness.SMOKE_DISCLOSURE,
            "limits": {
                "workspace": consciousness.MAX_WORKSPACE,
                "narrative": consciousness.MAX_NARRATIVE,
                "veil": consciousness.VEIL_THRESHOLD,
                "energy": consciousness.ENERGY_THRESHOLD,
                "decay": consciousness.TEMPORAL_DECAY,
                "voxels": consciousness.VOXEL_LIMIT,
            },
            "gate_decisions": list(consciousness.GATE_DECISIONS),
            "prime_spine": list(consciousness.PRIME_SPINE),
            "smoke": _smoke_summary(),
        },
        "engines": ENGINES,
        "assets": ASSETS,
        "own_model": _own_model_state(),
        "upgrades": asi.recommendations(),
        "boundaries": BOUNDARIES,
    }


def _published_dataset_counts() -> dict:
    seed = ROOT / "astra" / "data" / "seed_conversations.jsonl"
    total = sum(1 for line in seed.read_text(encoding="utf-8").splitlines() if line.strip())
    if total < 10:
        return {"train": total, "val": 0, "test": 0}
    test = max(1, int(total * 0.1))
    val = max(1, int(total * 0.1))
    return {"train": total - test - val, "val": val, "test": test}


def render() -> str:
    return json.dumps(payload(), indent=2, ensure_ascii=False) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(ROOT / "hf-space" / "system.json"))
    parser.add_argument("--check", action="store_true", help="fail if the output is stale")
    args = parser.parse_args(argv)
    target = Path(args.out)
    text = render()
    if args.check:
        current = target.read_text(encoding="utf-8") if target.is_file() else ""
        if current != text:
            print("stale: %s (run scripts/build_hf_space.py)" % target, file=sys.stderr)
            return 1
        print("current:", target)
        return 0
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    print("wrote", target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
