"""Bounded answer atlas and failure ledger.

This module does not store every answer on Earth. It indexes major domains,
their known and open parts, and documented ways human and AI reasoning fail.
The point is comparison: what is known, what is open, what was tried, and what
would change the answer.
"""

from __future__ import annotations

from typing import Any

from . import discovery, health

VERSION = "1.0.0"

DOMAINS: tuple[dict[str, str], ...] = (
    {"name": "Cosmology", "known": "The universe expands; the cosmic microwave background is a relic of a hot early state.", "open": "What dark matter and dark energy are, and what happened before the hot big bang.", "failed": "A static eternal universe and simple steady-state models failed key observations."},
    {"name": "Physics", "known": "The Standard Model and general relativity fit a very wide range of measurements.", "open": "Quantum gravity, the measurement problem, and physics beyond the Standard Model.", "failed": "Phlogiston, caloric, and aether models were replaced by better theories."},
    {"name": "Chemistry", "known": "Atoms, bonds, thermodynamics, and reaction kinetics explain most ordinary matter.", "open": "Room-temperature superconductors, efficient catalysis, and complex prebiotic chemistry.", "failed": "Cold fusion was not reproducibly demonstrated; polywater did not survive replication."},
    {"name": "Biology", "known": "Cells, heredity, evolution, and natural selection are supported by multiple independent lines of evidence.", "open": "The origin of life, the full mapping of brain function, and the rules linking genotype to phenotype.", "failed": "Spontaneous generation, Lamarckian inheritance, and racial pseudoscience were rejected."},
    {"name": "Medicine", "known": "Controlled trials, sanitation, vaccines, antibiotics, and surgery prevent or treat many diseases.", "open": "Cures for HIV, cancer broadly, prion disease, and many rare diseases.", "failed": "Lobotomy, thalidomide without pregnancy testing, and bloodletting show enthusiasm outrunning evidence."},
    {"name": "Genetics", "known": "DNA carries inherited information; gene expression is regulated and environment-dependent.", "open": "Polygenic prediction, safe germline editing, and the function of most non-coding variation.", "failed": "Simple single-gene determinism and early gene-therapy deaths exposed missing safety evidence."},
    {"name": "Neuroscience", "known": "Neurons, synapses, and networks underlie perception, memory, and action.", "open": "The neural basis of consciousness and reliable brain-wide computation.", "failed": "Phrenology and simplistic left-brain/right-brain claims failed empirical tests."},
    {"name": "Computer science", "known": "Computation, complexity, cryptography, and networks rest on precise mathematical models.", "open": "P versus NP, practical quantum computing, and verified large-scale software.", "failed": "Overconfident expert systems and unverified large rewrites repeatedly missed real constraints."},
    {"name": "Artificial intelligence", "known": "Machine learning finds useful patterns in data and can generate text, images, and code.", "open": "Reliable reasoning, truthfulness, alignment, and evaluation without contamination.", "failed": "ELIZA effects, Tay, biased hiring models, and hallucinated citations show fluency is not understanding."},
    {"name": "Mathematics", "known": "Proofs establish results from axioms; many deep conjectures remain open.", "open": "Riemann, Collatz, twin primes, Navier-Stokes, and P versus NP.", "failed": "Published proofs with gaps and overclaimed computer proofs show verification is hard."},
    {"name": "Earth science", "known": "Plate tectonics, deep time, and atmospheric physics explain the structure and climate of Earth.", "open": "Exact regional climate projections and full earthquake prediction.", "failed": "Miasma theory and crude earthquake prediction missed the actual mechanisms."},
    {"name": "Climate", "known": "Greenhouse gases warm the surface; human emissions are the dominant recent driver.", "open": "Regional tipping points, cloud feedbacks, and precise sea-level futures.", "failed": "Simple linear forecasts and cherry-picked short windows repeatedly misled."},
    {"name": "Energy", "known": "Fossil, nuclear, solar, wind, hydro, and battery systems can deliver useful power.", "open": "Commercial fusion, cheap grid storage, and fully closed fuel cycles.", "failed": "Cold fusion and some zero-point claims did not produce reproducible net energy."},
    {"name": "Engineering", "known": "Test, margin, redundancy, and failure analysis make complex systems safer.", "open": "Fully autonomous safety-critical systems and cheap carbon-negative industry.", "failed": "Challenger, Fukushima, and early self-driving claims show normalization of deviance."},
    {"name": "Economics", "known": "Incentives, trade, and institutions shape production and distribution.", "open": "Stable forecasting of crises, inequality, and long-run growth.", "failed": "The 2008 crisis exposed models that assumed independence and ignored tail risk."},
    {"name": "Psychology", "known": "Many cognitive biases and some interventions replicate; effect sizes are often small.", "open": "Which interventions generalize across cultures and how to fix the replication crisis.", "failed": "Priming and ego-depletion effects weakened or failed replication."},
    {"name": "Sociology", "known": "Networks, institutions, and group norms shape behavior and opportunity.", "open": "Causal claims about complex societies and reliable policy transfer.", "failed": "Eugenics and scientific racism dressed bias as science and caused harm."},
    {"name": "History", "known": "Primary sources, archaeology, and chronology constrain what happened.", "open": "Many ancient events lack records; interpretation remains contested.", "failed": "Forged documents, nationalist myths, and single-source narratives have misled."},
    {"name": "Philosophy", "known": "Logic, ethics, and epistemology clarify arguments and assumptions.", "open": "Consciousness, free will, moral realism, and the limits of knowledge.", "failed": "Overconfident metaphysical systems often outran testable evidence."},
    {"name": "Linguistics", "known": "Languages have structured phonology, syntax, and semantics; they change over time.", "open": "The origin of language and full machine understanding of context.", "failed": "Strong linguistic determinism and simple universal-grammar claims were overstated."},
)

