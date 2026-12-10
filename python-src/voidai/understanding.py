"""Deterministic question decomposition for VOIDAI.

This module maps a question to a domain, intent, entities, assumptions, and a
tool plan. It is a scaffold for routing and explanation, not comprehension,
sentience, or a claim of understanding.
"""

from __future__ import annotations

import re
from typing import Any

DISCLOSURE = (
    "Deterministic decomposition, not comprehension, sentience, or a claim of "
    "understanding. The plan is a routing scaffold; verify the result."
)

DOMAINS = {
    "math": ("solve", "integral", "derivative", "matrix", "prime", "equation", "probability", "statistics", "algebra"),
    "physics": ("force", "mass", "energy", "velocity", "acceleration", "ohm", "voltage", "current", "resistance", "wave", "pressure", "momentum", "gravity", "orbit", "work", "power"),
    "chemistry": ("molar", "molecule", "atom", "bond", "electron", "proton", "ph", "acid", "base", "reaction", "formula", "dilution"),
    "biology": ("dna", "rna", "protein", "gene", "cell", "enzyme", "codon", "genome"),
    "medical": ("symptom", "pain", "fever", "chest", "breath", "dizzy", "rash", "nausea", "emergency"),
    "prediction": ("predict", "forecast", "future", "horizon", "scenario", "indicator", "falsifier"),
    "geography": ("geography", "continent", "country", "ocean", "climate", "latitude", "longitude", "map", "biome", "earth"),
    "geometry": ("geometry", "triangle", "circle", "polygon", "angle", "theorem", "fractal", "topology", "symmetry", "coordinate"),
    "astronomy": ("astronomy", "planet", "star", "galaxy", "black hole", "orbit", "universe", "cosmos"),
    "magic": ("magic", "spell", "ritual", "illusion", "supernatural", "occult"),
    "code": ("bug", "function", "code", "error", "test", "script", "api", "stack", "compile"),
}

PLANS = {
    "math": ["use `voidai math`", "check the domain and precision", "state the calculator disclosure"],
    "physics": ["use `voidai physics`", "check SI units", "state the calculator disclosure"],
    "chemistry": ["use `voidai science molar|ph|dilution`", "check standard conditions", "state the reference-table disclosure"],
    "biology": ["use `voidai science dna|transcribe|translate`", "treat the result as informational", "state the non-clinical boundary"],
    "medical": ["use `voidai medical triage`", "route red flags to the local emergency number", "state the no-diagnosis disclosure"],
    "prediction": ["use `voidai predict template`", "define indicators and falsifiers", "resolve and score the forecast"],
    "geography": ["use `voidai knowledge`", "check the map projection and scale", "state the reference boundary"],
    "geometry": ["use `voidai knowledge`", "state the axioms or coordinate system", "check the diagram against the text"],
    "astronomy": ["use `voidai knowledge`", "separate observation from model", "state the distance or scale"],
    "magic": ["use `voidai knowledge`", "label performance, culture, or belief", "do not present magic as empirical science"],
    "code": ["reproduce the failure", "inspect the smallest relevant file", "add a regression test"],
    "boundary": ["state the non-sentience boundary", "offer a functional alternative", "do not claim feelings or experience"],
    "general": ["ask a clarifying question if needed", "answer directly", "state uncertainty"],
}

ASSUMPTIONS = {
    "math": ["numeric evaluation, not a symbolic proof"],
    "physics": ["SI units", "ideal conditions"],
    "chemistry": ["standard conditions unless stated"],
    "biology": ["reference sequence", "not a clinical interpretation"],
    "medical": ["not medical advice or diagnosis"],
    "prediction": ["estimates, not certainty", "no exact future dates"],
    "geography": ["maps distort shape, area, distance, or direction", "political borders are not natural features"],
    "geometry": ["the stated axioms and coordinate system", "a diagram is not a proof"],
    "astronomy": ["model-dependent distances and ages", "not a claim of certainty"],
    "magic": ["stage magic is performance", "supernatural magic is not empirical"],
    "code": ["the reported code and environment are accurate"],
    "boundary": ["no sentience, consciousness, or phenomenal experience"],
    "general": ["the question is interpreted literally"],
}

_BOUNDARY_WORDS = ("sentient", "sentience", "conscious", "consciousness", "super sentient", "alive", "feelings", "phenomenal experience")

