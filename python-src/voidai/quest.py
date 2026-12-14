"""Bounded research planner for life questions and Millennium Prize problems.

This module does not solve open problems. It records what is known, what is
open, what has failed, and what a serious attack would need to prove.
"""

from __future__ import annotations

from typing import Any

from . import discovery

VERSION = "1.0.0"

DISCLOSURE = (
    "Bounded quest planner. Millennium Prize problems remain open except the "
    "Poincare conjecture. Life questions mix empirical, philosophical, and "
    "personal parts. Plans and hypotheses are not proofs, cures, or answers."
)

LIFE_QUESTIONS: tuple[dict[str, str], ...] = (
    {"name": "Origin of life", "question": "How did nonliving chemistry become a self-replicating cell?", "known": "Life uses carbon chemistry, water, membranes, and heredity; early Earth had organic molecules.", "open": "The exact sequence from prebiotic chemistry to metabolism and replication.", "approaches": "Prebiotic chemistry, protocells, hydrothermal vents, and early-Earth geology.", "boundary": "No origin mechanism is proven."},
    {"name": "Meaning and purpose", "question": "What makes a life meaningful?", "known": "People report meaning through relationships, work, creation, service, and belief.", "open": "Whether meaning is discovered, constructed, or both, and how to measure flourishing.", "approaches": "Philosophy, psychology, longitudinal studies, and first-person reflection.", "boundary": "Not a single empirical fact; science can inform but not dictate purpose."},
    {"name": "Consciousness", "question": "How does subjective experience arise from physical processes?", "known": "Consciousness depends on brain activity; many theories compete.", "open": "The neural basis of experience and a reliable measure of consciousness.", "approaches": "Neuroscience, perturbation studies, anesthesia, and competing model predictions.", "boundary": "No accepted consciousness meter or proof of machine sentience."},
    {"name": "Free will and agency", "question": "Do humans have free will, and what does agency require?", "known": "Decisions depend on brain processes shaped by genes, learning, and environment.", "open": "Whether any meaningful freedom survives determinism or indeterminism.", "approaches": "Neuroscience, philosophy of action, and legal responsibility theory.", "boundary": "A philosophical and empirical dispute, not a settled measurement."},
    {"name": "Mortality and death", "question": "What happens at death, and how should mortality shape life?", "known": "Biological death is irreversible in current medicine; grief and fear are common.", "open": "Whether any form of experience survives death; how to live with finitude.", "approaches": "Medicine, palliative care, philosophy, and comparative religion.", "boundary": "No verified evidence of an afterlife is claimed."},
    {"name": "Connection and love", "question": "Why do humans form deep bonds, and what makes them healthy?", "known": "Social bonds affect health, mental health, and survival.", "open": "The full biology of attachment and the ethics of different relationship forms.", "approaches": "Attachment research, longitudinal studies, and philosophy of care.", "boundary": "Not a prescription for any one relationship model."},
    {"name": "Suffering", "question": "Why is there suffering, and what actually reduces it?", "known": "Pain, disease, loss, and injustice cause suffering; some suffering is treatable.", "open": "How to measure suffering and reduce it without causing new harm.", "approaches": "Medicine, psychology, economics, ethics, and palliative care.", "boundary": "No claim that all suffering has a purpose."},
    {"name": "Truth and knowledge", "question": "What can we know, and how do we tell truth from error?", "known": "Observation, logic, replication, and peer criticism improve knowledge.", "open": "The limits of knowledge and how to handle deep uncertainty.", "approaches": "Epistemology, statistics, reproducibility science, and adversarial testing.", "boundary": "No system has all answers; confidence must match evidence."},
    {"name": "Beauty and art", "question": "Why do humans create and respond to beauty?", "known": "Art and music appear in every known culture and affect emotion and memory.", "open": "Whether beauty is objective, cultural, or both.", "approaches": "Aesthetics, anthropology, neuroscience, and art history.", "boundary": "Not a single measurable property."},
    {"name": "Identity and self", "question": "What makes a person the same person over time?", "known": "Memory, body, relationships, and narrative all contribute to identity.", "open": "How to handle memory loss, brain change, and personal transformation.", "approaches": "Philosophy, psychology, neuroscience, and law.", "boundary": "No simple criterion covers every case."},
    {"name": "Ethics and flourishing", "question": "How should people and societies live well together?", "known": "Cooperation, rights, care, and institutions can reduce harm and improve welfare.", "open": "Which ethical framework handles conflicting goods across cultures.", "approaches": "Moral philosophy, empirical ethics, policy trials, and deliberation.", "boundary": "No algorithm settles every moral conflict."},
    {"name": "Future of life and intelligence", "question": "What happens to life and intelligence over the long run?", "known": "Life has persisted for billions of years; intelligence can now shape its own future.", "open": "Whether complex life and civilization can last, and what forms intelligence may take.", "approaches": "Astrobiology, forecasting, AI safety, and long-term risk analysis.", "boundary": "Forecasts are scenarios, not predictions."},
)