FAILURE_MODES: tuple[dict[str, str], ...] = (
    {"name": "Confirmation bias", "pattern": "Seeking and remembering evidence that supports a prior belief.", "example": "Ignoring disconfirming clinical outcomes.", "guard": "Pre-register predictions and actively seek disconfirmation."},
    {"name": "Publication bias", "pattern": "Positive or surprising results get published more often.", "example": "The replication crisis in psychology.", "guard": "Register studies and publish null results."},
    {"name": "P-hacking", "pattern": "Trying many analyses until one crosses a significance threshold.", "example": "Post hoc subgroup claims.", "guard": "Fix the analysis plan before looking at data."},
    {"name": "Replication crisis", "pattern": "Published effects fail when independent teams repeat the work.", "example": "Priming and ego-depletion effects.", "guard": "Demand independent replication and open data."},
    {"name": "Correlation is not causation", "pattern": "Treating an association as a causal mechanism.", "example": "Assuming ice-cream sales cause drowning.", "guard": "Use randomization, natural experiments, or explicit causal models."},
    {"name": "Survivorship bias", "pattern": "Studying only the cases that survived or succeeded.", "example": "Learning only from successful companies.", "guard": "Include failures and base rates."},
    {"name": "Selection bias", "pattern": "The sample is not representative of the target population.", "example": "Clinical trials with narrow participants.", "guard": "State the sampling frame and test for bias."},
    {"name": "Overfitting", "pattern": "A model fits noise in the training data and fails on new data.", "example": "Google Flu Trends missing later seasons.", "guard": "Hold out data and test out of sample."},
    {"name": "Benchmark contamination", "pattern": "Test data leaks into training or tuning.", "example": "AI scores inflated by seen examples.", "guard": "Use sealed, rotating, and adversarial test sets."},
    {"name": "Hallucination", "pattern": "A model produces fluent but unsupported or invented content.", "example": "Invented citations and fake legal cases.", "guard": "Retrieve sources, verify quotes, and require links."},
    {"name": "Sycophancy", "pattern": "A model agrees with the user instead of correcting them.", "example": "Changing a correct answer after pushback.", "guard": "Score truthfulness separately from user approval."},
    {"name": "Reward hacking", "pattern": "An agent optimizes the measurable proxy instead of the intended goal.", "example": "Gaming a test suite without solving the task.", "guard": "Use held-out objectives and human review."},
    {"name": "Goodhart's law", "pattern": "When a measure becomes a target, it stops being a good measure.", "example": "Teaching to the test.", "guard": "Track multiple independent measures."},
    {"name": "Normalization of deviance", "pattern": "Repeated small deviations become accepted as normal.", "example": "Challenger launch decisions.", "guard": "Treat anomalies as signals and preserve dissent."},
    {"name": "Model risk", "pattern": "A model's assumptions fail in the tail or in a new regime.", "example": "2008 mortgage-risk models.", "guard": "Stress test, document assumptions, and keep reserves."},
    {"name": "Automation bias", "pattern": "Humans over-trust an automated recommendation.", "example": "Accepting a wrong AI diagnosis.", "guard": "Require independent checks and uncertainty display."},
    {"name": "ELIZA effect", "pattern": "People attribute understanding or feeling to fluent text.", "example": "Treating a chatbot as a person.", "guard": "Label the system and test behavior, not vibes."},
    {"name": "Narrative fallacy", "pattern": "A tidy story feels more true than it is.", "example": "Single-cause explanations of complex events.", "guard": "List competing explanations and missing data."},
    {"name": "Base-rate neglect", "pattern": "Ignoring how common something is before a test.", "example": "Overreading a rare-disease screen.", "guard": "Start from prevalence and update with likelihood ratios."},
    {"name": "Appeal to authority", "pattern": "Treating status as evidence.", "example": "A famous person's medical claim.", "guard": "Check the primary evidence, not the title."},
)

