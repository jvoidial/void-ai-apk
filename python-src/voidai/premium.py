"""Opt-in access to OpenAI GPT-6.3 Astra through OpenRouter.

This module configures API access only. It does not download weights, training
data, hidden reasoning, or model internals. Defaults keep the existing routing
and keys unchanged.
"""

from __future__ import annotations

import os

PREMIUM_MODEL = "openai/gpt-6.3-astra"
PREMIUM_BATCH_MODEL = "openai/gpt-6.3-astra:batch"
PREMIUM_MODELS = (PREMIUM_MODEL, PREMIUM_BATCH_MODEL)
REASONING_EFFORTS = ("minimal", "low", "medium", "high", "xhigh")

CAPABILITIES = {
    "context_tokens": 1050000,
    "max_output_tokens": 128000,
    "input_modalities": ("text", "image", "file", "audio"),
    "output_modalities": ("text",),
    "tools": ("function_calling", "web_search", "apply_patch"),
    "structured_outputs": True,
    "reasoning": True,
    "batch": True,
    "weights": False,
    "training_data": False,
    "distillation": False,
}


def _flag(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def enabled() -> bool:
    return _flag("VOIDAI_PREMIUM_ENABLED").lower() in ("1", "true", "yes", "on")


def model() -> str:
    value = _flag("VOIDAI_PREMIUM_MODEL", PREMIUM_MODEL)
    return value if value in PREMIUM_MODELS else PREMIUM_MODEL


def batch_model() -> str:
    return PREMIUM_BATCH_MODEL


def is_premium_model(value: str | None) -> bool:
    return str(value or "").strip() in PREMIUM_MODELS


def _bounded_int(name: str, default: int, low: int, high: int) -> int:
    raw = _flag(name)
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return default
    return max(low, min(high, value))


def max_output_tokens() -> int:
    return _bounded_int("VOIDAI_PREMIUM_MAX_OUTPUT_TOKENS", 8192, 256, 128000)


def max_input_chars() -> int:
    return _bounded_int("VOIDAI_PREMIUM_MAX_INPUT_CHARS", 180000, 1000, 3500000)


def reasoning_effort() -> str:
    value = _flag("VOIDAI_PREMIUM_REASONING_EFFORT", "medium").lower()
    return value if value in REASONING_EFFORTS else "medium"


def request_options() -> dict:
    """Return opt-in request options for the premium model."""
    return {
        "model": model(),
        "max_tokens": max_output_tokens(),
        "reasoning_effort": reasoning_effort(),
    }


def describe() -> dict:
    return {
        "enabled": enabled(),
        "model": model(),
        "batch_model": batch_model(),
        "models": list(PREMIUM_MODELS),
        "reasoning_effort": reasoning_effort(),
        "max_output_tokens": max_output_tokens(),
        "max_input_chars": max_input_chars(),
        "capabilities": {
            key: list(value) if isinstance(value, tuple) else value
            for key, value in CAPABILITIES.items()
        },
        "boundary": (
            "API access only; no weights, training data, hidden reasoning, "
            "or distillation rights."
        ),
    }
