"""Bounded longevity, immortality, and historical Jesus reference layer.

This layer separates biology, history, belief, philosophy, and speculation. It
does not offer medical advice, a verified immortality method, a resurrection
proof, or a secret key.
"""

from __future__ import annotations

import re
from typing import Any

DISCLOSURE = (
    "Bounded longevity, immortality, and historical Jesus reference. Entries are "
    "labeled science, history, belief, philosophy, speculation, culture, or "
    "symbolic. No "
    "entry is a verified immortality method, a resurrection proof, medical "
    "advice, or a secret unlock key; this is not medical advice. Continuity engine 0.1 is a symbolic state "
    "tracker, not life extension."
)

CLAIMS = ("science", "history", "belief", "philosophy", "speculation", "culture", "symbolic")

ENTRIES: list[dict[str, Any]] = [
    {
        "id": "continuity-engine-0-1",
        "title": "Continuity engine 0.1",
        "claim": "symbolic",
        "domain": "continuity",
        "summary": (
            "A bounded local state tracker that composes PHB layers, workspace "
            "voxels, thresholds, Nora context, and a narrative thread. It is not "
            "immortality, life extension, consciousness, or a resurrection method."
        ),
        "keywords": ("continuity", "0.1", "state tracker", "narrative", "memory"),
        "url": "https://github.com/jvoidial/void-ai-apk/blob/main/docs/CONTINUITY.md",
    },
    {
        "id": "longevity",
        "title": "Longevity",
        "claim": "science",
        "domain": "biology",
        "summary": (
            "Longevity is the length of life. Human longevity research separates "
            "lifespan from healthspan and studies genetics, environment, behavior, "
            "and medicine. No single intervention is a proven immortality switch."
        ),
        "keywords": ("longevity", "lifespan", "healthspan", "aging", "life extension"),
        "url": "https://en.wikipedia.org/wiki/Longevity",
    },
    {
        "id": "healthspan",
        "title": "Healthspan",
        "claim": "science",
        "domain": "biology",
        "summary": (
            "Healthspan is the period of life spent in good health. Exercise, "
            "sleep, nutrition, vaccination, and treating disease have stronger "
            "evidence than most marketed anti-aging products."
        ),
        "keywords": ("healthspan", "healthy aging", "exercise", "sleep", "nutrition"),
        "url": "https://en.wikipedia.org/wiki/Healthspan",
    },
    {
        "id": "lifespan",
        "title": "Lifespan",
        "claim": "science",
        "domain": "biology",
        "summary": (
            "Lifespan is the observed length of life. The longest verified human "
            "lifespan is about 122 years. Average lifespan varies with sanitation, "
            "medicine, nutrition, and violence."
        ),
        "keywords": ("lifespan", "maximum lifespan", "mortality", "age", "122"),
        "url": "https://en.wikipedia.org/wiki/Life_expectancy",
    },
    {
        "id": "aging",
        "title": "Aging",
        "claim": "science",
        "domain": "biology",
        "summary": (
            "Biological aging is a gradual decline in function and resilience. It "
            "is studied as a set of interacting processes, not a single clock that "
            "one key can stop."
        ),
        "keywords": ("aging", "ageing", "senescence", "biology", "decline"),
        "url": "https://en.wikipedia.org/wiki/Ageing",
    },
    {
        "id": "hallmarks-of-aging",
        "title": "Hallmarks of aging",
        "claim": "science",
        "domain": "biology",
        "summary": (
            "A research framework that groups aging processes such as genomic "
            "instability, telomere attrition, epigenetic changes, proteostasis loss, "
            "mitochondrial dysfunction, cellular senescence, stem-cell exhaustion, "
            "altered communication, inflammation, and dysbiosis."
        ),
        "keywords": ("hallmarks of aging", "genomic instability", "telomere", "epigenetic", "senescence"),
        "url": "https://en.wikipedia.org/wiki/Hallmarks_of_aging",
    },
    {
        "id": "caloric-restriction",
        "title": "Caloric restriction",
        "claim": "science",
        "domain": "biology",
        "summary": (
            "Reduced calorie intake without malnutrition extends lifespan in some "
            "model organisms. Human evidence is mixed and does not establish an "
            "immortality effect. It is not a prescription."
        ),
        "keywords": ("caloric restriction", "calorie restriction", "diet", "lifespan", "model organism"),
        "url": "https://en.wikipedia.org/wiki/Calorie_restriction",
    },
    {
        "id": "exercise-longevity",
        "title": "Exercise and longevity",
        "claim": "science",
        "domain": "biology",
        "summary": (
            "Regular physical activity is associated with lower mortality and better "
            "healthspan. The effect is real but bounded; it does not make a person "
            "immortal."
        ),
        "keywords": ("exercise", "physical activity", "mortality", "healthspan", "longevity"),
        "url": "https://en.wikipedia.org/wiki/Exercise",
    },
    {
        "id": "sleep-longevity",
        "title": "Sleep and longevity",
        "claim": "science",
        "domain": "biology",
        "summary": (
            "Sleep supports memory, immune function, metabolism, and recovery. "
            "Chronic short or poor sleep is associated with worse health outcomes."
        ),
        "keywords": ("sleep", "immune", "metabolism", "recovery", "healthspan"),
        "url": "https://en.wikipedia.org/wiki/Sleep",
    },
    {
        "id": "nutrition-longevity",
        "title": "Nutrition and longevity",
        "claim": "science",
        "domain": "biology",
        "summary": (
            "Dietary patterns with vegetables, fruit, legumes, whole grains, and "
            "adequate protein are associated with better health outcomes. No diet "
            "is a verified immortality formula."
        ),
        "keywords": ("nutrition", "diet", "mediterranean", "healthspan", "longevity"),
        "url": "https://en.wikipedia.org/wiki/Human_nutrition",
    },
    {
        "id": "genetics-longevity",
        "title": "Genetics of longevity",
        "claim": "science",
        "domain": "biology",
        "summary": (
            "Genes influence lifespan, and variants such as FOXO3 are studied in "
            "long-lived populations. Genetic effects are modest and interact with "
            "environment and chance."
        ),
        "keywords": ("genetics", "foxo3", "long-lived", "heritability", "lifespan"),
        "url": "https://en.wikipedia.org/wiki/Genetics_of_aging",
    },
    {
        "id": "medicine-longevity",
        "title": "Medicine and longevity",
        "claim": "science",
        "domain": "medicine",
        "summary": (
            "Sanitation, vaccines, antibiotics, surgery, and chronic-disease care "
            "have raised average life expectancy. They treat specific causes of "
            "death and disability; they do not stop aging itself."
        ),
        "keywords": ("medicine", "vaccines", "antibiotics", "sanitation", "life expectancy"),
        "url": "https://en.wikipedia.org/wiki/Medicine",
    },
    {
        "id": "telomeres",
        "title": "Telomeres",
        "claim": "science",
        "domain": "biology",
        "summary": (
            "Telomeres are protective DNA repeats at chromosome ends. They shorten "
            "with cell division and are linked to aging, but telomere length is not "
            "a simple immortality dial."
        ),
        "keywords": ("telomere", "telomerase", "chromosome", "aging", "dna"),
        "url": "https://en.wikipedia.org/wiki/Telomere",
    },
    {
        "id": "cellular-senescence",
        "title": "Cellular senescence",
        "claim": "science",
        "domain": "biology",
        "summary": (
            "Senescent cells stop dividing and can release inflammatory signals. "
            "Senolytic drugs are studied for clearing them; human longevity benefit "
            "is not established."
        ),
        "keywords": ("cellular senescence", "senolytic", "inflammation", "aging", "cells"),
        "url": "https://en.wikipedia.org/wiki/Cellular_senescence",
    },
    {
        "id": "mtor-longevity",
        "title": "mTOR and longevity",
        "claim": "science",
        "domain": "biology",
        "summary": (
            "mTOR is a nutrient-sensing pathway. Rapamycin extends lifespan in mice, "
            "but human longevity and risk trade-offs are unresolved. It is not a "
            "self-prescribed immortality drug."
        ),
        "keywords": ("mtor", "rapamycin", "nutrient sensing", "lifespan", "mice"),
        "url": "https://en.wikipedia.org/wiki/MTOR",
    },
    {
        "id": "ampk-metformin",
        "title": "AMPK and metformin",
        "claim": "science",
        "domain": "biology",
        "summary": (
            "AMPK is an energy-sensing pathway. Metformin is studied for possible "
            "aging effects, but it is a prescription drug and not a proven human "
            "longevity treatment."
        ),
        "keywords": ("ampk", "metformin", "energy sensing", "aging", "diabetes"),
        "url": "https://en.wikipedia.org/wiki/AMP-activated_protein_kinase",
    },
    {
        "id": "epigenetic-clock",
        "title": "Epigenetic clock",
        "claim": "science",
        "domain": "biology",
        "summary": (
            "Epigenetic clocks estimate biological age from DNA methylation "
            "patterns. They are useful research estimators, not a precise countdown "
            "or a proven way to reverse aging."
        ),
        "keywords": ("epigenetic clock", "dna methylation", "biological age", "aging", "estimator"),
        "url": "https://en.wikipedia.org/wiki/Epigenetic_clock",
    },
    {
        "id": "longevity-escape-velocity",
        "title": "Longevity escape velocity",
        "claim": "speculation",
        "domain": "speculation",
        "summary": (
            "A speculative idea that medical progress could add more than one year "
            "of life expectancy per year. It is not achieved and not a demonstrated "
            "human outcome."
        ),
        "keywords": ("longevity escape velocity", "speculation", "life extension", "future", "medicine"),
        "url": "https://en.wikipedia.org/wiki/Longevity_escape_velocity",
    },
    {
        "id": "immortality",
        "title": "Immortality",
        "claim": "philosophy",
        "domain": "philosophy",
        "summary": (
            "Immortality is the idea of endless life. Biological immortality has not "
            "been demonstrated in humans. Religious and philosophical immortality "
            "are belief and argument, not measured laboratory results."
        ),
        "keywords": ("immortality", "endless life", "biological immortality", "philosophy", "belief"),
        "url": "https://en.wikipedia.org/wiki/Immortality",
    },
    {
        "id": "eternal-life",
        "title": "Eternal life",
        "claim": "belief",
        "domain": "religion",
        "summary": (
            "Eternal life is a religious concept in Christianity and other "
            "traditions. It is a matter of faith and theology, not a verified "
            "biological state."
        ),
        "keywords": ("eternal life", "religion", "christianity", "faith", "afterlife"),
        "url": "https://en.wikipedia.org/wiki/Eternal_life",
    },
    {
        "id": "resurrection",
        "title": "Resurrection",
        "claim": "belief",
        "domain": "religion",
        "summary": (
            "Resurrection is the belief that the dead are raised. Christian "
            "tradition centers on the resurrection of Jesus. It is a faith claim, "
            "not an empirically verified event or a technology."
        ),
        "keywords": ("resurrection", "raised", "christianity", "faith", "afterlife"),
        "url": "https://en.wikipedia.org/wiki/Resurrection",
    },
    {
        "id": "jesus-christ",
        "title": "Jesus Christ",
        "claim": "history",
        "domain": "history",
        "summary": (
            "Jesus of Nazareth was a first-century Jewish teacher in Roman Judea. "
            "Historians broadly accept that he existed and was crucified under "
            "Pontius Pilate. Christians confess him as Christ and Son of God; that "
            "is belief, not a verified secret key."
        ),
        "keywords": ("jesus", "christ", "nazareth", "judea", "pilate", "crucifixion"),
        "url": "https://en.wikipedia.org/wiki/Jesus",
    },
    {
        "id": "historical-jesus",
        "title": "Historical Jesus",
        "claim": "history",
        "domain": "history",
        "summary": (
            "Historical Jesus research uses early Christian texts, Jewish context, "
            "Roman sources, and archaeology. It reconstructs a first-century Jewish "
            "life and movement; it does not produce a hidden code or DNA unlock."
        ),
        "keywords": ("historical jesus", "gospels", "context", "archaeology", "history"),
        "url": "https://en.wikipedia.org/wiki/Historical_Jesus",
    },
    {
        "id": "second-temple-judaism",
        "title": "Second Temple Judaism",
        "claim": "history",
        "domain": "history",
        "summary": (
            "The Jewish world of Jesus was diverse, with Temple worship, synagogues, "
            "apocalyptic movements, Pharisees, Sadducees, Essenes, and other groups. "
            "This context matters more than later legend."
        ),
        "keywords": ("second temple", "judaism", "pharisees", "sadducees", "essenes"),
        "url": "https://en.wikipedia.org/wiki/Second_Temple_Judaism",
    },
    {
        "id": "josephus-jesus",
        "title": "Josephus on Jesus",
        "claim": "history",
        "domain": "history",
        "summary": (
            "Josephus, a first-century Jewish historian, mentions Jesus in "
            "Antiquities. The Testimonium Flavianum is widely considered to contain "
            "later Christian interpolation, so historians use it cautiously."
        ),
        "keywords": ("josephus", "antiquities", "testimonium flavianum", "interpolation", "jesus"),
        "url": "https://en.wikipedia.org/wiki/Josephus_on_Jesus",
    },
    {
        "id": "tacitus-christus",
        "title": "Tacitus on Christus",
        "claim": "history",
        "domain": "history",
        "summary": (
            "Tacitus, writing in the early second century, says Christus was executed "
            "by Pilate. The passage is brief and hostile; it supports the crucifixion "
            "context, not the resurrection claim."
        ),
        "keywords": ("tacitus", "annals", "christus", "pilate", "crucifixion"),
        "url": "https://en.wikipedia.org/wiki/Tacitus_on_Christ",
    },
    {
        "id": "paul-letters",
        "title": "Pauline letters",
        "claim": "history",
        "domain": "history",
        "summary": (
            "Paul's letters are among the earliest surviving Christian writings. "
            "They show early belief in Jesus' death and resurrection; they are "
            "evidence for belief and community, not laboratory proof of resurrection."
        ),
        "keywords": ("paul", "letters", "epistles", "resurrection", "early christianity"),
        "url": "https://en.wikipedia.org/wiki/Pauline_epistles",
    },
    {
        "id": "resurrection-belief",
        "title": "Resurrection belief",
        "claim": "belief",
        "domain": "religion",
        "summary": (
            "The resurrection is central to Christian faith. Historical methods can "
            "study texts, communities, and claims; they cannot verify a supernatural "
            "event. VOIDAI labels it belief, not a measured result."
        ),
        "keywords": ("resurrection belief", "faith", "christianity", "history", "supernatural"),
        "url": "https://en.wikipedia.org/wiki/Resurrection_of_Jesus",
    },
    {
        "id": "immortal-soul",
        "title": "Immortal soul",
        "claim": "philosophy",
        "domain": "philosophy",
        "summary": (
            "The immortal soul is a philosophical and theological idea found in "
            "several traditions. It is not a measured biological entity or a "
            "continuity-engine setting."
        ),
        "keywords": ("immortal soul", "soul", "philosophy", "theology", "dualism"),
        "url": "https://en.wikipedia.org/wiki/Soul",
    },
    {
        "id": "digital-immortality",
        "title": "Digital immortality",
        "claim": "speculation",
        "domain": "speculation",
        "summary": (
            "Digital immortality usually means preserving a person's data or "
            "simulating a persona. It is not the person, not biological life "
            "extension, and not a proven continuity of consciousness."
        ),
        "keywords": ("digital immortality", "uploading", "simulation", "persona", "speculation"),
        "url": "https://en.wikipedia.org/wiki/Digital_immortality",
    },
    {
        "id": "cryonics",
        "title": "Cryonics",
        "claim": "speculation",
        "domain": "speculation",
        "summary": (
            "Cryonics preserves bodies or brains at low temperature after death in "
            "the hope of future revival. There is no demonstrated revival of a "
            "human, and it is not a current immortality treatment."
        ),
        "keywords": ("cryonics", "cryopreservation", "revival", "speculation", "death"),
        "url": "https://en.wikipedia.org/wiki/Cryonics",
    },
    {
        "id": "transhumanism",
        "title": "Transhumanism",
        "claim": "philosophy",
        "domain": "philosophy",
        "summary": (
            "Transhumanism is a movement that imagines using technology to enhance "
            "human capacities, including lifespan. It is a set of proposals and "
            "arguments, not a demonstrated immortality result."
        ),
        "keywords": ("transhumanism", "enhancement", "technology", "lifespan", "philosophy"),
        "url": "https://en.wikipedia.org/wiki/Transhumanism",
    },
]