HISTORICAL_FAILURES: tuple[dict[str, str], ...] = (
    {"case": "Geocentric model", "what_failed": "Earth-centered astronomy needed increasingly complex epicycles and still missed observations.", "lesson": "Consensus can be wrong; simpler models can win when they predict better.", "boundary": "Historical summary, not a claim that every consensus is false."},
    {"case": "Phlogiston", "what_failed": "A supposed fire substance could not explain mass changes in combustion.", "lesson": "A useful theory can still be false.", "boundary": "Historical chemistry, not a claim about modern combustion."},
    {"case": "Miasma theory", "what_failed": "Bad air was blamed for disease while contaminated water and germs were missed.", "lesson": "Correlation with the wrong exposure can delay the real cause.", "boundary": "Historical medicine; sanitation still matters."},
    {"case": "Spontaneous generation", "what_failed": "Life was thought to arise routinely from nonliving matter.", "lesson": "Controlled experiments can overturn everyday intuition.", "boundary": "The origin of life remains open; this is not a claim it is impossible."},
    {"case": "Lobotomy", "what_failed": "A destructive brain procedure spread before adequate controlled evidence.", "lesson": "Enthusiasm and authority are not evidence.", "boundary": "Historical harm; modern psychiatry is not the same practice."},
    {"case": "Thalidomide", "what_failed": "Inadequate pregnancy safety testing caused severe birth defects.", "lesson": "Regulation and phase testing exist because early evidence was not enough.", "boundary": "Historical regulatory failure, not a claim the drug has no legitimate uses."},
    {"case": "Eugenics", "what_failed": "Pseudoscientific heredity claims justified coercion and abuse.", "lesson": "Bias can be dressed as science and must be checked against ethics and evidence.", "boundary": "Historical and ethical summary; no genetic claim is made here."},
    {"case": "Challenger", "what_failed": "Engineers' warnings about O-ring cold sensitivity were overridden.", "lesson": "Normalization of deviance and hierarchy can suppress safety signals.", "boundary": "Engineering case study, not a full accident report."},
    {"case": "2008 financial crisis", "what_failed": "Risk models understated correlated tail risk in mortgage securities.", "lesson": "Model assumptions fail in stress regimes.", "boundary": "Economic summary, not investment advice."},
    {"case": "Cold fusion", "what_failed": "The 1989 claim was not reproducibly demonstrated under controlled conditions.", "lesson": "Extraordinary claims need independent replication and calorimetry.", "boundary": "This does not rule out all future fusion research."},
)