MILLENNIUM_PROBLEMS: tuple[dict[str, str], ...] = (
    {
        "name": "P versus NP",
        "status": "open",
        "statement": "If a solution can be checked quickly, can it always be found quickly?",
        "known": "P is contained in NP; many practical problems are NP-complete; relativization, natural-proof, and algebrization barriers constrain simple proofs.",
        "failed": "Naive diagonalization and easy circuit lower bounds do not settle it.",
        "needs": "A proof that P and NP differ, or a polynomial-time algorithm for an NP-complete problem.",
        "subgoals": "Prove lower bounds in restricted models; separate NP from P/poly; find structural barriers; test average-case hardness.",
        "boundary": "No proof or algorithm is claimed.",
    },
    {
        "name": "Riemann hypothesis",
        "status": "open",
        "statement": "Every nontrivial zero of the Riemann zeta function has real part one half.",
        "known": "Enormously many zeros have been verified on the critical line; the hypothesis controls the error term in the prime number theorem.",
        "failed": "Analytic estimates alone and overclaimed short proofs have not settled it.",
        "needs": "A proof for all zeros, or one verified counterexample.",
        "subgoals": "Strengthen zero-free regions; prove statistics for zero spacing; connect to random matrix theory; verify larger ranges.",
        "boundary": "Numerical verification is not a proof.",
    },
    {
        "name": "Yang-Mills existence and mass gap",
        "status": "open",
        "statement": "Construct a rigorous four-dimensional quantum Yang-Mills theory and prove a positive mass gap.",
        "known": "Asymptotic freedom and lattice evidence support the physics; the mass gap is observed in nature.",
        "failed": "Heuristic physics arguments are not a rigorous construction.",
        "needs": "A mathematically well-defined quantum field theory with a mass gap.",
        "subgoals": "Define the measure; prove reflection positivity; control the continuum limit; establish exponential decay of correlations.",
        "boundary": "Lattice evidence is not a proof.",
    },
    {
        "name": "Navier-Stokes existence and smoothness",
        "status": "open",
        "statement": "Do smooth solutions of the three-dimensional incompressible Navier-Stokes equations exist for all time, or can they blow up?",
        "known": "Short-time smooth solutions exist; two-dimensional flows are globally regular; weak solutions exist.",
        "failed": "Energy estimates alone and numerical simulation do not settle global regularity.",
        "needs": "A global regularity proof or a rigorous finite-time blow-up example.",
        "subgoals": "Control vorticity; rule out concentration; prove conditional regularity; build blow-up profiles.",
        "boundary": "No regularity or blow-up result is claimed.",
    },
    {
        "name": "Hodge conjecture",
        "status": "open",
        "statement": "On a complex projective variety, every rational Hodge class is a rational combination of algebraic cycle classes.",
        "known": "The Lefschetz (1,1) theorem handles divisors; many special cases are known.",
        "failed": "Naive cycle constructions and analogies from other settings do not prove the general case.",
        "needs": "A proof for all complex projective varieties.",
        "subgoals": "Study codimension-two cycles; test special varieties; connect Hodge theory to algebraic K-theory.",
        "boundary": "No general proof is claimed.",
    },
    {
        "name": "Birch and Swinnerton-Dyer conjecture",
        "status": "open",
        "statement": "The rank of an elliptic curve over the rationals equals the order of vanishing of its L-function at one.",
        "known": "The rank-zero and rank-one cases are known under standard conditions; parity and average results are partial.",
        "failed": "Direct constructions and average-case results do not settle all ranks.",
        "needs": "A proof for every elliptic curve over the rationals.",
        "subgoals": "Control Sha; prove rank-two cases; connect L-values to regulators; test large data.",
        "boundary": "Computational evidence is not a proof.",
    },
    {
        "name": "Poincare conjecture",
        "status": "solved",
        "statement": "Every simply connected closed three-manifold is a three-sphere.",
        "known": "Grigori Perelman proved it using Ricci flow with surgery and geometrization; the Clay Prize was awarded in 2010 and declined.",
        "failed": "Earlier attempts using topology alone did not close the proof.",
        "needs": "Solved; the remaining work is exposition and verification.",
        "subgoals": "Study Ricci flow; control singularities; prove geometrization.",
        "boundary": "This is the one solved Millennium Prize problem.",
    },
)


