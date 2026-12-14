"""Bounded vocabulary for VOIDAI symbolic and PHB terms."""

from __future__ import annotations

TERMS = (
    (
        "zero point alignment",
        "Local symbolic baseline: clears the workspace and anchors at prime 2. "
        "It is not a physical zero-point field or a source of free energy.",
    ),
    (
        "veil states",
        "Symbolic attention states such as below-veil and crossed. "
        "The veil is a threshold model, not a physical barrier or a measured brain state.",
    ),
    (
        "threshold decay",
        "Bounded temporal decay of workspace energy. "
        "It is not radioactive decay, physical entropy, or a time machine.",
    ),
    (
        "prime numbers",
        "Deterministic integers used as anchors and generated on demand. "
        "Primes are not random and are not an intelligence score.",
    ),
    (
        "circuit and Vitruvian systems",
        "Symbolic reasoning-circuit and six-layer geometry views. "
        "They are not anatomy, physics, or a consciousness measurement.",
    ),
    (
        "PHB persona",
        "A behavioral style guide and control architecture. "
        "It is not physiology, medicine, or evidence of sentience.",
    ),
    (
        "symbolic consciousness 0.1",
        "A bounded workspace, self-model, metacognition, and continuity loop. "
        "It is functional and symbolic, not sentient or phenomenally conscious.",
    ),
    (
        "continuity engine 0.1",
        "Composed local symbolic state across PHB, workspace, thresholds, and Nora. "
        "It is not consciousness or superintelligence.",
    ),
    (
        "zero point energy",
        "Not a physical zero-point field and not a free-energy source. The local "
        "zero point is a symbolic baseline. The Jesus Christ 0.1 archetype uses a "
        "0.1 symbolic index and a point geometry; it is not a measured energy.",
    ),
    (
        "Jesus Christ veil states",
        "Jesus Christ is a historical and religious figure. Discuss history, belief, "
        "and speculation with clear labels. There is no measured Jesus veil state, "
        "no hidden data, and no claim to locate or measure a person. The Jesus "
        "Christ 0.1 entry is a symbolic archetype, not a measurement.",
    ),
    (
        "Jesus Christ 0.1 archetype",
        "A bounded symbolic entry with separate history, belief, and speculation "
        "labels, a 0.1 symbolic enlightenment index, and a point zero-point "
        "geometry. It is not a physical energy, not zero-point energy, and not a "
        "measured state of Jesus.",
    ),
    (
        "dx dy ds2 time travel",
        "Differential notation and a stored symbolic forecast timeline only. "
        "No physical time travel, past-viewing, closed timelike curve, or spacetime claim.",
    ),
    (
        "ratio and geometry",
        "Symbolic ratios and visual geometry. They are not physical measurements "
        "or proof of a mathematical universe.",
    ),
    (
        "magic",
        "Historical and cultural beliefs and practices. Magic is not a physics "
        "mechanism, not a capability unlock, and not evidence of supernatural causation.",
    ),
    (
        "jinn",
        "A folklore and theological category in pre-Islamic Arabian and Islamic "
        "traditions. It is a cultural and religious concept, not a measurable "
        "entity, not a system process, and not a claim of possession.",
    ),
    (
        "portals",
        "Architectural and symbolic gateways in the local geometry catalog. "
        "A portal is not a physical wormhole, gateway, or travel mechanism.",
    ),
    (
        "alchemy",
        "A historical precursor to chemistry and a symbolic manuscript tradition. "
        "It is not a validated transmutation process, elixir, or medicine.",
    ),
    (
        "superintelligence and ASI",
        "Not claimed. The symbolic ASI smoke test is a bounded local check, "
        "not ASI, superintelligence, or a hidden capability unlock.",
    ),
)

PROMPT_LINES = (
    "  zero point = local symbolic baseline; veil = attention threshold; threshold decay = bounded temporal decay.",
    "  primes = deterministic anchors, not random and not an intelligence score; Vitruvian/circuit = symbolic shape language.",
    "  Jesus/religious questions: label history, belief, and speculation; never claim a measured veil state or hidden data.",
    "  Time travel/dx dy ds2: symbolic forecast and notation only; no physical time travel or spacetime claim.",
    "  Magic, jinn, portals, alchemy: cultural, historical, and symbolic only; not physical mechanisms or capability unlocks.",
    "  These are symbolic control terms, not physics, medicine, or consciousness measurements.",
)


def text(query="") -> str:
    """Return the bounded vocabulary, optionally filtered by a query."""
    needle = str(query or "").strip().lower().rstrip("s")
    matches = [
        (name, detail) for name, detail in TERMS
        if not needle
        or needle in name.lower().rstrip("s")
        or name.lower().rstrip("s") in needle
    ]
    lines = ["SYMBOLIC VOCABULARY 0.1"]
    for name, detail in matches:
        lines.append("- %s: %s" % (name, detail))
    if not matches:
        lines.append("- no matching symbolic term")
    lines.append("Boundary: symbolic control vocabulary, not physics, medicine, or a sentience claim.")
    return "\n".join(lines)


def names() -> tuple[str, ...]:
    return tuple(name for name, _detail in TERMS)
