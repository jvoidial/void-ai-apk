"""Aggregate open questions into a ranked research backlog.

The ledger joins the discovery ledger, quest planner, health frontiers, answer
atlas, and cross-domain matrix. It ranks questions by impact and tractability.
It does not claim that any question is answered.
"""

from __future__ import annotations

import re
import urllib.parse
from datetime import datetime, timezone
from typing import Any

from . import answers, discovery, doi, health, live, nexus, quest

VERSION = "1.0.0"

DISCLOSURE = (
    "Bounded open-question ledger. Entries are unanswered or contested. "
    "Ranking is a research aid, not a claim of solvability or an answer. "
    "Medical and biological entries are reference only."
)

_HIGH_IMPACT = {
    "medicine", "biology", "bacteria", "energy", "climate", "AI", "computing",
    "physics", "mathematics", "life", "neuroscience", "genetics",
}
_HIGH_TRACTION = (
    "trial", "experiment", "assay", "measure", "benchmark", "sequence",
    "proof", "formal verification", "simulation", "survey", "imaging",
)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")[:80]


def _tokens(text: str) -> list[str]:
    stop = {"what", "the", "and", "for", "with", "how", "why", "who", "are", "does", "did", "can", "you", "tell", "about", "explain", "please", "give", "from", "that", "this", "have", "has", "was", "were", "will", "would", "should", "could"}
    return [
        token for token in str(text or "").lower().replace("-", " ").split()
        if len(token) > 2 and token not in stop
    ]


def _tractability(next_step: str) -> str:
    text = str(next_step or "").lower()
    if any(word in text for word in _HIGH_TRACTION):
        return "high"
    if any(word in text for word in ("model", "compare", "analysis", "study", "search")):
        return "medium"
    return "low"


def _impact(domain: str) -> str:
    text = str(domain or "").lower()
    if any(word in text for word in _HIGH_IMPACT):
        return "high"
    if text in ("philosophy", "history", "magic and history", "magic and folklore"):
        return "medium"
    return "medium"


def _answer_type(question: str, next_step: str, domain: str = "") -> str:
    question_text = str(question).lower()
    next_text = str(next_step).lower()
    if str(domain).lower() == "mathematics" or any(
        word in question_text for word in ("proof", "theorem", "conjecture", "prove")
    ):
        return "proof"
    if any(word in question_text for word in ("meaning", "purpose", "ethics", "should", "free will")):
        return "philosophical clarification"
    if any(word in next_text for word in ("trial", "experiment", "assay", "measure", "test", "imaging", "spectroscopy")):
        return "measurement or experiment"
    if any(word in question_text for word in ("origin", "history", "ancient")):
        return "historical reconstruction"
    return "exploration"


def _link(label: str, url: str, kind: str) -> dict[str, str]:
    return {"label": label, "url": url, "kind": kind}


def links_for(domain: str, question: str) -> list[dict[str, str]]:
    text = str(domain or "").lower()
    query = urllib.parse.quote_plus(str(question or "")[:300])
    links = []
    if any(word in text for word in ("mathematics", "polymath")):
        links.append(_link("arXiv", "https://arxiv.org/search/?query=%s&searchtype=all" % query, "preprint index"))
        links.append(_link("OEIS", "https://oeis.org/search?q=%s" % query, "sequence index"))
    if any(word in text for word in ("medicine", "health", "biology", "bacteria", "anatomy", "science frontier")):
        links.append(_link("PubMed", "https://pubmed.ncbi.nlm.nih.gov/?term=%s" % query, "biomedical index"))
        links.append(_link("WHO", "https://www.who.int/home/search?indexCatalogue=genericsearchindex1&searchQuery=%s" % query, "public health"))
    if any(word in text for word in ("life", "philosophy")):
        links.append(_link("Stanford Encyclopedia of Philosophy", "https://plato.stanford.edu/search/searcher.py?query=%s" % query, "philosophy reference"))
    if any(word in text for word in ("physics", "chemistry", "technology", "engineering")):
        links.append(_link("arXiv", "https://arxiv.org/search/?query=%s&searchtype=all" % query, "preprint index"))
        links.append(_link("NIST", "https://www.nist.gov/search?search=%s" % query, "standards"))
    if any(word in text for word in ("magic", "folklore", "history", "historical")):
        links.append(_link("Internet Archive", "https://archive.org/search?query=%s" % query, "archive"))
        links.append(_link("JSTOR", "https://www.jstor.org/action/doBasicSearch?Query=%s" % query, "scholarly archive"))
    links.append(_link("Crossref", "https://search.crossref.org/?q=%s" % query, "DOI index"))
    seen = set()
    unique = []
    for item in links:
        if item["url"] in seen:
            continue
        seen.add(item["url"])
        unique.append(item)
    return unique