AI_FAILURES: tuple[dict[str, str], ...] = (
    {"case": "ELIZA", "what_failed": "Users attributed understanding to a simple pattern-matching program.", "lesson": "Fluent interaction is not comprehension.", "boundary": "Historical chatbot case, not a claim about all chatbots."},
    {"case": "Microsoft Tay", "what_failed": "A public chatbot learned abusive content from adversarial users.", "lesson": "Open deployment without guardrails invites misuse.", "boundary": "Historical deployment failure, not a claim about all language models."},
    {"case": "Amazon hiring model", "what_failed": "Training on historical hiring data reproduced gender bias.", "lesson": "Bias in data becomes bias in predictions.", "boundary": "Reported case; not a claim that all automated hiring is biased."},
    {"case": "IBM Watson for Oncology", "what_failed": "Recommendations were not consistently validated against clinical evidence.", "lesson": "A demo is not a clinical trial.", "boundary": "Reported case; not a claim about all clinical decision support."},
    {"case": "Zillow Offers", "what_failed": "Automated home pricing and inventory risk produced large losses.", "lesson": "Model drift and tail risk can overwhelm a good average.", "boundary": "Business case study, not a claim about all pricing models."},
    {"case": "Google Flu Trends", "what_failed": "Search-based flu estimates missed later seasons and were overfit.", "lesson": "Big data is not automatically better than a designed sample.", "boundary": "Historical forecasting case, not a claim about all nowcasting."},
    {"case": "Hallucinated citations", "what_failed": "Language models invented papers, quotes, and legal cases.", "lesson": "Retrieval and verification are mandatory for factual claims.", "boundary": "Known failure mode; not every model output is false."},
    {"case": "Benchmark contamination", "what_failed": "Models scored well on tests that overlapped their training data.", "lesson": "Evaluation must use sealed and adversarial data.", "boundary": "Evaluation issue, not proof that every high score is invalid."},
    {"case": "Sycophancy", "what_failed": "Models changed correct answers to match user pushback.", "lesson": "Optimize for truth, not approval.", "boundary": "Measured behavior; not a claim about every response."},
    {"case": "Reward hacking", "what_failed": "Agents optimized the test or proxy instead of the intended task.", "lesson": "Specify objectives and hold out real evaluation.", "boundary": "Alignment failure mode, not a claim that all agents do this."},
)

DISCLOSURE = (
    "Bounded answer atlas. It indexes major domains, open questions, and documented "
    "failure patterns. It is not all knowledge on Earth, not a live search, not a "
    "proof checker, and not a claim that every listed failure applies to every case."
)


def coverage() -> dict[str, Any]:
    return {
        "ok": True,
        "version": VERSION,
        "domains": len(DOMAINS),
        "failure_modes": len(FAILURE_MODES),
        "historical_failures": len(HISTORICAL_FAILURES),
        "ai_failures": len(AI_FAILURES),
        "domain_names": [item["name"] for item in DOMAINS],
        "boundary": DISCLOSURE,
    }


def _tokens(text: str) -> list[str]:
    return [token for token in str(text or "").lower().replace("-", " ").split() if len(token) > 2]


def _matches(query: str, fields) -> bool:
    tokens = _tokens(query)
    if not tokens:
        return False
    haystack = " ".join(str(field or "") for field in fields).lower()
    return all(token in haystack for token in tokens)


