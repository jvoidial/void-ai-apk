"""Inference hardware planner.

Roofline arithmetic over published hardware figures. Decode is bounded by
memory bandwidth, prefill by compute, and speculative decoding raises the
tokens produced per weight sweep. It is a planning model, not a benchmark:
kernels, batching, thermal state, and quantisation quality all move the real
number.
"""

DISCLOSURE = (
    "Roofline planning is arithmetic over published hardware figures, not a "
    "benchmark. Measure a host before quoting throughput."
)

# Approximate bits per weight for common GGUF quantisation names. Block
# overhead is included, so these are bytes-on-disk figures rather than the
# nominal bit width.
QUANT_BITS = {
    "fp16": 16.0,
    "bf16": 16.0,
    "q8_0": 8.5,
    "q6_k": 6.56,
    "q5_k_m": 5.67,
    "q4_k_m": 4.85,
    "q4_0": 4.5,
    "iq4_xs": 4.25,
    "q3_k_m": 3.91,
    "iq3_xxs": 3.06,
    "q2_k": 2.63,
}

HARDWARE = (
    {"id": "rtx3060", "name": "RTX 3060 12GB", "kind": "gpu",
     "vram_gb": 12.0, "bandwidth_gbs": 360.0, "tflops": 25.6, "host_gbs": 51.2},
    {"id": "rtx4060ti", "name": "RTX 4060 Ti 16GB", "kind": "gpu",
     "vram_gb": 16.0, "bandwidth_gbs": 288.0, "tflops": 22.1, "host_gbs": 51.2},
    {"id": "rtx4090", "name": "RTX 4090 24GB", "kind": "gpu",
     "vram_gb": 24.0, "bandwidth_gbs": 1008.0, "tflops": 82.6, "host_gbs": 51.2},
    {"id": "l4", "name": "NVIDIA L4 24GB", "kind": "gpu",
     "vram_gb": 24.0, "bandwidth_gbs": 300.0, "tflops": 30.3, "host_gbs": 51.2},
    {"id": "a100-40", "name": "A100 40GB", "kind": "gpu",
     "vram_gb": 40.0, "bandwidth_gbs": 1555.0, "tflops": 312.0, "host_gbs": 51.2},
    {"id": "ddr4-dual", "name": "DDR4-3200 dual channel", "kind": "cpu",
     "vram_gb": 0.0, "bandwidth_gbs": 51.2, "tflops": 0.4},
    {"id": "ddr5-dual", "name": "DDR5-5600 dual channel", "kind": "cpu",
     "vram_gb": 0.0, "bandwidth_gbs": 89.6, "tflops": 0.8},
)

# active_b is the parameter count touched per token. It equals params_b for a
# dense model and is much smaller for a mixture-of-experts model.
MODELS = (
    {"id": "voidasi-0.6b", "params_b": 0.6, "active_b": 0.6, "layers": 28,
     "kv_heads": 8, "head_dim": 128},
    {"id": "voidasi-8b", "params_b": 8.0, "active_b": 8.0, "layers": 36,
     "kv_heads": 8, "head_dim": 128},
    {"id": "moe-30b-a3b", "params_b": 30.5, "active_b": 3.3, "layers": 48,
     "kv_heads": 4, "head_dim": 128},
    {"id": "moe-35b-a3b", "params_b": 35.0, "active_b": 3.0, "layers": 48,
     "kv_heads": 4, "head_dim": 128},
)


def quant_bytes(params_b, quant):
    """Bytes held by the weights at a named quantisation."""
    if quant not in QUANT_BITS:
        raise ValueError("unknown quant %r" % (quant,))
    return params_b * 1e9 * QUANT_BITS[quant] / 8.0


def decode_ceiling(bandwidth_gbs, active_bytes):
    """Tokens per second when decode is limited by reading weights once."""
    if active_bytes <= 0:
        return 0.0
    return bandwidth_gbs * 1e9 / active_bytes


def prefill_ceiling(tflops, active_b):
    """Prompt tokens per second when prefill is limited by compute."""
    if active_b <= 0:
        return 0.0
    return tflops * 1e12 / (2.0 * active_b * 1e9)


def kv_bytes(layers, kv_heads, head_dim, seq, batch=1, bits=16.0):
    """Key/value cache size for one sequence length."""
    return layers * 2 * kv_heads * head_dim * max(0, seq) * batch * bits / 8.0


def speculative_tokens(acceptance, draft_len):
    """Expected tokens accepted per verification pass.

    With per-token acceptance ``a`` and a draft of ``k`` tokens the accepted
    run length is (1 - a^(k+1)) / (1 - a), which is 1.0 when nothing is
    accepted.
    """
    a = min(0.999, max(0.0, float(acceptance)))
    k = max(1, int(draft_len))
    if a <= 0.0:
        return 1.0
    return (1.0 - a ** (k + 1)) / (1.0 - a)


def hardware(hardware_id):
    for item in HARDWARE:
        if item["id"] == hardware_id:
            return dict(item)
    raise ValueError("unknown hardware %r" % (hardware_id,))


def model(model_id):
    for item in MODELS:
        if item["id"] == model_id:
            return dict(item)
    raise ValueError("unknown model %r" % (model_id,))