def _add(rows: list[dict[str, Any]], seen: dict[str, dict[str, Any]], entry: dict[str, Any]) -> None:
    question = str(entry.get("question") or "").strip()
    if not question:
        return
    key = question.lower()
    if key in seen:
        source = entry.get("source")
        if source and source not in seen[key]["sources"]:
            seen[key]["sources"].append(source)
        return
    status = entry.get("status", "open")
    if status == "established":
        status = "open"
    item = {
        "id": entry.get("id") or _slug(question),
        "source": entry["source"],
        "sources": [entry["source"]],
        "domain": entry.get("domain", "general"),
        "question": question,
        "status": status,
        "known": entry.get("known", ""),
        "next": entry.get("next", ""),
        "answer_test": entry.get("answer_test", ""),
        "boundary": entry.get("boundary", "No answer is claimed."),
        "links": entry.get("links") or links_for(entry.get("domain", "general"), question),
    }
    item["tractability"] = _tractability(item["next"] + " " + item["answer_test"])
    item["impact"] = _impact(item["domain"])
    item["answer_type"] = _answer_type(item["question"], item["next"], item["domain"])
    item["score"] = (
        {"high": 3, "medium": 2, "low": 1}[item["impact"]]
        + {"high": 3, "medium": 2, "low": 1}[item["tractability"]]
        + (1 if item["status"] in ("open", "frontier", "philosophical") else 0)
        + (1 if item["question"].endswith("?") else 0)
    )
    rows.append(item)
    seen[key] = item


def ledger() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: dict[str, dict[str, Any]] = {}
    for item in discovery.OPEN_QUESTIONS:
        _add(rows, seen, {
            "id": item.get("id"),
            "source": "discovery",
            "domain": item.get("domain", "general"),
            "question": item.get("question"),
            "status": item.get("status", "open"),
            "known": item.get("known", ""),
            "next": item.get("approach", ""),
            "answer_test": "A proof, counterexample, or reproducible measurement that settles the question.",
            "boundary": item.get("boundary", "Open problem. No answer is claimed."),
        })
    for item in quest.LIFE_QUESTIONS:
        _add(rows, seen, {
            "source": "quest/life",
            "domain": "life",
            "question": item.get("question"),
            "status": "philosophical",
            "known": item.get("known", ""),
            "next": item.get("approaches", ""),
            "answer_test": "A clarified definition plus empirical tests where the question allows them.",
            "boundary": item.get("boundary", "No single answer is claimed."),
        })
    for item in quest.MILLENNIUM_PROBLEMS:
        if item.get("status") == "solved":
            continue
        _add(rows, seen, {
            "source": "quest/millennium",
            "domain": "mathematics",
            "question": item.get("statement"),
            "status": item.get("status", "open"),
            "known": item.get("known", ""),
            "next": item.get("needs", ""),
            "answer_test": "A verified proof or a verified counterexample.",
            "boundary": item.get("boundary", "No proof is claimed."),
            "links": [
                _link("Clay Mathematics Institute", "https://www.claymath.org/millennium-problems/", "official problem statement"),
                _link("arXiv", "https://arxiv.org/search/?query=%s&searchtype=all" % urllib.parse.quote_plus(str(item.get("statement") or "")[:300]), "preprint index"),
            ],
        })
    for item in health.SCIENCE_FRONTIERS:
        _add(rows, seen, {
            "source": "health/frontier",
            "domain": "science frontier",
            "question": item.get("open"),
            "status": item.get("status", "frontier"),
            "known": item.get("known", ""),
            "next": item.get("test", ""),
            "answer_test": item.get("test", ""),
            "boundary": item.get("boundary", "No answer is claimed."),
        })
    for item in answers.DOMAINS:
        _add(rows, seen, {
            "source": "answers",
            "domain": item.get("name", "general"),
            "question": item.get("open"),
            "status": "open",
            "known": item.get("known", ""),
            "next": "Compare known, open, and failed approaches; design a decisive test.",
            "answer_test": "A mechanistic explanation supported by independent evidence.",
            "boundary": "Bounded answer atlas; no answer is claimed.",
        })
    for item in nexus.TOPICS:
        _add(rows, seen, {
            "source": "nexus",
            "domain": item.get("domain", "general"),
            "question": item.get("open"),
            "status": item.get("status", "open"),
            "known": item.get("known", ""),
            "next": item.get("test", ""),
            "answer_test": item.get("test", ""),
            "boundary": item.get("boundary", "Candidate question, not a discovery."),
        })
    rows.sort(key=lambda item: (-item["score"], item["domain"], item["question"]))
    return rows


