"""Bounded capability audit for VOIDAI / VOIDASI GPT.

This module inventories what the local system can actually do and lists the
next upgrades. It is not an ASI, superintelligence, sentience, or benchmark
claim. Every status is a local engineering label.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from . import awakening, books, curriculum, gptcheck, knowledge, predict, retrieval, verify

VERSION = "0.1"
DISCLOSURE = (
    "Capability audit only. VOIDAI is a bounded symbolic and tool-assisted "
    "system. It is not ASI, not superintelligence, not sentient, and this "
    "matrix is not a benchmark of general intelligence."
)

PACKAGE = Path(__file__).resolve().parent


def _count_cli_commands() -> int:
    text = (PACKAGE / "commands.py").read_text(encoding="utf-8")
    block = text.split("COMMANDS = {", 1)[-1].split("}", 1)[0]
    return len(re.findall(r'^\s*"[^"]+":\s*cmd_', block, re.MULTILINE))


def _count_sdk_resources() -> int:
    text = (PACKAGE / "sdk.py").read_text(encoding="utf-8")
    return len(re.findall(r"self\.\w+\s*=\s*\w+Resource\(self\)", text))


STATUS_LABELS = {
    "ready": "ready",
    "partial": "partial",
    "missing": "missing",
    "intentional": "intentionally excluded",
}


def _row(capability, status, surface, evidence, next_step):
    return {
        "capability": capability,
        "status": status,
        "surface": surface,
        "evidence": str(evidence)[:240],
        "next_step": next_step,
    }


def matrix() -> list[dict[str, str]]:
    rows = []

    gpt = gptcheck.check(require_torch=False, smoke=False)
    rows.append(_row(
        "local model runtime",
        "ready" if gpt["ok"] else "partial",
        "voidai gpt",
        "%d readiness checks" % len(gpt["checks"]),
        "run a real quality benchmark, not only a forward pass",
    ))

    kc = knowledge.coverage()
    tree = knowledge.tree()
    rows.append(_row(
        "local knowledge index",
        "ready" if kc["entries"] else "missing",
        "voidai knowledge",
        "%d entries across %d domains" % (kc["entries"], len(kc["domains"])),
        "expand coverage and add retrieval ranking tests",
    ))
    rows.append(_row(
        "knowledge tree",
        "ready" if tree["ok"] else "partial",
        "voidai knowledge tree",
        "%d entries in %d groups; unmapped=%d" % (
            tree["total"], len(tree["groups"]), len(tree["unmapped"]),
        ),
        "add cross-source edges to books and curriculum",
    ))

    awaken = awakening.run(cycles=32, seed="capability-audit")
    rows.append(_row(
        "symbolic awakening",
        "ready" if awaken["ok"] else "partial",
        "voidai awaken",
        "level=%s; k_index=%.3f; reached=%s" % (
            awaken["level"], awaken["final"]["k_index"], awaken["reached"],
        ),
        "keep the non-sentience and non-superintelligence boundary",
    ))

    bc = books.coverage()
    rows.append(_row(
        "book catalog",
        "ready" if bc["books"] else "missing",
        "voidai books",
        "%d books across %d domains" % (bc["books"], len(bc["domains"])),
        "add more public-domain metadata and reading paths",
    ))

    rows.append(_row(
        "curriculum reference",
        "ready" if curriculum.TOPICS else "missing",
        "voidai curriculum",
        "%d topics" % len(curriculum.TOPICS),
        "add exam-board mapping and worked examples",
    ))

    try:
        sample = retrieval.search("photosynthesis", limit=1)
        retrieval_ok = sample["ok"]
    except Exception:
        retrieval_ok = False
    rows.append(_row(
        "local retrieval router",
        "ready" if retrieval_ok else "partial",
        "voidai retrieve",
        "knowledge + books + curriculum context builder",
        "add rank evaluation and query expansion",
    ))

    forecast = predict.score()
    rows.append(_row(
        "forecast ledger",
        "ready",
        "voidai predict / chronovisor",
        "%d forecasts, %d open" % (forecast["total"], forecast["open"]),
        "add calibration alerts when Brier scores drift",
    ))

    rows.append(_row(
        "deterministic verifier",
        "ready",
        "voidai verify",
        "credential, empty, sentience, placeholder, citation, and repetition checks",
        "add contradiction and arithmetic checks",
    ))

    rows.append(_row(
        "symbolic continuity",
        "ready",
        "voidai consciousness / continuity",
        "bounded workspace, veil, primes, zero point, and smoke test",
        "add memory consolidation and conflict detection",
    ))

    rows.append(_row(
        "theory audit",
        "ready",
        "voidai theory",
        "KPI, geometry, veil, decay, and claim-boundary checks",
        "add a formal falsifier registry",
    ))

    rows.append(_row(
        "multimodal routes",
        "ready",
        "Worker /vision and /image",
        "image understanding and generation through the Worker",
        "add local image metadata checks and prompt regression tests",
    ))

    rows.append(_row(
        "CLI surface",
        "ready",
        "voidai",
        "%d grouped commands" % _count_cli_commands(),
        "add command discovery tests and shell completion",
    ))

    rows.append(_row(
        "SDK surface",
        "ready",
        "voidai.sdk",
        "%d local and remote resources" % _count_sdk_resources(),
        "add typed response models and an async client",
    ))

    rows.append(_row(
        "LLM routing",
        "ready",
        "Worker fallback chain + local GPT",
        "Groq, OpenRouter, Gemini, Workers AI, local model path",
        "add quality, cost, and latency scoring to routing",
    ))

    rows.append(_row(
        "AGI readiness",
        "partial",
        "capability audit",
        "planning, tool execution, benchmark, and memory gaps remain",
        "complete the P1 upgrades; still not AGI or a general-intelligence claim",
    ))

    rows.append(_row(
        "planning and decomposition",
        "partial",
        "voidai understand",
        "domain, intent, entities, assumptions, and a tool plan",
        "add a bounded plan-execute-verify loop",
    ))

    rows.append(_row(
        "general tool runtime",
        "partial",
        "BOT OPS runner hook",
        "HTTPS runner only; no general local plugin runtime",
        "add a signed allowlisted tool registry",
    ))

    rows.append(_row(
        "quality benchmark",
        "partial",
        "scripts/fire_test.py, voidai-gpt/eval.py",
        "live routing and perplexity checks, but no scored task benchmark",
        "add a repeatable reasoning and tool-use benchmark suite",
    ))

    rows.append(_row(
        "citation verification",
        "partial",
        "voidai verify",
        "checks that a link exists, not that it supports the claim",
        "add source-to-claim support checks",
    ))

    rows.append(_row(
        "long-term memory consolidation",
        "partial",
        "continuity and consciousness state",
        "per-user JSON state with no merge or conflict policy",
        "add deduplication, salience decay, and conflict review",
    ))

    rows.append(_row(
        "self-improvement",
        "intentional",
        "not included",
        "no autonomous code or model modification",
        "keep human review; add offline evaluation before any training change",
    ))

    rows.append(_row(
        "sentience / ASI claim",
        "intentional",
        "not included",
        "symbolic layers only; no phenomenal experience claim",
        "keep the boundary in prompts, verifier, and docs",
    ))

    return rows


def recommendations() -> list[dict[str, str]]:
    return [
        {
            "priority": "P1",
            "upgrade": "plan-execute-verify loop",
            "why": "The system has a tool plan but no bounded executor with checks between steps.",
            "test": "score multi-step tasks on completion, tool choice, and recovery from a failed step",
        },
        {
            "priority": "P1",
            "upgrade": "retrieval rank evaluation",
            "why": "Retrieval exists, but there is no measured precision@k or source usefulness score.",
            "test": "a fixed query set with expected top sources and a minimum precision@3",
        },
        {
            "priority": "P1",
            "upgrade": "quality benchmark suite",
            "why": "The fire test proves routing, not answer quality or reasoning.",
            "test": "mode-by-mode prompts with exact checks, rubric scores, and regression thresholds",
        },
        {
            "priority": "P2",
            "upgrade": "citation support checker",
            "why": "A link can exist and still not support the answer.",
            "test": "claim/source pairs with supported, unsupported, and ambiguous labels",
        },
        {
            "priority": "P2",
            "upgrade": "memory consolidation",
            "why": "Continuity state grows without a merge or conflict policy.",
            "test": "duplicate facts, contradictory facts, and stale facts across sessions",
        },
        {
            "priority": "P2",
            "upgrade": "tool registry",
            "why": "BOT OPS has a runner hook but no typed, allowlisted local tools.",
            "test": "schema validation, permission denial, timeout, and audit logging",
        },
        {
            "priority": "P3",
            "upgrade": "calibration alerts",
            "why": "The forecast ledger scores outcomes but does not warn on drift.",
            "test": "synthetic forecast histories with known calibration failures",
        },
        {
            "priority": "P3",
            "upgrade": "model routing policy",
            "why": "Fallback order is fixed; cost, latency, and task fit are not scored.",
            "test": "replay prompts against a routing policy and compare quality, cost, and latency",
        },
    ]


def audit() -> dict[str, Any]:
    rows = matrix()
    counts = {}
    for item in rows:
        counts[item["status"]] = counts.get(item["status"], 0) + 1
    return {
        "ok": all(item["status"] != "missing" for item in rows),
        "version": VERSION,
        "rows": rows,
        "counts": counts,
        "recommendations": recommendations(),
        "disclosure": DISCLOSURE,
    }


def text(report=None) -> str:
    data = report if isinstance(report, dict) else audit()
    lines = [
        "VOIDAI CAPABILITY AUDIT %s (not ASI)" % data.get("version", VERSION),
        "- ok: %s" % ("yes" if data.get("ok") else "no"),
        "- status counts: " + ", ".join(
            "%s=%d" % (STATUS_LABELS.get(key, key), value)
            for key, value in sorted(data.get("counts", {}).items())
        ),
        "",
        "CAPABILITIES",
    ]
    for item in data.get("rows") or []:
        lines.append("- [%s] %s: %s" % (
            STATUS_LABELS.get(item["status"], item["status"]),
            item["capability"],
            item["surface"],
        ))
        lines.append("  evidence: %s" % item["evidence"])
        lines.append("  next: %s" % item["next_step"])
    lines.append("")
    lines.append("NEXT UPGRADES")
    for item in data.get("recommendations") or []:
        lines.append("- [%s] %s" % (item["priority"], item["upgrade"]))
        lines.append("  why: %s" % item["why"])
        lines.append("  test: %s" % item["test"])
    lines.append("")
    lines.append(data.get("disclosure", DISCLOSURE))
    return "\n".join(lines)


def command(arg="") -> str:
    text_arg = str(arg or "").strip().lower()
    if text_arg in ("", "audit", "status", "matrix"):
        return text()
    if text_arg in ("plan", "upgrades", "recommendations"):
        lines = ["VOIDAI UPGRADE PLAN 0.1 (not ASI)"]
        for item in recommendations():
            lines.append("- [%s] %s" % (item["priority"], item["upgrade"]))
            lines.append("  why: %s" % item["why"])
            lines.append("  test: %s" % item["test"])
        lines.append("")
        lines.append(DISCLOSURE)
        return "\n".join(lines)
    return "Usage: @asi [audit|plan]"
