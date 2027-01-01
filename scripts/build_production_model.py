#!/usr/bin/env python3
"""Merge a LoRA adapter into its base model and export a GGUF.

Merging loads the base in half precision, so it needs roughly twice the
parameter count in bytes plus headroom. The script refuses to start when the
host cannot hold that, instead of dying partway through a long run.
"""

import argparse
import json
import os
import sys
from pathlib import Path

# Bytes per parameter in the merge target, plus working headroom.
FP16_BYTES = 2.0
HEADROOM = 2.0
BASE_OVERHEAD_GB = 4.0


def free_ram_gb():
    """Available host memory, or 0.0 when it cannot be read."""
    try:
        with open("/proc/meminfo") as fh:
            for line in fh:
                if line.startswith("MemAvailable"):
                    return int(line.split()[1]) / 1e6
    except OSError:
        pass
    return 0.0


def params_from_name(name):
    """Rough parameter count in billions from a model name like Qwen3-8B."""
    import re

    match = re.search(r"(\d+(?:\.\d+)?)\s*[bB]\b", name)
    return float(match.group(1)) if match else 0.0


def required_ram_gb(params_b):
    if params_b <= 0:
        return 0.0
    return params_b * FP16_BYTES * HEADROOM + BASE_OVERHEAD_GB


def adapter_base(adapter_dir):
    """The base model an adapter declares, if it declares one."""
    config = Path(adapter_dir) / "adapter_config.json"
    if not config.exists():
        return ""
    try:
        return json.loads(config.read_text()).get("base_model_name_or_path", "")
    except (OSError, ValueError):
        return ""


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-model", required=True,
                        help="HF id of the base the adapter was trained on")
    parser.add_argument("--adapter", required=True, help="adapter directory")
    parser.add_argument("--out", required=True, help="merged model output directory")
    parser.add_argument("--gguf", default="", help="optional GGUF output directory")
    parser.add_argument("--gguf-quant", default="q4_k_m")
    parser.add_argument("--max-seq-length", type=int, default=2048)
    parser.add_argument("--min-ram-gb", type=float, default=0.0,
                        help="override the RAM floor")
    parser.add_argument("--allow-mismatch", action="store_true",
                        help="merge even when the adapter names a different base")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args(argv)


def build_plan(args):
    adapter = Path(args.adapter)
    declared = adapter_base(adapter)
    params_b = params_from_name(args.base_model)
    floor = args.min_ram_gb or required_ram_gb(params_b)
    mismatch = bool(declared) and declared != args.base_model
    return {
        "base_model": args.base_model,
        "adapter": str(adapter),
        "adapter_present": adapter.exists(),
        "adapter_declared_base": declared or "(none)",
        "base_mismatch": mismatch,
        "params_b": params_b,
        "required_ram_gb": round(floor, 1),
        "available_ram_gb": round(free_ram_gb(), 1),
        "out": args.out,
        "gguf": args.gguf or "(skipped)",
        "gguf_quant": args.gguf_quant,
        "max_seq_length": args.max_seq_length,
    }


def main(argv=None):
    args = parse_args(argv)
    plan = build_plan(args)

    if args.dry_run:
        print(json.dumps(plan, indent=2))
        return 0

    if not plan["adapter_present"]:
        print("error: adapter directory not found: %s" % args.adapter, file=sys.stderr)
        return 2
    if plan["base_mismatch"] and not args.allow_mismatch:
        print(
            "error: adapter was trained on %s, not %s. Merging across bases "
            "produces a model that loads and does not work. Pass "
            "--allow-mismatch only if you are certain."
            % (plan["adapter_declared_base"], args.base_model),
            file=sys.stderr,
        )
        return 2
    if plan["required_ram_gb"] and plan["available_ram_gb"] < plan["required_ram_gb"]:
        print(
            "error: merging %s needs about %.0f GB of free RAM; this host has "
            "%.1f GB. Use a high-RAM runtime, or publish the adapter and serve "
            "it beside the base."
            % (args.base_model, plan["required_ram_gb"], plan["available_ram_gb"]),
            file=sys.stderr,
        )
        return 3

    import torch
    from unsloth import FastLanguageModel

    if not torch.cuda.is_available():
        print("note: no GPU visible; merging on CPU works but is slow.", file=sys.stderr)

    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=args.base_model,
        max_seq_length=args.max_seq_length,
        dtype=None,
        load_in_4bit=False,
    )
    model.load_adapter(args.adapter)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    model.save_pretrained_merged(str(out), tokenizer, save_method="merged_16bit")
    print("merged ->", out)

    manifest = {
        "base_model": args.base_model,
        "adapter": args.adapter,
        "merged": str(out),
        "params_b": plan["params_b"],
        "production_weights": True,
        "boundary": "Merged adapter weights. Not an evaluation and not a claim of capability.",
    }

    if args.gguf:
        if not hasattr(model, "save_pretrained_gguf"):
            print("warning: this Unsloth build cannot export GGUF; merged weights only",
                  file=sys.stderr)
        else:
            model.save_pretrained_gguf(args.gguf, tokenizer,
                                       quantization_method=args.gguf_quant)
            print("gguf ->", args.gguf)
            manifest["gguf"] = args.gguf
            manifest["gguf_quant"] = args.gguf_quant

    (out / "build_manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