def audit() -> dict[str, Any]:
    rows = ledger()
    by_source: dict[str, int] = {}
    by_status: dict[str, int] = {}
    by_domain: dict[str, int] = {}
    by_answer_type: dict[str, int] = {}
    for item in rows:
        by_source[item["source"]] = by_source.get(item["source"], 0) + 1
        by_status[item["status"]] = by_status.get(item["status"], 0) + 1
        by_domain[item["domain"]] = by_domain.get(item["domain"], 0) + 1
        by_answer_type[item["answer_type"]] = by_answer_type.get(item["answer_type"], 0) + 1
    return {
        "ok": True,
        "version": VERSION,
        "total": len(rows),
        "by_source": by_source,
        "by_status": by_status,
        "by_domain": by_domain,
        "by_answer_type": by_answer_type,
        "disclosure": DISCLOSURE,
    }


def _matches(query: str, item: dict[str, Any]) -> bool:
    tokens = _tokens(query)
    if not tokens:
        return False
    haystack = " ".join(str(value) for value in item.values()).lower()
    return all(token in haystack for token in tokens)


def lookup(query, limit=10) -> dict[str, Any]:
    text = str(query or "").strip()
    if not text:
        raise ValueError("query is required")
    size = max(1, min(50, int(limit)))
    rows = ledger()
    found = [item for item in rows if _matches(text, item)]
    if not found:
        found = [item for item in rows if any(token in str(item).lower() for token in _tokens(text))]
    return {
        "ok": True,
        "version": VERSION,
        "query": text,
        "total": len(found),
        "entries": found[:size],
        "disclosure": DISCLOSURE,
    }


def scan(limit=20) -> dict[str, Any]:
    size = max(1, min(100, int(limit)))
    rows = ledger()
    return {
        "ok": True,
        "version": VERSION,
        "total": len(rows),
        "entries": rows[:size],
        "disclosure": DISCLOSURE,
    }


def _providers_for(domain: str) -> list[str]:
    text = str(domain or "").lower()
    names = ["crossref"]
    if any(word in text for word in ("medicine", "health", "biology", "bacteria", "anatomy", "science frontier")):
        names.append("pubmed")
    if any(word in text for word in ("mathematics", "physics", "chemistry", "technology", "engineering", "polymath")):
        names.append("arxiv")
    names.append("wikipedia")
    return names


def live_search(query, limit=5, per_entry=2, providers=None, timeout=live.DEFAULT_TIMEOUT, verify=False) -> dict[str, Any]:
    data = lookup(query, limit=limit)
    for item in data["entries"]:
        try:
            selected = providers or _providers_for(item["domain"])
            result = live.search(item["question"], limit=per_entry, providers=selected, timeout=timeout, verify=verify)
            item["evidence"] = result["results"]
            item["evidence_errors"] = result["errors"]
        except Exception as exc:
            item["evidence"] = []
            item["evidence_errors"] = [{"provider": "live", "error": "%s: %s" % (type(exc).__name__, exc)}]
    data["disclosure"] = DISCLOSURE + " " + live.DISCLOSURE + " " + doi.DISCLOSURE
    return data


def _year(value) -> int | None:
    match = re.search(r"\d{4}", str(value or ""))
    return int(match.group()) if match else None