def roofline(model_id, quant, hardware_id, seq=4096, batch=1, acceptance=0.0,
             draft_len=0):
    """Plan one model/quant/hardware combination.

    ``acceptance`` and ``draft_len`` add a speculative decoding estimate. That
    figure is an upper bound: it assumes the verification pass costs the same
    as a plain decode step.
    """
    m = model(model_id)
    h = hardware(hardware_id)
    weights = quant_bytes(m["params_b"], quant)
    active = quant_bytes(m["active_b"], quant)
    kv = kv_bytes(m["layers"], m["kv_heads"], m["head_dim"], seq, batch)
    total = weights + kv
    capacity = h["vram_gb"] * 1e9
    resident = capacity > 0 and total <= capacity * 0.9
    # A model that overflows device memory reads its active experts from host
    # RAM, so the VRAM figure does not apply. Using it would overstate a
    # streamed MoE by roughly the ratio of VRAM to host bandwidth.
    if resident:
        effective_bw = h["bandwidth_gbs"]
    elif h["kind"] == "gpu":
        effective_bw = h.get("host_gbs", h["bandwidth_gbs"])
    else:
        effective_bw = h["bandwidth_gbs"]
    decode = decode_ceiling(effective_bw, active)
    prefill = prefill_ceiling(h["tflops"], m["active_b"])
    result = {
        "model": m["id"],
        "quant": quant,
        "hardware": h["id"],
        "weights_gb": round(weights / 1e9, 3),
        "kv_gb": round(kv / 1e9, 3),
        "total_gb": round(total / 1e9, 3),
        "capacity_gb": h["vram_gb"],
        "resident": resident,
        "streamed": capacity == 0 or not resident,
        "decode_tps": round(decode, 1),
        "prefill_tps": round(prefill, 1),
        "effective_bandwidth_gbs": effective_bw,
        "bound": "memory" if decode <= prefill else "compute",
        "seq": seq,
        "batch": batch,
        "disclosure": DISCLOSURE,
    }
    if acceptance > 0 and draft_len > 0:
        tokens = speculative_tokens(acceptance, draft_len)
        result["speculative_tokens_per_pass"] = round(tokens, 2)
        result["speculative_tps"] = round(decode * tokens, 1)
        result["speculative_note"] = "upper bound; assumes verification costs one decode pass"
    return result


def fit(model_id, quant, hardware_id, seq=4096, batch=1):
    """Report whether the weights and cache fit in device memory."""
    r = roofline(model_id, quant, hardware_id, seq=seq, batch=batch)
    overflow = max(0.0, r["total_gb"] - r["capacity_gb"] * 0.9)
    return {
        "model": r["model"],
        "quant": r["quant"],
        "hardware": r["hardware"],
        "total_gb": r["total_gb"],
        "capacity_gb": r["capacity_gb"],
        "fits": r["resident"],
        "overflow_gb": round(overflow, 3),
        "seq": seq,
        "disclosure": DISCLOSURE,
    }


def plan():
    """The lanes worth knowing before buying or renting hardware."""
    return [
        roofline("voidasi-0.6b", "q4_k_m", "ddr4-dual"),
        roofline("voidasi-8b", "q4_k_m", "rtx3060"),
        roofline("voidasi-8b", "q4_k_m", "ddr4-dual"),
        roofline("moe-35b-a3b", "iq3_xxs", "rtx3060", acceptance=0.7, draft_len=4),
    ]


def text_plan():
    lines = ["VOIDASI INFERENCE LANES", "- " + DISCLOSURE, ""]
    for r in plan():
        lines.append(
            "%-14s %-9s %-11s %6.2f GB  decode %7.1f tok/s  prefill %7.1f tok/s  %s"
            % (r["model"], r["quant"], r["hardware"], r["total_gb"],
               r["decode_tps"], r["prefill_tps"],
               "resident" if r["resident"] else "streamed")
        )
        if "speculative_tps" in r:
            lines.append(
                "    speculative x%.2f -> %7.1f tok/s (upper bound)"
                % (r["speculative_tokens_per_pass"], r["speculative_tps"])
            )
    return "\n".join(lines)


def text_roofline(result):
    lines = [
        "ROOFLINE  %s  %s  on %s"
        % (result["model"], result["quant"], result["hardware"]),
        "- weights %.2f GB, kv %.2f GB at seq %d, batch %d"
        % (result["weights_gb"], result["kv_gb"], result["seq"], result["batch"]),
        "- capacity %.1f GB -> %s"
        % (result["capacity_gb"],
           "resident" if result["resident"] else "streamed from host memory"),
        "- decode ceiling %7.1f tok/s (bandwidth bound)"
        % result["decode_tps"],
        "- prefill ceiling %6.1f tok/s (compute bound)"
        % result["prefill_tps"],
        "- bound by %s" % result["bound"],
    ]
    if "speculative_tps" in result:
        lines.append(
            "- speculative x%.2f -> %7.1f tok/s"
            % (result["speculative_tokens_per_pass"], result["speculative_tps"])
        )
        lines.append("  " + result["speculative_note"])
    lines.append("- " + DISCLOSURE)
    return "\n".join(lines)
