"""Compute, wall-clock, and cost estimates for a training run.

Uses the standard approximation FLOPs ~= 6 * N * D and the Chinchilla rule of
thumb D ~= 20 * N. These are planning figures, not benchmarks; real throughput
depends on the kernel, the sequence length, and the interconnect.
"""

from __future__ import annotations

# Dense bf16/fp16 tensor throughput, TFLOP/s per device.
GPUS = {
    "rtx4090": 165.0,
    "a100": 312.0,
    "h100": 989.0,
}

# Rough market rates, USD per GPU-hour.
PRICES = {
    "rtx4090": 0.35,
    "a100": 1.20,
    "h100": 2.50,
}


def training_flops(params: float, tokens: float) -> float:
    """Forward plus backward, the usual 6ND approximation."""
    return 6.0 * params * tokens


def chinchilla_tokens(params: float, ratio: float = 20.0) -> float:
    return params * ratio


def gpu_hours(params: float, tokens: float, gpu: str, mfu: float = 0.40) -> float:
    """Total device-hours, independent of how many devices you spread them over."""
    peak = GPUS[gpu] * 1e12 * mfu
    return training_flops(params, tokens) / peak / 3600.0


def cost_usd(hours: float, gpu: str, price: float | None = None) -> float:
    """Cost of the whole run: total device-hours times the hourly rate."""
    rate = PRICES[gpu] if price is None else price
    return hours * rate


def estimate(params: float, tokens: float, gpu: str, count: int, mfu: float = 0.40,
             price: float | None = None) -> dict:
    hours = gpu_hours(params, tokens, gpu, mfu)
    return {
        "params": params,
        "tokens": tokens,
        "gpu": gpu,
        "count": count,
        "mfu": mfu,
        "flops": training_flops(params, tokens),
        "gpu_hours": round(hours, 1),
        "wall_clock_hours": round(hours / count, 1),
        "wall_clock_days": round(hours / count / 24.0, 2),
        "cost_usd": round(cost_usd(hours, gpu, price), 2),
        "chinchilla_tokens": chinchilla_tokens(params),
    }
