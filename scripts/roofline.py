#!/usr/bin/env python3
"""Decode speed is a memory-bandwidth problem. This computes the ceiling.

A 30B MoE at 4-bit streams about 2 GB of weights for every token it emits, so
18.5 tokens/s needs roughly 35-40 GB/s of memory bandwidth whether the arithmetic
unit is an FPGA, a CPU, or a GPU. This script answers three questions without
running anything:

    # what can this board, phone, or card actually do?
    python3 scripts/roofline.py --model qwen3-30b-a3b --hardware fpga-50-class --quant Q4_K_M

    # what bandwidth would a claimed speed require?
    python3 scripts/roofline.py --model qwen3-30b-a3b --claim-tok-s 18.5 --quant Q4_K_M

    # the whole matrix for one model
    python3 scripts/roofline.py --model qwen3-0.6b --table

Bandwidths are vendor figures for the memory interface, not measured here. Pass
--bandwidth with your own measured number rather than trusting the table.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone

# Memory bandwidth in GB/s and capacity for the classes people actually buy.
# "class" boards are the ones that get called cheap; the bandwidth is what makes
# a 30B model impossible on them, not the logic fabric.
HARDWARE = {
    "fpga-50-class": {
        "bandwidth_gbs": 3.2, "memory_gb": 0.5, "price_class": "$50-100",
        "note": "Artix-7 / Zynq-7010 board: 32-bit DDR3-800, 256 MB-1 GB.",
    },
    "fpga-150-class": {
        "bandwidth_gbs": 4.3, "memory_gb": 1.0, "price_class": "$150-250",
        "note": "Zynq-7020 board: 32-bit DDR3-1066, 1 GB.",
    },
    "fpga-kv260": {
        "bandwidth_gbs": 19.2, "memory_gb": 4.0, "price_class": "$250-350",
        "note": "Kria KV260: 64-bit DDR4-2400, 4 GB.",
    },
    "fpga-alveo-u50": {
        "bandwidth_gbs": 316.0, "memory_gb": 8.0, "price_class": "$1000+",
        "note": "Alveo U50: HBM2, 8 GB. The only FPGA class that reaches 30B at speed.",
    },
    "pi5": {
        "bandwidth_gbs": 17.1, "memory_gb": 8.0, "price_class": "$80",
        "note": "Raspberry Pi 5: 32-bit LPDDR4X-4267.",
    },
    "phone-flagship": {
        "bandwidth_gbs": 68.3, "memory_gb": 12.0, "price_class": "$700+",
        "note": "Snapdragon 8-class: quad 16-bit LPDDR5X-8533.",
    },
    "laptop-ddr5": {
        "bandwidth_gbs": 89.6, "memory_gb": 32.0, "price_class": "$800+",
        "note": "Dual-channel DDR5-5600.",
    },
    "laptop-ddr4": {
        "bandwidth_gbs": 38.4, "memory_gb": 16.0, "price_class": "$400+",
        "note": "Dual-channel DDR4-2400, the i5-12400 class.",
    },
    "rtx3060": {
        "bandwidth_gbs": 360.0, "memory_gb": 12.0, "price_class": "$300",
        "note": "GDDR6 on a 192-bit bus.",
    },
    "rtx4090": {
        "bandwidth_gbs": 1008.0, "memory_gb": 24.0, "price_class": "$1600",
        "note": "GDDR6X on a 384-bit bus.",
    },
    "h100-sxm": {
        "bandwidth_gbs": 3350.0, "memory_gb": 80.0, "price_class": "rental",
        "note": "HBM3, 80 GB.",
    },
}

# Dense decoders stream every parameter per token. MoE decoders stream only the
# active experts, which is why a 30B-A3B can beat a dense 8B on the same hardware.
MODELS = {
    "qwen3-0.6b": {"params_b": 0.596, "active_b": 0.596, "note": "VOIDASI 0.6B preview base."},
    "qwen3-4b": {"params_b": 4.0, "active_b": 4.0, "note": "Dense."},
    "qwen3-8b": {"params_b": 8.2, "active_b": 8.2, "note": "VOIDASI 8B production base."},
    "qwen3-30b-a3b": {"params_b": 30.5, "active_b": 3.3,
                      "note": "MoE, 3.3B active per token."},
    "llama-3.3-70b": {"params_b": 70.6, "active_b": 70.6, "note": "Dense."},
}

# 84 per cent is the figure accelerator papers quote for a tuned streaming
# datapath. A general-purpose CPU or GPU running llama.cpp sits nearer 60-75.
EFFICIENCY = 0.84


def lookup(model: str, hardware: str) -> tuple[dict, dict]:
    if model not in MODELS:
        raise ValueError("unknown model %r; known: %s" % (model, ", ".join(sorted(MODELS))))
    if hardware not in HARDWARE:
        raise ValueError("unknown hardware %r; known: %s" % (hardware, ", ".join(sorted(HARDWARE))))
    return MODELS[model], HARDWARE[hardware]


def weight_bytes(params_b: float, bits: float) -> int:
    """Bytes to hold a model at a given precision, with no KV cache."""
    return int(round(params_b * 1e9 * bits / 8.0))


def bytes_per_token(active_b: float, bits: float) -> int:
    """Bytes that must be read to emit one token in decode."""
    return weight_bytes(active_b, bits)


def decode_ceiling(bandwidth_gbs: float, active_b: float, bits: float,
                   efficiency: float = EFFICIENCY) -> float:
    """Highest sustainable tokens per second for a bandwidth-bound decode."""
    per_token = bytes_per_token(active_b, bits)
    return (bandwidth_gbs * 1e9 * efficiency) / per_token


def required_bandwidth(tok_s: float, active_b: float, bits: float,
                       efficiency: float = EFFICIENCY) -> float:
    """Bandwidth in GB/s that a claimed decode speed implies."""
    per_token = bytes_per_token(active_b, bits)
    return (tok_s * per_token) / (efficiency * 1e9)


def assess(model: str, hardware: str, bits: float,
           efficiency: float = EFFICIENCY) -> dict:
    spec, board = lookup(model, hardware)
    ceiling = decode_ceiling(board["bandwidth_gbs"], spec["active_b"], bits, efficiency)
    total = weight_bytes(spec["params_b"], bits)
    fits = total <= board["memory_gb"] * 1e9
    if not fits:
        verdict = "does not fit in %s GB of memory" % board["memory_gb"]
    elif ceiling < 1.0:
        verdict = "fits but runs below reading speed"
    elif ceiling < 8.0:
        verdict = "usable for batch work, too slow to chat with"
    else:
        verdict = "usable interactively"
    return {
        "model": model,
        "hardware": hardware,
        "bits_per_weight": bits,
        "efficiency": efficiency,
        "bandwidth_gbs": board["bandwidth_gbs"],
        "memory_gb": board["memory_gb"],
        "weight_bytes": total,
        "bytes_per_token": bytes_per_token(spec["active_b"], bits),
        "decode_ceiling_tok_s": round(ceiling, 2),
        "fits": fits,
        "verdict": verdict,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="roofline",
        description="Compute the bandwidth ceiling on decode speed.",
    )
    parser.add_argument("--model", help="model key (see --list)")
    parser.add_argument("--hardware", help="hardware key (see --list)")
    parser.add_argument("--quant", default="Q4_K_M", help="quant name or bits (default: Q4_K_M)")
    parser.add_argument("--bits", type=float, help="override bits per weight, e.g. 4.0")
    parser.add_argument("--bandwidth", type=float, help="measured GB/s, overrides --hardware")
    parser.add_argument("--capacity", type=float, help="memory in GB, overrides --hardware")
    parser.add_argument("--efficiency", type=float, default=EFFICIENCY,
                        help="fraction of peak bandwidth reached (default: %.2f)" % EFFICIENCY)
    parser.add_argument("--claim-tok-s", type=float, default=None,
                        help="audit a claimed speed: report the bandwidth it requires")
    parser.add_argument("--table", action="store_true", help="matrix of hardware for the model")
    parser.add_argument("--list", action="store_true", help="print known models and hardware")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--params", type=float, help="total parameters in billions, any size")
    parser.add_argument("--active", type=float, help="active parameters in billions for a MoE")
    args = parser.parse_args(argv)

    if args.params:
        key = "custom-%gB" % args.params
        MODELS[key] = {"params_b": args.params,
                       "active_b": args.active or args.params,
                       "note": "supplied with --params."}
        args.model = key

    if args.list:
        for name, spec in sorted(MODELS.items()):
            print("model  %-16s %5.1fB total, %5.1fB active  %s"
                  % (name, spec["params_b"], spec["active_b"], spec["note"]))
        for name, board in sorted(HARDWARE.items()):
            print("hw     %-16s %7.1f GB/s, %5.1f GB  %s"
                  % (name, board["bandwidth_gbs"], board["memory_gb"], board["note"]))
        return 0

    bits = args.bits
    if bits is None:
        try:
            sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
            from export_gguf import quant_format
            bits = quant_format(args.quant)["bits"]
        except ImportError:
            raise SystemExit("error: pass --bits when export_gguf.py is not beside this script")

    if args.claim_tok_s is not None:
        if not args.model:
            raise SystemExit("error: --claim-tok-s needs --model")
        spec = MODELS.get(args.model)
        if spec is None:
            raise SystemExit("error: unknown model %r" % args.model)
        needed = required_bandwidth(args.claim_tok_s, spec["active_b"], bits, args.efficiency)
        total = weight_bytes(spec["params_b"], bits)
        payload = {
            "model": args.model,
            "quant_bits": bits,
            "efficiency": args.efficiency,
            "claimed_tok_s": args.claim_tok_s,
            "weight_bytes": total,
            "bytes_per_token": bytes_per_token(spec["active_b"], bits),
            "required_bandwidth_gbs": round(needed, 1),
            "boards_that_reach_it": sorted(
                name for name, board in HARDWARE.items()
                if board["bandwidth_gbs"] * args.efficiency >= needed
            ),
            "boards_that_also_hold_the_weights": sorted(
                name for name, board in HARDWARE.items()
                if board["bandwidth_gbs"] * args.efficiency >= needed
                and total <= board["memory_gb"] * 1e9
            ),
        }
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print("%s at %.2f bits per weight needs %.1f GB/s and %.1f GB of memory "
                  "to sustain %.1f tok/s"
                  % (args.model, bits, needed, total / 1e9, args.claim_tok_s))
            print("hardware with that bandwidth: %s"
                  % (", ".join(payload["boards_that_reach_it"]) or "none in the table"))
            print("hardware with both: %s"
                  % (", ".join(payload["boards_that_also_hold_the_weights"]) or "none in the table"))
        return 0

    if not args.model:
        raise SystemExit("error: --model is required (or use --list)")

    if args.table:
        spec = MODELS[args.model]
        rows = []
        for name, board in sorted(HARDWARE.items(), key=lambda item: item[1]["bandwidth_gbs"]):
            ceiling = decode_ceiling(board["bandwidth_gbs"], spec["active_b"], bits, args.efficiency)
            total = weight_bytes(spec["params_b"], bits)
            rows.append({
                "hardware": name,
                "bandwidth_gbs": board["bandwidth_gbs"],
                "memory_gb": board["memory_gb"],
                "fits": total <= board["memory_gb"] * 1e9,
                "decode_ceiling_tok_s": round(ceiling, 2),
            })
        if args.json:
            print(json.dumps({"model": args.model, "quant_bits": bits, "rows": rows}, indent=2))
        else:
            print("%s at %s bits per weight, efficiency %.2f"
                  % (args.model, bits, args.efficiency))
            print("%-16s %10s %8s %7s %10s" % ("hardware", "GB/s", "GB", "fits", "tok/s max"))
            for row in rows:
                print("%-16s %10.1f %8.1f %7s %10.2f"
                      % (row["hardware"], row["bandwidth_gbs"], row["memory_gb"],
                         "yes" if row["fits"] else "no", row["decode_ceiling_tok_s"]))
        return 0

    if not args.hardware and args.bandwidth is None:
        raise SystemExit("error: pass --hardware, --bandwidth, or --table")

    if args.bandwidth is not None or args.capacity is not None:
        spec = MODELS.get(args.model)
        if spec is None:
            raise SystemExit("error: unknown model %r" % args.model)
        board = {"bandwidth_gbs": args.bandwidth, "memory_gb": args.capacity}
        if board["bandwidth_gbs"] is None or board["memory_gb"] is None:
            raise SystemExit("error: --bandwidth and --capacity go together")
        ceiling = decode_ceiling(board["bandwidth_gbs"], spec["active_b"], bits, args.efficiency)
        result = {
            "model": args.model,
            "quant_bits": bits,
            "bandwidth_gbs": board["bandwidth_gbs"],
            "memory_gb": board["memory_gb"],
            "weight_bytes": weight_bytes(spec["params_b"], bits),
            "bytes_per_token": bytes_per_token(spec["active_b"], bits),
            "decode_ceiling_tok_s": round(ceiling, 2),
            "fits": weight_bytes(spec["params_b"], bits) <= board["memory_gb"] * 1e9,
        }
        if not result["fits"]:
            result["verdict"] = "does not fit in %s GB of memory" % board["memory_gb"]
    else:
        result = assess(args.model, args.hardware, bits, args.efficiency)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("%s on %s at %.2f bits per weight"
              % (result["model"], result.get("hardware", "measured"), bits))
        print("  weights      %6.2f GB" % (result["weight_bytes"] / 1e9))
        print("  per token    %6.2f GB" % (result["bytes_per_token"] / 1e9))
        print("  ceiling      %6.2f tok/s" % result["decode_ceiling_tok_s"])
        if "verdict" in result:
            print("  verdict      " + result["verdict"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
