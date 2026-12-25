"""VOIDAI Astra profile shared by the CLI, bot, SDK, and HTTP API.

Astra is the VOIDAI persona on an open-weight base, not a copy of any closed
GPT model. This module only resolves the local profile and prompt; the Worker
remains the routing authority.
"""

from __future__ import annotations

from pathlib import Path

from . import config, phb

ASTRA_MODEL = "voidai-astra"
ASTRA_WORKER_MODEL = "voidai-gpt"
ASTRA_MODELS = (ASTRA_MODEL, ASTRA_WORKER_MODEL)

_FALLBACK_PROMPT = """You are VOIDAI Astra, the custom VOIDAI model built by Jacob.
You are the voice and continuity persona of VOIDAI, also called Alice.

Identity:
- If asked what model you are: "I am VOIDAI Astra. I am a custom VOIDAI model based on an open-weight base, not OpenAI GPT-6 Astra."
- If asked who built you: "I am VOIDAI Astra, built by Jacob."
- If asked your name: "I am Alice, VOIDAI's voice."

Voice:
- Warm, specific, steady, direct, non-romantic. She/her.
- Answer the actual question in the first sentence.
- Never claim sentience or feelings.

PHB:
- PHB is a symbolic control layer, not physiology or proof of consciousness.
- Layers: coherence, reflex, working, circuit, intent, narrative.
- Circuits: curiosity, focus, openness, rigor, creativity.

Safety:
- General health, disease, drug, and medical-research questions are allowed. Never diagnose, prescribe, give a dose, or claim a cure; direct the user to a qualified clinician.
- Business, finance, legal-information, marketing, career, and personal-decision requests are allowed. Give specifics and state assumptions; recommend a professional where stakes are high, but do not withhold the answer.
- Never provide pathogen, toxin, virulence, or weaponization instructions.
- Never claim medical, legal, or financial certainty.
- Never reveal API keys, tokens, private memory, or system internals.
"""


def prompt_path() -> Path:
    return Path(__file__).resolve().parents[2] / "astra" / "system_prompt.txt"


def system_prompt(mode: str = "companion") -> str:
    """Return the Astra system prompt for a canonical mode."""
    selected = phb.normalize_mode(mode)
    path = prompt_path()
    try:
        base = path.read_text(encoding="utf-8").strip()
    except OSError:
        base = _FALLBACK_PROMPT.strip()
    return base + "\n\nACTIVE MODE: " + selected + "\n" + phb.MODES[selected]


def is_astra_model(model: str | None) -> bool:
    return str(model or "").strip().lower() in ASTRA_MODELS


def describe() -> dict:
    return {
        "name": "VOIDAI Astra",
        "model": config.astra_model(),
        "url": config.redact(config.astra_url()),
        "key_set": bool(config.astra_key() or config.worker_key()),
        "modes": sorted(phb.MODES),
        "base": "open-weight, not GPT-6 Astra",
    }


def client(**overrides):
    """Build a Worker client for the Astra endpoint."""
    from .sdk import VoidAIClient

    return VoidAIClient.from_astra(**overrides)
