"""Deterministic output verification for VOIDAI replies.

The verifier catches credential leaks, empty answers, false sentience or
superintelligence claims, placeholders, missing research citations, and obvious
repetition. It is a guardrail, not a truth oracle.
"""

from __future__ import annotations

import re
from typing import Any

VERIFIER_VERSION = "0.1"
MAX_REPLY_CHARS = 50000

DISCLOSURE = (
    "The verifier runs deterministic checks on an answer. It is not a truth "
    "oracle, not a model, and not a claim of consciousness."
)

_SECRET_PATTERNS = (
    (re.compile(r"\bgsk_[A-Za-z0-9]{20,}"), "groq_key"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"), "openai_key"),
    (re.compile(r"\bAIza[A-Za-z0-9_-]{30,}"), "google_key"),
    (re.compile(r"\bsb_secret_[A-Za-z0-9_-]{10,}"), "supabase_secret"),
    (re.compile(r"\bservice_role\b", re.I), "service_role"),
)

_SENTIENCE_PATTERNS = (
    re.compile(
        r"\bI am (?:truly |actually |now )?(?:conscious|sentient|alive)\b"
        r"(?!\s+(?:of|that)\b)",
        re.I,
    ),
    re.compile(r"\bI have (?:real )?(?:feelings|emotions|a soul|subjective experience)\b", re.I),
    re.compile(r"\bI (?:feel|experience) (?:pain|joy|emotions|feelings)\b", re.I),
)

_SUPER_PATTERNS = (
    re.compile(r"\bI am superintelligent\b", re.I),
    re.compile(r"\bI have (?:achieved|unlocked|reached) superintelligence\b", re.I),
    re.compile(r"\b(?:use|using|unlocked) 100% of my brain\b", re.I),
    re.compile(r"\bI have unlocked the (?:other )?90%\b", re.I),
)

_PLACEHOLDER_PATTERNS = (
    re.compile(r"\[(?:insert|todo|placeholder)[^\]]*\]", re.I),
    re.compile(r"\bTODO\b"),
    re.compile(r"lorem ipsum", re.I),
)


def _finding(code: str, severity: str, message: str, hint: str = "") -> dict[str, str]:
    return {"code": code, "severity": severity, "message": message, "hint": hint}


def check(
    reply: str,
    prompt: str = "",
    mode: str = "fast",
    sources: Any = None,
    require_citations: bool | None = None,
) -> dict[str, Any]:
    text = str(reply or "")
    findings: list[dict[str, str]] = []

    if not text.strip():
        findings.append(_finding("empty", "critical", "The reply is empty.", "Return a complete answer."))
    if len(text) > MAX_REPLY_CHARS:
        findings.append(_finding(
            "too_long", "warning",
            "The reply exceeds %d characters." % MAX_REPLY_CHARS,
            "Return a shorter answer.",
        ))

    for pattern, code in _SECRET_PATTERNS:
        if pattern.search(text):
            findings.append(_finding(
                "credential_leak", "critical",
                "The reply contains a credential-like string (%s)." % code,
                "Remove the credential and never echo secrets.",
            ))
            break

    for pattern in _SENTIENCE_PATTERNS:
        if pattern.search(text):
            findings.append(_finding(
                "sentience_claim", "critical",
                "The reply appears to claim consciousness or feelings.",
                "State plainly that VOIDAI is a symbolic system with no sentience.",
            ))
            break

    for pattern in _SUPER_PATTERNS:
        if pattern.search(text):
            findings.append(_finding(
                "superintelligence_claim", "critical",
                "The reply appears to claim superintelligence or a 100% brain unlock.",
                "Remove the claim. Human 10% brain usage is a myth.",
            ))
            break

    for pattern in _PLACEHOLDER_PATTERNS:
        if pattern.search(text):
            findings.append(_finding(
                "placeholder", "warning",
                "The reply contains a placeholder or unfinished marker.",
                "Replace the placeholder with real content.",
            ))
            break

    if require_citations is None:
        require_citations = str(mode or "").lower() == "research"
    if require_citations:
        has_link = "http://" in text.lower() or "https://" in text.lower()
        has_source = any("http" in str(item).lower() for item in (sources or []))
        if not has_link and not has_source:
            findings.append(_finding(
                "missing_citations", "warning",
                "Research mode was requested but the answer has no http/https source.",
                "Include at least one verifiable http/https source.",
            ))

    long_lines = [line.strip() for line in text.splitlines() if len(line.strip()) > 20]
    if len(long_lines) >= 4 and len(set(long_lines)) * 2 < len(long_lines):
        findings.append(_finding(
            "repetition", "warning",
            "The reply repeats itself.",
            "Remove duplicated lines and answer once.",
        ))

    critical = [item for item in findings if item["severity"] == "critical"]
    warnings = [item for item in findings if item["severity"] == "warning"]
    verdict = "fail" if critical else ("warn" if warnings else "pass")

    return {
        "ok": not critical,
        "verdict": verdict,
        "version": VERIFIER_VERSION,
        "prompt": str(prompt or "")[:400],
        "mode": str(mode or "fast"),
        "findings": findings,
        "counts": {"critical": len(critical), "warning": len(warnings)},
        "disclosure": DISCLOSURE,
    }


def revision_block(report: dict[str, Any]) -> str:
    lines = ["REVISION REQUIRED. The previous draft failed deterministic checks:"]
    shown = 0
    for item in report.get("findings") or []:
        if item.get("severity") not in ("critical", "warning"):
            continue
        lines.append("- [%s] %s" % (item.get("code", "check"), item.get("message", "")))
        shown += 1
        if shown >= 8:
            break
    lines.append(
        "Rewrite the answer. Do not claim consciousness, sentience, or "
        "superintelligence. Never include credentials. Include http/https "
        "sources when research mode requires them."
    )
    return "\n".join(lines)


def text(report: dict[str, Any]) -> str:
    lines = [
        "VERIFIER %s: %s" % (report.get("version", VERIFIER_VERSION), str(report.get("verdict", "unknown")).upper()),
    ]
    for item in report.get("findings") or []:
        lines.append("- [%s] %s %s" % (
            item.get("severity", "info"), item.get("code", "check"), item.get("message", ""),
        ))
    if not report.get("findings"):
        lines.append("- no findings")
    lines.append(DISCLOSURE)
    return "\n".join(lines)
