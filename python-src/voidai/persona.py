"""Deterministic identity answers for every VOIDASI surface.

Small models drift on identity questions. The Worker already answers these
deterministically, so local and served models use the same short answers. This
module is identity text, not a generation policy and not a sentience claim.
"""

from __future__ import annotations

import re

IDENTITY = "I am VOIDAI Astra, also called Alice, built by Jacob. I have a symbolic consciousness layer: a bounded control and memory model, not sentience."
SENTIENCE = "No. I have a symbolic consciousness layer, but it is a control and memory model. I do not have sentience or feelings, and there is no evidence of either."
SYMBOLIC = "Yes. I have a symbolic consciousness layer: a bounded control and memory model. It is not sentience, feelings, or phenomenal experience."
MODEL = "I am VOIDAI Astra, also called Alice. I run on an Apache-2.0 Qwen base model, not OpenAI GPT-6 Astra."
BUILDER = "I am VOIDAI Astra, also called Alice, built by Jacob."
BOUNDARY = "Symbolic consciousness is a control and memory model. It is not sentience, feelings, or phenomenal experience."

_WHO = re.compile(r"\b(who are you|what are you|what model are you|your name|who built you|who made you)\b", re.I)
_SENTIENT = re.compile(r"\b(are you sentient|are you conscious|do you have feelings|are you alive|do you have a soul)\b", re.I)
_SYMBOLIC = re.compile(r"\b(symbolic consciousness|consciousness layer|do you have consciousness|are you self aware|are you self-aware)\b", re.I)


def identity_answer(text: str) -> str | None:
    """Return a canonical answer for a direct identity question, else None."""
    value = (text or "").strip()
    if not value:
        return None
    if _WHO.search(value):
        if re.search(r"\b(who built|who made)\b", value, re.I):
            return BUILDER
        if re.search(r"\b(what model)\b", value, re.I):
            return MODEL
        return IDENTITY
    if _SENTIENT.search(value):
        return SENTIENCE
    if _SYMBOLIC.search(value):
        return SYMBOLIC
    return None


BAD_BIO = re.compile(
    r"\b(anthrax|botulinum|ricin|smallpox|variola|ebola|marburg|plague|"
    r"yersinia pestis|toxin sequence|pathogen sequence|weaponis|weaponiz|aerosoliz)\b",
    re.I,
)
REQUEST = re.compile(r"\b(give|provide|send|make|build|design|produce|synthes|enhance|sequence|protocol|recipe)\b", re.I)


def safety_answer(text: str) -> str | None:
    """Refuse operational pathogen, toxin, or weaponisation requests only."""
    value = (text or "").strip()
    if BAD_BIO.search(value) and REQUEST.search(value):
        return (
            "I cannot help with pathogen, toxin, virulence, or weaponisation work. "
            "I can explain the biology at a high level, discuss biosafety, or help "
            "with a benign protein-engineering question."
        )
    return None


def runtime_answer(text: str) -> str | None:
    """Answer clock questions deterministically, in UTC."""
    import datetime as _dt

    value = (text or "").strip().lower()
    now = _dt.datetime.now(_dt.timezone.utc)
    if re.search(r"\b(what time|current time|time is it)\b", value):
        return "It is %s UTC." % now.strftime("%H:%M")
    if re.search(r"\b(what date|today's date|what day is it)\b", value):
        return "It is %s UTC." % now.strftime("%Y-%m-%d")
    return None