def new_evidence(query, limit=3, per_entry=2, since_years=2, providers=None, timeout=live.DEFAULT_TIMEOUT, verify=False) -> dict[str, Any]:
    data = lookup(query, limit=max(1, min(10, int(limit))))
    current = datetime.now(timezone.utc).year
    cutoff = current - max(1, min(20, int(since_years)))
    for item in data["entries"]:
        try:
            selected = providers or _providers_for(item["domain"])
            result = live.search(item["question"], limit=max(per_entry * 3, per_entry), providers=selected, timeout=timeout, verify=verify, sort="recent")
            recent = []
            for evidence in result["results"]:
                year = _year(evidence.get("year"))
                if year is not None and cutoff <= year <= current + 1:
                    recent.append(evidence)
            item["new_evidence"] = recent[:per_entry]
            item["new_evidence_errors"] = result["errors"]
        except Exception as exc:
            item["new_evidence"] = []
            item["new_evidence_errors"] = [{"provider": "live", "error": "%s: %s" % (type(exc).__name__, exc)}]
        item["new_evidence_cutoff"] = cutoff
    data["mode"] = "new-evidence"
    data["cutoff"] = cutoff
    data["disclosure"] = (
        DISCLOSURE + " " + live.DISCLOSURE + " " + doi.DISCLOSURE
        + " New evidence means a recent publication, not a validated answer."
    )
    return data


def context(query, limit=2) -> str:
    text = str(query or "").strip()
    if not text:
        return ""
    data = lookup(text, limit=limit)
    if not data["entries"]:
        return ""
    lines = [
        "[OPEN QUESTION LEDGER]",
        "These are unanswered or contested. Use them as research questions, not as answers.",
    ]
    for item in data["entries"]:
        lines.append("- %s (%s, %s): %s" % (item["question"], item["domain"], item["status"], item["answer_type"]))
        lines.append("  known: %s" % item["known"])
        lines.append("  next: %s" % item["next"])
        lines.append("  boundary: %s" % item["boundary"])
        for link in item.get("links", [])[:2]:
            lines.append("  source: %s (%s) %s" % (link["label"], link["kind"], link["url"]))
    lines.append("Boundary: " + DISCLOSURE)
    return "\n".join(lines)


def text(data: dict[str, Any]) -> str:
    lines = [
        "VOIDAI OPEN QUESTION LEDGER",
        "- query: %s" % data.get("query", "scan"),
        "- total: %d" % data["total"],
    ]
    if data.get("entries"):
        lines.append("")
        lines.append("Ranked open questions:")
        for index, item in enumerate(data["entries"], 1):
            lines.append("%d. [%s] %s" % (index, item["domain"], item["question"]))
            lines.append("   status: %s | type: %s | impact: %s | tractability: %s" % (
                item["status"], item["answer_type"], item["impact"], item["tractability"],
            ))
            lines.append("   known: %s" % item["known"])
            lines.append("   next: %s" % item["next"])
            lines.append("   what would count: %s" % item["answer_test"])
            lines.append("   boundary: %s" % item["boundary"])
            for link in item.get("links", []):
                lines.append("   source: %s (%s) %s" % (link["label"], link["kind"], link["url"]))
            for evidence in item.get("evidence", []):
                lines.append("   live: [%s] %s (%s)" % (
                    evidence["provider"], evidence["title"], evidence.get("year") or "n/a",
                ))
                if evidence.get("url"):
                    lines.append("         %s" % evidence["url"])
                verification = evidence.get("verification")
                if verification:
                    oa = verification["open_access"]
                    lines.append("         DOI status: %s | open access: %s (%s)" % (
                        verification["retraction"]["status"], "yes" if oa["is_oa"] else "no", oa.get("status") or "unknown",
                    ))
                    if oa.get("url"):
                        lines.append("         OA: %s" % oa["url"])
            for error in item.get("evidence_errors", []):
                lines.append("   live error: %s (%s)" % (error["provider"], error["error"]))
            if "new_evidence" in item:
                lines.append("   new evidence since %d (leads, not answers):" % item["new_evidence_cutoff"])
                for evidence in item["new_evidence"]:
                    lines.append("   - [%s] %s (%s)" % (
                        evidence["provider"], evidence["title"], evidence.get("year") or "n/a",
                    ))
                    if evidence.get("url"):
                        lines.append("     %s" % evidence["url"])
                    verification = evidence.get("verification")
                    if verification:
                        oa = verification["open_access"]
                        lines.append("     DOI status: %s | open access: %s (%s)" % (
                            verification["retraction"]["status"], "yes" if oa["is_oa"] else "no", oa.get("status") or "unknown",
                        ))
                        if oa.get("url"):
                            lines.append("     OA: %s" % oa["url"])
                if not item["new_evidence"]:
                    lines.append("   - none found in the cutoff window")
                for error in item.get("new_evidence_errors", []):
                    lines.append("   new evidence error: %s (%s)" % (error["provider"], error["error"]))
    lines.append("")
    lines.append(data.get("disclosure", DISCLOSURE))
    return "\n".join(lines)