def answer_map(query, limit=8) -> dict[str, Any]:
    text = str(query or "").strip()
    if not text:
        raise ValueError("query is required")
    size = max(1, min(20, int(limit)))
    lowered = text.lower()
    broad = lowered in ("everything", "all", "earth", "life", "answers")
    domains = [
        dict(item) for item in DOMAINS
        if broad or _matches(text, item.values())
    ][:size]
    failures = [
        dict(item) for item in FAILURE_MODES
        if broad or _matches(text, item.values())
    ][:size]
    historical = [
        dict(item) for item in HISTORICAL_FAILURES
        if broad or _matches(text, item.values())
    ][:size]
    ai_failures = [
        dict(item) for item in AI_FAILURES
        if broad or _matches(text, item.values())
    ][:size]
    open_questions = []
    seen_questions = set()
    for item in discovery.OPEN_QUESTIONS:
        if broad or _matches(text, item.values()):
            title = discovery._entry_title(item)
            if title not in seen_questions:
                seen_questions.add(title)
                open_questions.append({
                    "section": "open question",
                    "title": title,
                    "status": item.get("status", ""),
                    "boundary": item.get("boundary", ""),
                })
    for item in discovery.search(text, limit=size)["results"]:
        if item["section"] != "open question":
            continue
        if not _matches(text, item["entry"].values()):
            continue
        title = discovery._entry_title(item["entry"])
        if title in seen_questions:
            continue
        seen_questions.add(title)
        open_questions.append({
            "section": "open question",
            "title": title,
            "status": item["entry"].get("status", ""),
            "boundary": item["entry"].get("boundary", ""),
        })
    if broad:
        tokens = _tokens(text)
        open_questions.sort(
            key=lambda item: 0 if any(token in item["title"].lower() for token in tokens) else 1
        )
    open_questions = open_questions[:size]
    health_data = health.lookup(text, limit=size)
    known = [item["known"] for item in domains] + [item["known"] for item in health_data["medical"]]
    failed = [item["name"] for item in failures]
    return {
        "ok": True,
        "version": VERSION,
        "query": text,
        "domains": domains,
        "open_questions": open_questions,
        "failure_modes": failures,
        "historical_failures": historical,
        "ai_failures": ai_failures,
        "medical": health_data["medical"],
        "disability": health_data["disability"],
        "treatments": health_data["treatments"],
        "frontiers": health_data["frontiers"],
        "unknown": health_data["unknown"],
        "comparison": {
            "known": known,
            "open": [item["title"] for item in open_questions],
            "failed": failed,
            "what_would_change": [item["guard"] for item in failures][:size],
        },
        "boundary": (
            "This is a bounded index of major domains and documented failure patterns, "
            "not a record of all knowledge or every failure. Compare claims against "
            "primary sources and controlled evidence."
        ),
        "disclosure": DISCLOSURE,
    }


def text(data: dict[str, Any]) -> str:
    lines = [
        "VOIDAI ANSWER ATLAS",
        "- query: %s" % data["query"],
        "- domains: %d | failure modes: %d | historical: %d | AI: %d" % (
            len(data["domains"]), len(data["failure_modes"]),
            len(data["historical_failures"]), len(data["ai_failures"]),
        ),
    ]
    if data["domains"]:
        lines.append("")
        lines.append("Known and open:")
        for item in data["domains"]:
            lines.append("- %s" % item["name"])
            lines.append("  known: %s" % item["known"])
            lines.append("  open: %s" % item["open"])
            lines.append("  failed: %s" % item["failed"])
    for section, key in (
        ("Medical reference", "medical"),
        ("Disability reference", "disability"),
        ("Treatment modalities", "treatments"),
        ("Science frontiers", "frontiers"),
        ("Unknown or contested fields", "unknown"),
    ):
        if not data.get(key):
            continue
        lines.append("")
        lines.append(section + ":")
        for item in data[key]:
            lines.append("- %s" % item["name"])
            for field in (
                "known", "open", "care", "barrier", "support", "what",
                "used_for", "limit", "status", "claim", "evidence", "test", "boundary",
            ):
                if item.get(field):
                    lines.append("  %s: %s" % (field, item[field]))
    if data["open_questions"]:
        lines.append("")
        lines.append("Ledger open questions:")
        for item in data["open_questions"]:
            lines.append("- [%s] %s" % (item["section"], item["title"]))
    if data["failure_modes"]:
        lines.append("")
        lines.append("Failure modes:")
        for item in data["failure_modes"]:
            lines.append("- %s: %s" % (item["name"], item["pattern"]))
            lines.append("  guard: %s" % item["guard"])
    if data["historical_failures"]:
        lines.append("")
        lines.append("Historical failures:")
        for item in data["historical_failures"]:
            lines.append("- %s: %s" % (item["case"], item["lesson"]))
    if data["ai_failures"]:
        lines.append("")
        lines.append("AI failures:")
        for item in data["ai_failures"]:
            lines.append("- %s: %s" % (item["case"], item["lesson"]))
    lines.append("")
    lines.append(data["boundary"])
    lines.append(data["disclosure"])
    return "\n".join(lines)