def audit() -> dict[str, Any]:
    unsolved = [item for item in MILLENNIUM_PROBLEMS if item["status"] != "solved"]
    return {
        "ok": True,
        "version": VERSION,
        "life_questions": len(LIFE_QUESTIONS),
        "millennium_problems": len(MILLENNIUM_PROBLEMS),
        "millennium_unsolved": len(unsolved),
        "millennium_solved": len(MILLENNIUM_PROBLEMS) - len(unsolved),
        "unsolved_names": [item["name"] for item in unsolved],
        "disclosure": DISCLOSURE,
    }


_STOPWORDS = {
    "what", "the", "and", "for", "with", "how", "why", "who", "are", "does",
    "did", "can", "you", "tell", "about", "explain", "please", "give", "from",
    "that", "this", "have", "has", "was", "were", "will", "would", "should",
    "could",
}


def _tokens(text: str) -> list[str]:
    return [
        token for token in str(text or "").lower().replace("-", " ").split()
        if len(token) > 2 and token not in _STOPWORDS
    ]


def _matches(query: str, item: dict[str, str]) -> bool:
    tokens = _tokens(query)
    if not tokens:
        return False
    haystack = " ".join(item.values()).lower()
    return all(token in haystack for token in tokens)


def lookup(query, limit=8) -> dict[str, Any]:
    text = str(query or "").strip()
    if not text:
        raise ValueError("query is required")
    size = max(1, min(20, int(limit)))
    lowered = text.lower()
    if lowered in ("life", "meaning", "answers to life"):
        want_life, want_prizes = True, False
    elif lowered in ("prizes", "problems", "millennium"):
        want_life, want_prizes = False, True
    else:
        want_life = want_prizes = True
    all_life = lowered in ("everything", "all", "life", "meaning", "answers to life")
    all_prizes = lowered in ("everything", "all", "prizes", "problems", "millennium")
    return {
        "ok": True,
        "version": VERSION,
        "query": text,
        "life": [
            dict(item) for item in LIFE_QUESTIONS
            if want_life and (all_life or _matches(text, item))
        ][:size],
        "prizes": [
            dict(item) for item in MILLENNIUM_PROBLEMS
            if want_prizes and (all_prizes or _matches(text, item))
        ][:size],
        "disclosure": DISCLOSURE,
    }


def plan(query, limit=8) -> dict[str, Any]:
    text = str(query or "").strip()
    if not text:
        raise ValueError("query is required")
    data = lookup(text, limit=limit)
    data["council"] = discovery.council_plan(text, limit=limit)
    data["boundary"] = (
        "This is a research plan: known results, barriers, proof obligations, "
        "and candidate next steps. It is not a proof or a solved problem."
    )
    return data


def context(query, limit=2) -> str:
    text = str(query or "").strip()
    if not text:
        return ""
    tokens = _tokens(text)
    if not tokens:
        return ""
    prizes = [
        item for item in MILLENNIUM_PROBLEMS
        if any(token in " ".join(item.values()).lower() for token in tokens)
    ][:limit]
    life = [
        item for item in LIFE_QUESTIONS
        if any(token in " ".join(item.values()).lower() for token in tokens)
    ][:limit]
    if not prizes and not life:
        return ""
    lines = [
        "[QUEST PLANNER]",
        "Use this as a research map. Known results, open parts, and proof obligations are separate.",
    ]
    for item in prizes:
        lines.append("- %s (%s): %s" % (item["name"], item["status"], item["statement"]))
        lines.append("  known: %s" % item["known"])
        lines.append("  needs: %s" % item["needs"])
        lines.append("  boundary: %s" % item["boundary"])
    for item in life:
        lines.append("- %s: %s" % (item["name"], item["question"]))
        lines.append("  known: %s" % item["known"])
        lines.append("  open: %s" % item["open"])
        lines.append("  boundary: %s" % item["boundary"])
    lines.append("Boundary: plans and hypotheses are not proofs or solved answers.")
    return "\n".join(lines)


def text(data: dict[str, Any]) -> str:
    lines = [
        "VOIDAI QUEST PLANNER",
        "- query: %s" % data["query"],
        "- life questions: %d | Millennium problems: %d" % (
            len(data["life"]), len(data["prizes"]),
        ),
    ]
    for section, key in (("Life questions", "life"), ("Millennium Prize problems", "prizes")):
        if not data[key]:
            continue
        lines.append("")
        lines.append(section + ":")
        for item in data[key]:
            lines.append("- %s" % item["name"])
            for field in ("status", "question", "statement", "known", "open", "failed", "needs", "approaches", "subgoals", "boundary"):
                if item.get(field):
                    lines.append("  %s: %s" % (field, item[field]))
    if data.get("council"):
        lines.append("")
        lines.append("Council lenses: %s" % ", ".join(role["name"] for role in data["council"]["roles"]))
    lines.append("")
    if data.get("boundary"):
        lines.append(data["boundary"])
    if data.get("disclosure") and data["disclosure"] != data.get("boundary"):
        lines.append(data["disclosure"])
    return "\n".join(lines)