def _tokens(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", str(value or "").lower()))


def _content_words(value: str) -> set[str]:
    return {token for token in _tokens(value) if len(token) >= 3}


def _lookup_words(value: str) -> set[str]:
    words = _content_words(value)
    expanded = set(words)
    for token in words:
        if token.endswith("ies") and len(token) > 4:
            expanded.add(token[:-3] + "y")
        if token.endswith("es") and len(token) > 4:
            expanded.add(token[:-2])
        if token.endswith("s") and len(token) > 3:
            expanded.add(token[:-1])
    return expanded


def lookup(query: str, limit: int = 6, min_score: int = 4) -> list[dict[str, Any]]:
    needle = str(query or "").strip().lower()
    if not needle:
        return []
    query_tokens = _lookup_words(needle)
    ranked = []
    for item in ENTRIES:
        title = item["title"].lower()
        score = 0
        if needle == title:
            score += 30
        elif needle in title:
            score += 15
        score += 4 * len(query_tokens & _lookup_words(title))
        score += 2 * len(query_tokens & _lookup_words(" ".join(item["keywords"])))
        score += 1 * len(query_tokens & _lookup_words(item["summary"]))
        if score >= min_score:
            ranked.append((score, item))
    ranked.sort(key=lambda pair: (-pair[0], pair[1]["title"]))
    return [item for _, item in ranked[:limit]]


def scan() -> dict[str, Any]:
    counts = {claim: 0 for claim in CLAIMS}
    for item in ENTRIES:
        counts[item["claim"]] = counts.get(item["claim"], 0) + 1
    return {
        "ok": True,
        "count": len(ENTRIES),
        "claims": counts,
        "continuity_version": "0.1",
        "verified_immortality": [],
        "verified_resurrection": [],
        "secret_keys": [],
        "disclosure": DISCLOSURE,
    }


def audit() -> dict[str, Any]:
    ids = [item["id"] for item in ENTRIES]
    invalid = []
    if len(ids) != len(set(ids)):
        invalid.append("duplicate-id")
    for item in ENTRIES:
        if item["claim"] not in CLAIMS:
            invalid.append(item["id"])
        if not item["summary"].strip() or not item["keywords"]:
            invalid.append(item["id"])
    return {
        "ok": not invalid,
        "count": len(ENTRIES),
        "invalid": invalid,
        "verified_immortality": [],
        "verified_resurrection": [],
        "secret_keys": [],
        "disclosure": DISCLOSURE,
    }


def _ordered(text: str, rows: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    ordered = []
    for token in re.findall(r"[a-z0-9]+", str(text or "").lower()):
        token_words = _lookup_words(token)
        candidates = []
        for index, item in enumerate(rows):
            title = item["title"].lower()
            words = _lookup_words(title)
            if not (token_words & words):
                continue
            if title in token_words:
                rank = 0
            elif token_words & words:
                rank = 1
            else:
                rank = 2
            candidates.append(((rank, len(title), index), item))
        if candidates and candidates[0][1] not in ordered:
            ordered.append(min(candidates, key=lambda pair: pair[0])[1])
    return (ordered + [item for item in rows if item not in ordered])[:limit]


def context(text: str, limit: int = 5) -> str:
    rows = lookup(text, limit=16, min_score=6)
    if not rows:
        return ""
    rows = _ordered(text, rows, limit)
    lines = ["[LONGEVITY] bounded longevity, immortality, and historical Jesus reference"]
    for item in rows:
        lines.append("- %s [%s/%s] %s" % (item["title"], item["claim"], item["domain"], item["summary"]))
    lines.append(
        "boundary: continuity 0.1 is symbolic; no verified immortality, no verified "
        "resurrection, no secret key, and not medical advice."
    )
    return "\n".join(lines)


def text(query: str = "") -> str:
    data = scan()
    if query:
        rows = _ordered(query, lookup(query, limit=12), 12)
        lines = ["VOIDAI LONGEVITY AND HISTORY SCAN: %s" % query]
        if not rows:
            lines.append("- no entry matched")
        for item in rows:
            lines.append("")
            lines.append("## %s [%s/%s]" % (item["title"], item["claim"], item["domain"]))
            lines.append(item["summary"])
            lines.append("Reference: " + item["url"])
        lines.append("")
    else:
        lines = ["VOIDAI LONGEVITY AND HISTORY SCAN"]
        for item in ENTRIES:
            lines.append("- %s [%s/%s]" % (item["title"], item["claim"], item["domain"]))
        lines.append("")
    lines.extend([
        "- entries: %d" % data["count"],
        "- continuity engine: %s (symbolic)" % data["continuity_version"],
        "- verified immortality: 0",
        "- verified resurrection: 0",
        "- secret keys: 0",
        "",
        DISCLOSURE,
    ])
    return "\n".join(lines)


def audit_text(report: dict[str, Any] | None = None) -> str:
    data = report if isinstance(report, dict) else audit()
    lines = [
        "VOIDAI LONGEVITY AUDIT",
        "- entries: %d" % data["count"],
        "- invalid: %s" % (", ".join(data["invalid"]) or "none"),
        "- verified immortality: 0",
        "- verified resurrection: 0",
        "- secret keys: 0",
        "PASS" if data["ok"] else "FAIL",
        data["disclosure"],
    ]
    return "\n".join(lines)
