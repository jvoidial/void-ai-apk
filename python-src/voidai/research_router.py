"""Bounded research routing for any benign topic and any PHB mode.

The router does not answer questions and does not unlock hidden data. It maps a
question to public indexes, an evidence standard, a recommended mode, and the
claim boundary that must stay attached.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any

from . import answers, atlas, discovery, live, phb, unanswered

VERSION = "0.2.0"

ANSWER_CONTRACT = {
    "always_respond": True,
    "known": "Answer directly.",
    "unknown": "State what is known, what is not, and the best next check.",
    "ambiguous": "Restate the strongest interpretation and answer that.",
    "unsafe": "Refuse only the unsafe part and offer a safe adjacent answer.",
    "never": "No omniscience, no certainty, no hidden unlock.",
}

DISCLOSURE = (
    "Bounded research router. It maps a question to public indexes, an "
    "evidence standard, a mode plan, and claim boundaries. It does not unlock "
    "hidden information, prove an open problem, provide medical or legal "
    "certainty, or replace reading the primary record."
)

PROVIDER_NOTES = {
    "crossref": "DOI metadata, citation records, retractions, and publisher links.",
    "pubmed": "Biomedical and life-science literature, including clinical trials.",
    "arxiv": "Preprints in mathematics, physics, computing, and engineering; not peer reviewed.",
    "wikipedia": "Orientation and terminology only; not primary evidence.",
}

ANSWER_ROUTES = {
    "measurement or experiment": {
        "evidence": "A reproducible measurement, controlled trial, or observational dataset.",
    },
    "exploration": {
        "evidence": "New observations, survey data, or a tested mechanism that narrows the search space.",
    },
    "proof": {
        "evidence": "A complete formal proof or a verified counterexample, checked by the relevant field.",
    },
    "philosophical clarification": {
        "evidence": "A clearer distinction, a valid argument, or a conceptual result; not an empirical measurement.",
    },
    "historical reconstruction": {
        "evidence": "Primary sources, provenance, and independent dating or textual confirmation.",
    },
    "forecast": {
        "evidence": "A dated, falsifiable forecast with indicators, scenarios, and a resolution rule.",
    },
}

MODE_USE = {
    "fast": "Direct answer with no preamble.",
    "deep": "Reason carefully, separate known from inferred, and verify.",
    "research": "Synthesize sources, cite them, and flag conflicts.",
    "companion": "Warm, attentive discussion without pretending to certainty.",
    "coder": "Runnable code, minimal diffs, and explicit limits.",
    "ultra": "Shortest correct answer.",
    "mini": "Smallest useful summary.",
    "github": "Repository-aware files, paths, and reviewable patches.",
    "predict": "Falsifiable forecast with horizons, indicators, falsifiers, and confidence.",
    "protein": "Benign protein work only; no pathogen, toxin, or weaponization.",
    "builder": "Bounded simulation or buildable artifact with explicit budgets.",
}

_MEDICAL = (
    "medicine", "health", "biology", "bacteria", "anatomy", "neuroscience",
    "genetics", "psychology", "science frontier",
)
_PHYSICAL = (
    "mathematics", "physics", "chemistry", "technology", "engineering",
    "polymath", "computer science", "artificial intelligence", "astronomy",
    "earth science", "climate", "energy", "science frontier",
)

TOPIC_RULES = (
    (
        "prediction",
        ("predict", "prediction", "forecast", "forecasting", "future", "odds",
         "probability", "by 2030", "by 2040", "by 2050", "will happen"),
        {
            "domain": "prediction",
            "treatment": "Falsifiable structured forecast, not certainty or precognition.",
            "answer_type": "forecast",
            "evidence": "A dated forecast resolved against a measurable outcome, with calibration.",
            "next": "Name the horizon, base rate, leading indicators, scenarios, falsifiers, and resolution rule.",
            "boundary": "No certainty, no exact future dates, no invented citations, no claim of precognition.",
            "providers": ["crossref", "arxiv", "wikipedia"],
            "primary_mode": "predict",
        },
    ),
    (
        "magic",
        ("magic", "magick", "occult", "ritual", "spell", "jinn", "portal",
         "alchemy", "hermetic", "tarot", "astrology", "sigil", "vortex",
         "god code", "godcode", "temple key"),
        {
            "domain": "magic and folklore",
            "treatment": "Historical, folkloric, or symbolic unless independent evidence exists.",
            "answer_type": "historical reconstruction",
            "evidence": "Primary texts, provenance, and cultural context; not a working spell or portal.",
            "next": "Compare the claim with its historical record, symbolic use, and any testable physical mechanism.",
            "boundary": "No real spell, portal, jinn, consciousness unlock, or supernatural mechanism is claimed.",
            "providers": ["crossref", "wikipedia"],
            "primary_mode": "research",
        },
    ),
    (
        "mathematics",
        ("math", "maths", "mathematics", "prime", "primes", "proof", "proofs",
         "theorem", "theorems", "conjecture", "conjectures", "geometry",
         "topology", "algebra", "number theory", "collatz", "riemann",
         "p versus np"),
        {
            "domain": "mathematics",
            "treatment": "Formal claim. A conjecture is not a theorem until proved.",
            "answer_type": "proof",
            "evidence": "A complete proof, a verified counterexample, or a formal computation with a proof certificate.",
            "next": "State the claim precisely, list known partial results, and name the proof obligation.",
            "boundary": "No proof is claimed. Computation and numerical evidence are not proof.",
            "providers": ["crossref", "arxiv", "wikipedia"],
            "primary_mode": "deep",
        },
    ),
    (
        "science",
        ("science", "physics", "chemistry", "biology", "medicine", "health",
         "quantum", "energy", "fusion", "climate", "astronomy", "cosmology",
         "bacteria", "gene", "protein", "neuroscience", "anatomy"),
        {
            "domain": "science",
            "treatment": "Empirical claim. Separate measurement, model, and speculation.",
            "answer_type": "measurement or experiment",
            "evidence": "A reproducible measurement, controlled trial, or observational dataset.",
            "next": "Identify the best current dataset, the effect size, the uncertainty, and the decisive test.",
            "boundary": "No diagnosis, prescription, cure claim, or settled answer without evidence.",
            "providers": ["crossref", "pubmed", "arxiv", "wikipedia"],
            "primary_mode": "research",
        },
    ),
    (
        "technology",
        ("technology", "ai", "computer", "code", "software", "engineering",
         "robot", "builder", "simulation", "sim", "app", "api"),
        {
            "domain": "technology",
            "treatment": "Engineering claim. Separate design, benchmark, and deployed behavior.",
            "answer_type": "exploration",
            "evidence": "A reproducible build, benchmark, or deployment result with limits.",
            "next": "Define the artifact, inputs, budget, failure modes, and acceptance test.",
            "boundary": "No capability claim without a test; no unsafe or weaponized build.",
            "providers": ["crossref", "arxiv", "wikipedia"],
            "primary_mode": "builder",
        },
    ),
    (
        "history",
        ("history", "historical", "ancient", "manuscript", "book", "text",
         "archive", "civilization", "empire"),
        {
            "domain": "history",
            "treatment": "Historical reconstruction. Interpretations can remain contested.",
            "answer_type": "historical reconstruction",
            "evidence": "Primary sources, provenance, independent dating, and scholarly consensus where it exists.",
            "next": "Find the primary record, check provenance, and compare independent interpretations.",
            "boundary": "Contested history stays contested. No hidden code or secret unlock is claimed.",
            "providers": ["crossref", "wikipedia"],
            "primary_mode": "research",
        },
    ),
    (
        "philosophy",
        ("philosophy", "meaning", "consciousness", "free will", "ethics",
         "truth", "beauty", "mortality", "identity", "suffering"),
        {
            "domain": "philosophy",
            "treatment": "Conceptual inquiry. Distinguish argument from empirical measurement.",
            "answer_type": "philosophical clarification",
            "evidence": "A clearer distinction, a valid argument, or a conceptual result; not a lab measurement.",
            "next": "State the question precisely, compare the strongest positions, and name the crux.",
            "boundary": "No empirical answer or proof of consciousness is claimed.",
            "providers": ["crossref", "wikipedia"],
            "primary_mode": "deep",
        },
    ),
)

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "could", "do",
    "does", "for", "from", "how", "i", "if", "in", "is", "it", "of", "on",
    "or", "should", "that", "the", "this", "to", "was", "what", "when",
    "where", "which", "who", "why", "will", "with", "would", "you", "your",
}

GENERAL_TOPIC = {
    "domain": "general",
    "treatment": "Benign open inquiry. Separate fact, inference, forecast, and metaphor.",
    "answer_type": "exploration",
    "evidence": "Depends on the claim: measurement for empirical claims, proof for formal claims, primary sources for historical claims.",
    "next": "Classify the claim, choose the right evidence standard, and search the matching index.",
    "boundary": "No hidden unlock, omniscience, or unverified certainty.",
    "providers": ["crossref", "wikipedia"],
    "primary_mode": "research",
}


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", str(text or "").lower()))


def _content_tokens(text: str) -> set[str]:
    return {token for token in _tokens(text) if token not in _STOPWORDS and len(token) > 1}


def _relevant(query: str, entry: dict[str, Any]) -> bool:
    wanted = _content_tokens(query)
    if not wanted:
        return False
    keys = ("question", "known", "next")
    if len(wanted) == 1:
        keys = keys + ("domain",)
    haystack = " ".join(str(entry.get(key) or "") for key in keys)
    overlap = wanted & _content_tokens(haystack)
    if not overlap:
        return False
    if len(wanted) >= 3:
        return len(overlap) >= 2
    return True


def _hits(text: str, tokens: set[str], keywords) -> list[str]:
    found = []
    for keyword in keywords:
        if " " in keyword:
            if keyword in text:
                found.append(keyword)
        elif keyword in tokens:
            found.append(keyword)
    return found


def classify_topic(query: str) -> dict[str, Any]:
    """Classify any benign query into one or more topic routes."""
    text = str(query or "").lower()
    tokens = _tokens(text)
    matched = []
    for name, keywords, meta in TOPIC_RULES:
        hits = _hits(text, tokens, keywords)
        if hits:
            matched.append({"topic": name, "keywords": hits, **meta})
    if not matched:
        matched = [{"topic": "general", "keywords": [], **GENERAL_TOPIC}]

    providers = []
    modes = []
    for item in matched:
        for provider in item["providers"]:
            if provider not in providers:
                providers.append(provider)
        for mode in (item["primary_mode"], "research", "deep"):
            if mode not in modes:
                modes.append(mode)

    primary = matched[0]
    return {
        "topics": [item["topic"] for item in matched],
        "primary": primary["topic"],
        "domain": primary["domain"],
        "treatment": primary["treatment"],
        "answer_type": primary["answer_type"],
        "evidence": primary["evidence"],
        "next": primary["next"],
        "boundary": primary["boundary"],
        "boundaries": [item["boundary"] for item in matched],
        "providers": providers,
        "primary_mode": primary["primary_mode"],
        "recommended_modes": modes,
        "matched_keywords": [hit for item in matched for hit in item["keywords"]],
    }


def mode_plan(query: str, topic: dict[str, Any] | None = None, mode: str | None = None) -> dict[str, Any]:
    """Return a plan for every mode, with one primary mode."""
    topic = topic or classify_topic(query)
    requested = phb.normalize_mode(mode) if mode else topic["primary_mode"]
    plan = []
    for name in phb.MODES:
        plan.append({
            "mode": name,
            "role": "primary" if name == requested else "supporting",
            "use": MODE_USE.get(name, phb.MODES[name]),
        })
    return {"requested": mode, "primary": requested, "all": plan}


def providers_for(domain: str) -> list[str]:
    """Return the public live indexes that fit a catalog domain."""
    text = str(domain or "").lower()
    names = ["crossref"]
    if any(word in text for word in _MEDICAL):
        names.append("pubmed")
    if any(word in text for word in _PHYSICAL):
        names.append("arxiv")
    names.append("wikipedia")
    return names


def _provider_plan(providers: list[str]) -> list[dict[str, str]]:
    return [{"provider": name, "why": PROVIDER_NOTES[name]} for name in providers]


def route_entry(entry: dict[str, Any], topic: dict[str, Any] | None = None) -> dict[str, Any]:
    """Attach a bounded search route to one ledger or topic entry."""
    topic = topic or classify_topic(entry.get("question", ""))
    providers = providers_for(entry.get("domain", ""))
    if providers == ["crossref", "wikipedia"] and topic.get("providers"):
        providers = topic["providers"]
    answer_type = entry.get("answer_type", "")
    answer_route = ANSWER_ROUTES.get(answer_type, {})
    return {
        "id": entry.get("id"),
        "question": entry.get("question"),
        "domain": entry.get("domain"),
        "status": entry.get("status"),
        "answer_type": answer_type,
        "tractability": entry.get("tractability"),
        "impact": entry.get("impact"),
        "topic": topic.get("primary"),
        "topics": topic.get("topics", []),
        "mode": topic.get("primary_mode"),
        "treatment": topic.get("treatment"),
        "providers": providers,
        "provider_plan": _provider_plan(providers),
        "evidence_standard": entry.get("answer_test"),
        "evidence_class": answer_route.get("evidence") or topic.get("evidence"),
        "source_links": entry.get("links", []),
        "next": entry.get("next") or topic.get("next"),
        "boundary": entry.get("boundary") or topic.get("boundary"),
        "researchable": True,
        "unlock": False,
        "unlock_note": (
            "No hidden unlock. This route finds leads and tests; it does not "
            "settle the question."
        ),
    }


def _synthetic_entry(query: str, topic: dict[str, Any]) -> dict[str, Any]:
    digest = hashlib.sha1(str(query).encode("utf-8"), usedforsecurity=False).hexdigest()[:10]
    return {
        "id": "topic-" + digest,
        "source": "research-router",
        "sources": ["research-router"],
        "domain": topic["domain"],
        "question": query,
        "status": "unrouted",
        "known": "No matching ledger entry; this is a new topic route.",
        "next": topic["next"],
        "answer_test": topic["evidence"],
        "boundary": topic["boundary"],
        "links": [],
        "tractability": "unknown",
        "impact": "unknown",
        "answer_type": topic["answer_type"],
        "score": 0,
    }


def local_matches(query: str, limit: int = 3) -> dict[str, Any]:
    """Return bounded hits from the local catalogs, not just live indexes."""
    result: dict[str, Any] = {}
    for name, func in (
        ("atlas", lambda: atlas.lookup(query, limit=limit)),
        ("answers", lambda: answers.answer_map(query, limit=limit)),
        ("discovery", lambda: discovery.search(query, limit=limit)),
    ):
        try:
            result[name] = func()
        except Exception as exc:
            result[name] = {"error": "%s: %s" % (type(exc).__name__, exc)}
    return result


def _local_counts(local: dict[str, Any]) -> dict[str, int]:
    counts = {}
    for name, value in local.items():
        if isinstance(value, list):
            counts[name] = len(value)
        elif isinstance(value, dict) and isinstance(value.get("results"), list):
            counts[name] = len(value["results"])
        elif isinstance(value, dict) and isinstance(value.get("domains"), list):
            counts[name] = len(value["domains"])
    return counts


def _coverage(entries: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for entry in entries:
        for provider in entry["route"]["providers"]:
            counts[provider] = counts.get(provider, 0) + 1
    return counts


def route(query: str = "", limit: int = 5, mode: str | None = None) -> dict[str, Any]:
    """Return a bounded route for a ledger question or any benign topic."""
    text = str(query or "").strip()
    if not text or text.lower() in ("audit", "coverage", "all"):
        return audit()

    topic = classify_topic(text)
    data = unanswered.lookup(text, limit=limit)
    data["entries"] = [entry for entry in data["entries"] if _relevant(text, entry)]
    for entry in data["entries"]:
        entry["route"] = route_entry(entry)
    if not data["entries"]:
        entry = _synthetic_entry(text, topic)
        entry["route"] = route_entry(entry, topic=topic)
        entry["route"]["providers"] = topic["providers"]
        entry["route"]["provider_plan"] = _provider_plan(topic["providers"])
        data["entries"] = [entry]
        data["total"] = 1
        data["matched"] = "topic"
    else:
        data["total"] = len(data["entries"])
        data["matched"] = "ledger"

    data["mode"] = "research-route"
    data["router_version"] = VERSION
    data["topic"] = topic
    data["mode_plan"] = mode_plan(text, topic, mode)
    data["primary_mode"] = data["mode_plan"]["primary"]
    data["provider_coverage"] = _coverage(data["entries"])
    data["local_matches"] = local_matches(text, limit=min(5, max(1, limit)))
    if data["primary_mode"] == "predict" or "prediction" in topic["topics"]:
        from . import predict as forecast

        try:
            data["forecast_template"] = forecast.template(text)
        except ValueError:
            data["forecast_template"] = None
    data["unlock"] = False
    data["answer_contract"] = ANSWER_CONTRACT
    data["disclosure"] = unanswered.DISCLOSURE + " " + DISCLOSURE
    return data


def live_route(
    query: str,
    limit: int = 5,
    per_entry: int = 2,
    providers=None,
    timeout: int = live.DEFAULT_TIMEOUT,
    verify: bool = False,
    mode: str | None = None,
) -> dict[str, Any]:
    """Route any benign topic and attach live evidence from public indexes."""
    data = route(query, limit=max(1, min(10, int(limit))), mode=mode)
    for entry in data["entries"]:
        selected = providers or entry["route"]["providers"]
        try:
            result = live.search(
                entry["question"],
                limit=per_entry,
                providers=selected,
                timeout=timeout,
                verify=verify,
            )
            entry["evidence"] = result["results"]
            entry["evidence_errors"] = result["errors"]
        except Exception as exc:
            entry["evidence"] = []
            entry["evidence_errors"] = [
                {"provider": "live", "error": "%s: %s" % (type(exc).__name__, exc)}
            ]
    data["mode"] = "live-research-route"
    data["disclosure"] = (
        unanswered.DISCLOSURE + " " + live.DISCLOSURE + " " + DISCLOSURE
    )
    return data


def audit() -> dict[str, Any]:
    """Summarize where the full unanswered ledger can be researched."""
    rows = unanswered.ledger()
    by_provider: dict[str, int] = {}
    by_domain: dict[str, int] = {}
    by_answer_type: dict[str, int] = {}
    by_status: dict[str, int] = {}
    by_route: dict[str, int] = {}
    by_topic: dict[str, int] = {}
    high_tractability = 0
    high_impact = 0
    high_both = 0
    no_specific_index = 0

    for entry in rows:
        topic = classify_topic(entry.get("question", ""))
        route = route_entry(entry, topic=topic)
        providers = route["providers"]
        for provider in providers:
            by_provider[provider] = by_provider.get(provider, 0) + 1
        domain = str(entry.get("domain") or "")
        by_domain[domain] = by_domain.get(domain, 0) + 1
        answer_type = str(entry.get("answer_type") or "")
        by_answer_type[answer_type] = by_answer_type.get(answer_type, 0) + 1
        status = str(entry.get("status") or "")
        by_status[status] = by_status.get(status, 0) + 1
        by_topic[topic["primary"]] = by_topic.get(topic["primary"], 0) + 1
        key = "+".join(providers)
        by_route[key] = by_route.get(key, 0) + 1
        if entry.get("tractability") == "high":
            high_tractability += 1
        if entry.get("impact") == "high":
            high_impact += 1
        if entry.get("tractability") == "high" and entry.get("impact") == "high":
            high_both += 1
        if providers == ["crossref", "wikipedia"]:
            no_specific_index += 1

    return {
        "ok": True,
        "version": VERSION,
        "total": len(rows),
        "researchable": len(rows),
        "unlockable": 0,
        "high_tractability": high_tractability,
        "high_impact": high_impact,
        "high_tractability_and_impact": high_both,
        "no_specific_index": no_specific_index,
        "by_provider": by_provider,
        "by_domain": by_domain,
        "by_answer_type": by_answer_type,
        "by_status": by_status,
        "by_topic": by_topic,
        "by_route": by_route,
        "all_modes": list(phb.MODES),
        "disclosure": DISCLOSURE,
    }


def text(data: dict[str, Any]) -> str:
    lines = ["VOIDAI RESEARCH ROUTER %s" % data.get("router_version", VERSION)]
    if "by_provider" in data:
        lines.extend([
            "- total questions: %d" % data["total"],
            "- researchable: %d" % data["researchable"],
            "- unlockable: %d" % data["unlockable"],
            "- high tractability: %d" % data["high_tractability"],
            "- high impact: %d" % data["high_impact"],
            "- high tractability and impact: %d" % data["high_tractability_and_impact"],
            "- routes without a domain-specific index: %d" % data["no_specific_index"],
            "",
            "Provider coverage:",
        ])
        for provider, count in sorted(data["by_provider"].items()):
            lines.append("- %s: %d" % (provider, count))
        lines.append("")
        lines.append("Topic coverage:")
        for topic, count in sorted(data["by_topic"].items()):
            lines.append("- %s: %d" % (topic, count))
        lines.append("")
        lines.append("Route coverage:")
        for route, count in sorted(data["by_route"].items()):
            lines.append("- %s: %d" % (route, count))
    else:
        topic = data.get("topic") or {}
        plan = data.get("mode_plan") or {}
        lines.append("- query: %s" % data.get("query", ""))
        lines.append("- topic: %s" % ", ".join(topic.get("topics", [])))
        lines.append("- treatment: %s" % topic.get("treatment", "n/a"))
        lines.append("- primary mode: %s" % data.get("primary_mode", "research"))
        lines.append("- modes: %s" % ", ".join(item["mode"] for item in plan.get("all", [])))
        lines.append("- matches: %d (%s)" % (data.get("total", 0), data.get("matched", "ledger")))
        counts = _local_counts(data.get("local_matches") or {})
        if counts:
            lines.append("- local catalog hits: %s" % ", ".join(
                "%s=%d" % (name, count) for name, count in sorted(counts.items())
            ))
        lines.append("- answer contract: always respond; unknown -> known + not known + next check")
        template = data.get("forecast_template")
        if template:
            lines.append("- forecast template: horizon %s; %s" % (
                template.get("horizon"),
                ", ".join("%s %.0f%%" % (item["name"], 100 * item["probability"]) for item in template.get("scenarios", [])),
            ))
            lines.append("  note: template only; name the indicators, falsifiers, and resolution rule")
        for entry in data.get("entries", []):
            route = entry.get("route") or {}
            lines.append("")
            lines.append("- %s" % entry.get("question"))
            lines.append("  domain: %s | status: %s | answer type: %s" % (
                entry.get("domain"), entry.get("status"), entry.get("answer_type"),
            ))
            lines.append("  topic: %s | mode: %s" % (route.get("topic"), route.get("mode")))
            lines.append("  providers: %s" % ", ".join(route.get("providers", [])))
            lines.append("  evidence: %s" % (route.get("evidence_class") or route.get("evidence_standard") or "n/a"))
            lines.append("  next: %s" % (entry.get("next") or "n/a"))
            lines.append("  boundary: %s" % (entry.get("boundary") or "n/a"))
            lines.append("  unlock: no; route finds leads and tests only")
            for evidence in entry.get("evidence", []):
                lines.append("  live: [%s] %s (%s)" % (
                    evidence.get("provider"), evidence.get("title"), evidence.get("year") or "n/a",
                ))
                if evidence.get("url"):
                    lines.append("        %s" % evidence["url"])
            for error in entry.get("evidence_errors", []):
                lines.append("  live error: %s (%s)" % (error["provider"], error["error"]))
    lines.append("")
    lines.append(data.get("disclosure", DISCLOSURE))
    return "\n".join(lines)