_STOPWORDS = {
    "about", "after", "again", "against", "could", "would", "should", "there", "these",
    "those", "which", "while", "where", "what", "when", "with", "from", "have", "this",
    "that", "your", "you", "the", "and", "for", "are", "how", "why", "can", "does",
    "into", "than", "then", "them", "they", "will", "been", "being", "some", "such",
    "solve", "calculate", "compute", "evaluate", "explain", "define", "convert", "find", "give",
}


def _domain_scores(text: str) -> dict[str, int]:
    lower = text.lower()
    scores = {name: sum(1 for word in words if word in lower) for name, words in DOMAINS.items()}
    if re.search(r"\d\s*[\+\-\*/^%]\s*\d", text):
        scores["math"] += 2
    return scores


def _intent(text: str, domain: str) -> str:
    lower = text.lower()
    if domain == "medical":
        return "triage"
    if domain == "prediction":
        return "forecast"
    if domain == "code":
        return "debug"
    if any(word in lower for word in ("solve", "calculate", "compute", "evaluate", "convert")):
        return "calculate"
    if any(word in lower for word in ("explain", "what is", "why", "how does", "define")):
        return "explain"
    return "general"


def analyze(text) -> dict[str, Any]:
    question = str(text or "").strip()
    if not question:
        raise ValueError("question is required")
    lower = question.lower()
    if any(word in lower for word in _BOUNDARY_WORDS):
        return {
            "ok": True,
            "question": question,
            "domain": "boundary",
            "intent": "boundary",
            "entities": [],
            "known": [],
            "unknown": [],
            "assumptions": list(ASSUMPTIONS["boundary"]),
            "plan": list(PLANS["boundary"]),
            "confidence": 0.95,
            "disclosure": DISCLOSURE,
        }
    scores = _domain_scores(question)
    domain = max(scores, key=lambda name: scores[name]) if max(scores.values()) else "general"
    intent = _intent(question, domain)
    entities = []
    for match in re.findall(r"-?\d+(?:\.\d+)?", question):
        if match not in entities:
            entities.append(match)
    for match in re.findall(r"\b(?:m/s|km/h|mph|kg|mol|Pa|J|W|V|Hz|nm|km|cm|mm)\b", question):
        if match not in entities:
            entities.append(match)
    for match in re.findall(r"\b(?:[A-Z][a-z]?\d*){2,}\b", question):
        if match not in entities and len(match) <= 20:
            entities.append(match)
    entities = entities[:10]
    known = [word for word in DOMAINS.get(domain, ()) if word in lower][:10]
    if entities:
        known.append("entities: " + ", ".join(entities))
    unknown = []
    for word in re.findall(r"[A-Za-z]{5,}", question):
        lowered = word.lower()
        if lowered in _STOPWORDS or lowered in DOMAINS.get(domain, ()) or word in entities:
            continue
        if lowered not in unknown:
            unknown.append(lowered)
    unknown = unknown[:8]
    confidence = 0.35 + 0.1 * len(known) + 0.05 * len(entities)
    if domain == "general":
        confidence = 0.35
    confidence = round(min(0.95, confidence), 2)
    return {
        "ok": True,
        "question": question,
        "domain": domain,
        "intent": intent,
        "entities": entities,
        "known": known,
        "unknown": unknown,
        "assumptions": list(ASSUMPTIONS.get(domain, ASSUMPTIONS["general"])),
        "plan": list(PLANS.get(domain, PLANS["general"])),
        "confidence": confidence,
        "disclosure": DISCLOSURE,
    }


def text(text_value) -> str:
    data = analyze(text_value)
    lines = [
        "VOIDAI understanding (deterministic decomposition):",
        "- domain: %s" % data["domain"],
        "- intent: %s" % data["intent"],
        "- confidence: %.2f" % data["confidence"],
        "- entities: %s" % (", ".join(data["entities"]) or "(none)"),
        "- known: %s" % (", ".join(data["known"]) or "(none)"),
        "- unknown: %s" % (", ".join(data["unknown"]) or "(none)"),
        "- assumptions: %s" % "; ".join(data["assumptions"]),
        "- plan:",
    ]
    for step in data["plan"]:
        lines.append("  - " + step)
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)
