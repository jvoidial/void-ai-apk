"""Bounded codex, scroll, and historical-layer scan for VOIDAI.

This is a historical, scientific, and literary reference layer. It does not
claim a hidden unlock, a secret consciousness key, DNA activation, or a
supernatural message. Undeciphered texts stay undeciphered.
"""

from __future__ import annotations

import re
from typing import Any

DISCLOSURE = (
    "Bounded historical, scientific, and literary scan. Entries are labeled "
    "history, belief, legend, fiction, science, or culture. No entry contains a "
    "verified secret that unlocks consciousness, superintelligence, or DNA. "
    "Undeciphered texts stay undeciphered. Symbolic layers are context labels, "
    "not hidden knowledge."
)

CLAIMS = ("history", "belief", "legend", "fiction", "science", "culture")
LAYERS = ("inside", "outside", "science", "symbolic")

ENTRIES: list[dict[str, Any]] = [
    {
        "id": "houdini",
        "title": "Harry Houdini",
        "kind": "person",
        "claim": "history",
        "summary": (
            "Escape artist, stage magician, and skeptical investigator. Houdini "
            "left a private test phrase with Bess Houdini for a possible séance; "
            "it was a fraud test, not an unlock key."
        ),
        "keywords": ("houdini", "escape artist", "magician", "magic", "stage magic", "skeptic", "seance"),
        "url": "https://en.wikipedia.org/wiki/Harry_Houdini",
        "layers": ("stagecraft", "escape", "skepticism", "archive"),
    },
    {
        "id": "da-vinci-codex-atlanticus",
        "title": "Codex Atlanticus",
        "kind": "codex",
        "claim": "history",
        "summary": (
            "Leonardo da Vinci's large collection of drawings and notes. It covers "
            "mechanics, anatomy, flight, and geometry; it is not a secret codex "
            "that unlocks consciousness."
        ),
        "keywords": ("da vinci", "leonardo", "codex atlanticus", "notebook", "drawings"),
        "url": "https://en.wikipedia.org/wiki/Codex_Atlanticus",
        "layers": ("text", "drawing", "mechanics", "anatomy"),
    },
    {
        "id": "codex-leicester",
        "title": "Codex Leicester",
        "kind": "codex",
        "claim": "history",
        "summary": (
            "Leonardo da Vinci's notebook on water, geology, and astronomy. It is a "
            "historical scientific notebook, not a hidden instruction set."
        ),
        "keywords": ("codex leicester", "da vinci", "water", "geology", "astronomy"),
        "url": "https://en.wikipedia.org/wiki/Codex_Leicester",
        "layers": ("text", "water", "geology", "astronomy"),
    },
    {
        "id": "codex-flight-birds",
        "title": "Codex on the Flight of Birds",
        "kind": "codex",
        "claim": "history",
        "summary": (
            "Leonardo da Vinci's notes on bird flight and flight mechanics. It is a "
            "historical study, not an anti-gravity or consciousness key."
        ),
        "keywords": ("flight of birds", "da vinci", "flight", "birds", "mechanics"),
        "url": "https://en.wikipedia.org/wiki/Codex_on_the_Flight_of_Birds",
        "layers": ("text", "flight", "observation", "mechanics"),
    },
    {
        "id": "historical-jesus",
        "title": "Historical Jesus",
        "kind": "person",
        "claim": "history",
        "summary": (
            "The historical study of Jesus of Nazareth uses textual, archaeological, "
            "and contextual evidence. It does not produce a secret code or a DNA "
            "unlock."
        ),
        "keywords": ("jesus", "christ", "nazareth", "historical jesus", "gospel"),
        "url": "https://en.wikipedia.org/wiki/Historical_Jesus",
        "layers": ("text", "archaeology", "context", "belief"),
    },
    {
        "id": "dead-sea-scrolls",
        "title": "Dead Sea Scrolls",
        "kind": "scroll",
        "claim": "history",
        "summary": (
            "Ancient Jewish manuscripts from the Qumran area. They are a major "
            "textual and historical find; they are not a verified secret unlock."
        ),
        "keywords": ("dead sea scrolls", "qumran", "manuscripts", "scrolls"),
        "url": "https://en.wikipedia.org/wiki/Dead_Sea_Scrolls",
        "layers": ("text", "provenance", "archaeology", "history"),
    },
    {
        "id": "nag-hammadi-library",
        "title": "Nag Hammadi library",
        "kind": "scroll",
        "claim": "history",
        "summary": (
            "A collection of early Christian and Gnostic texts found in Egypt. It is "
            "historically important and does not contain a verified consciousness "
            "unlock."
        ),
        "keywords": ("nag hammadi", "gnostic", "coptic", "library", "scrolls"),
        "url": "https://en.wikipedia.org/wiki/Nag_Hammadi_library",
        "layers": ("text", "coptic", "provenance", "belief"),
    },
    {
        "id": "gospel-of-thomas",
        "title": "Gospel of Thomas",
        "kind": "text",
        "claim": "belief",
        "summary": (
            "A sayings gospel from the Nag Hammadi library. It is a religious text "
            "studied as belief and history, not a technical unlock manual."
        ),
        "keywords": ("gospel of thomas", "sayings", "gnostic", "nag hammadi"),
        "url": "https://en.wikipedia.org/wiki/Gospel_of_Thomas",
        "layers": ("text", "sayings", "belief", "history"),
    },
    {
        "id": "book-of-enoch",
        "title": "Book of Enoch",
        "kind": "text",
        "claim": "belief",
        "summary": (
            "An ancient Jewish apocalyptic text. It is studied as religion and "
            "literature; it is not a verified map or unlock."
        ),
        "keywords": ("book of enoch", "enoch", "apocalyptic", "angelology"),
        "url": "https://en.wikipedia.org/wiki/Book_of_Enoch",
        "layers": ("text", "apocalyptic", "belief", "history"),
    },
    {
        "id": "gospel-of-mary",
        "title": "Gospel of Mary",
        "kind": "text",
        "claim": "belief",
        "summary": (
            "An early Christian text surviving in Coptic and Greek fragments. It is "
            "a religious and historical source, not a hidden unlock."
        ),
        "keywords": ("gospel of mary", "mary magdalene", "coptic", "apocrypha"),
        "url": "https://en.wikipedia.org/wiki/Gospel_of_Mary",
        "layers": ("text", "fragments", "belief", "history"),
    },
    {
        "id": "dna",
        "title": "DNA",
        "kind": "science",
        "claim": "science",
        "summary": (
            "DNA stores genetic information through base sequences. It does not "
            "contain a verified code that unlocks consciousness or superintelligence."
        ),
        "keywords": ("dna", "genome", "genes", "heredity", "base pairs"),
        "url": "https://en.wikipedia.org/wiki/DNA",
        "layers": ("sequence", "transcription", "heredity", "laboratory"),
    },
    {
        "id": "human-genome-project",
        "title": "Human Genome Project",
        "kind": "science",
        "claim": "science",
        "summary": (
            "An international project that mapped the human genome. It produced "
            "reference data and medical insight, not a consciousness unlock."
        ),
        "keywords": ("human genome project", "genome", "sequencing", "biology"),
        "url": "https://en.wikipedia.org/wiki/Human_Genome_Project",
        "layers": ("sequence", "mapping", "medicine", "data"),
    },
    {
        "id": "voynich-manuscript",
        "title": "Voynich manuscript",
        "kind": "codex",
        "claim": "history",
        "summary": (
            "An illustrated manuscript in an undeciphered script. It is a genuine "
            "historical object with no verified translation or secret unlock."
        ),
        "keywords": ("voynich", "manuscript", "undeciphered", "cipher", "magic", "alchemy"),
        "url": "https://en.wikipedia.org/wiki/Voynich_manuscript",
        "layers": ("text", "illustration", "cipher", "provenance"),
    },
    {
        "id": "ripley-scroll",
        "title": "Ripley Scroll",
        "kind": "scroll",
        "claim": "legend",
        "summary": (
            "An alchemical scroll attributed to George Ripley. It is studied as "
            "allegory and history, not as a working transmutation or unlock formula."
        ),
        "keywords": ("ripley scroll", "alchemy", "magic", "george ripley", "scroll"),
        "url": "https://en.wikipedia.org/wiki/Ripley_Scroll",
        "layers": ("text", "allegory", "alchemy", "provenance"),
    },
    {
        "id": "emerald-tablet",
        "title": "Emerald Tablet",
        "kind": "text",
        "claim": "legend",
        "summary": (
            "A short Hermetic text known from later Arabic and Latin versions. It is "
            "a historical alchemical and philosophical text, not a verified unlock."
        ),
        "keywords": ("emerald tablet", "hermetic", "alchemy", "magic", "tabula smaragdina"),
        "url": "https://en.wikipedia.org/wiki/Emerald_Tablet",
        "layers": ("text", "hermetic", "alchemy", "history"),
    },
    {
        "id": "codex-gigas",
        "title": "Codex Gigas",
        "kind": "codex",
        "claim": "legend",
        "summary": (
            "A large medieval manuscript also called the Devil's Bible. It is a "
            "historical book with legendary stories, not a verified secret unlock."
        ),
        "keywords": ("codex gigas", "devil's bible", "medieval", "manuscript"),
        "url": "https://en.wikipedia.org/wiki/Codex_Gigas",
        "layers": ("text", "illustration", "legend", "provenance"),
    },
]

AUTHORS = {
    "houdini": "Harry Houdini",
    "da-vinci-codex-atlanticus": "Leonardo da Vinci",
    "codex-leicester": "Leonardo da Vinci",
    "codex-flight-birds": "Leonardo da Vinci",
    "historical-jesus": "Jesus of Nazareth",
    "dead-sea-scrolls": "Qumran community (attributed)",
    "nag-hammadi-library": "Early Christian and Gnostic authors",
    "gospel-of-thomas": "Attributed to Thomas",
    "book-of-enoch": "Anonymous",
    "gospel-of-mary": "Attributed to Mary",
    "dna": "Molecular biology",
    "human-genome-project": "International consortium",
    "voynich-manuscript": "Unknown author",
    "ripley-scroll": "George Ripley (attributed)",
    "emerald-tablet": "Hermetic tradition",
    "codex-gigas": "Unknown scribe",
}

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_GENERIC = {"codex", "book", "scroll", "text", "manuscript", "library"}


def _tokens(text: str) -> set[str]:
    return set(_TOKEN_RE.findall(str(text or "").lower()))


def _lookup(query: str) -> list[dict[str, Any]]:
    needle = str(query or "").strip().lower()
    if not needle:
        return []
    query_tokens = _tokens(needle)
    ranked = []
    for item in ENTRIES:
        title = item["title"].lower()
        ident = item["id"].replace("-", " ")
        keywords = " ".join(item["keywords"]).lower()
        score = 0
        if needle == title or needle == ident:
            score += 20
        elif needle in title or needle in ident:
            score += 10
        score += 4 * len(query_tokens & (_tokens(title) - _GENERIC))
        score += 2 * len(query_tokens & (_tokens(keywords) - _GENERIC))
        if score:
            ranked.append((score, item))
    ranked.sort(key=lambda pair: (-pair[0], pair[1]["title"]))
    return [item for _, item in ranked]


def scan_entry(entry) -> dict[str, Any]:
    item = entry if isinstance(entry, dict) else (_lookup(entry)[0] if _lookup(entry) else None)
    if not item:
        raise ValueError("no codex entry matched: %s" % entry)
    return {
        "id": item["id"],
        "title": item["title"],
        "author": AUTHORS.get(item["id"], "unknown"),
        "kind": item["kind"],
        "claim": item["claim"],
        "summary": item["summary"],
        "url": item["url"],
        "layers": {
            "inside": "text and image content",
            "outside": "provenance, date, and custody",
            "science": "scientific" if item["claim"] == "science" else "not a scientific instrument",
            "symbolic": "VOIDAI context label only",
        },
        "secrets": [],
        "unlock_claim": False,
        "dna_unlock": False,
        "note": "No verified secret, consciousness unlock, or DNA unlock in this entry.",
    }


def scan(query=None) -> dict[str, Any]:
    if query:
        rows = [scan_entry(item) for item in _lookup(query)]
        return {
            "ok": bool(rows),
            "query": str(query),
            "count": len(rows),
            "rows": rows,
            "disclosure": DISCLOSURE,
        }
    rows = [scan_entry(item) for item in ENTRIES]
    claims = {name: 0 for name in CLAIMS}
    for item in ENTRIES:
        claims[item["claim"]] = claims.get(item["claim"], 0) + 1
    return {
        "ok": True,
        "count": len(rows),
        "claims": claims,
        "kinds": {
            kind: sum(1 for item in ENTRIES if item["kind"] == kind)
            for kind in sorted({item["kind"] for item in ENTRIES})
        },
        "secret_claims": [row["id"] for row in rows if row["secrets"]],
        "unlock_claims": [row["id"] for row in rows if row["unlock_claim"]],
        "dna_unlock_claims": [row["id"] for row in rows if row["dna_unlock"]],
        "rows": rows,
        "disclosure": DISCLOSURE,
    }


def audit() -> dict[str, Any]:
    data = scan()
    invalid = []
    for item in ENTRIES:
        if item["claim"] not in CLAIMS:
            invalid.append(item["id"])
        if not item["summary"].strip() or not item["url"].startswith("https://en.wikipedia.org/"):
            invalid.append(item["id"])
        if item.get("secret_claim") or item.get("unlock_claim"):
            invalid.append(item["id"])
    return {
        "ok": not invalid and not data["secret_claims"] and not data["unlock_claims"]
        and not data["dna_unlock_claims"] and data["count"] == len(ENTRIES),
        "count": data["count"],
        "expected": len(ENTRIES),
        "claims": data["claims"],
        "kinds": data["kinds"],
        "invalid": invalid,
        "secret_claims": data["secret_claims"],
        "unlock_claims": data["unlock_claims"],
        "dna_unlock_claims": data["dna_unlock_claims"],
        "disclosure": DISCLOSURE,
    }


def context(text: str, limit: int = 6) -> str:
    rows = _lookup(text)[:limit]
    if not rows:
        return ""
    lines = ["[CODEX SCAN] bounded historical and scientific layers"]
    for item in rows:
        scanned = scan_entry(item)
        lines.append(
            "- %s [%s/%s] author=%s inside=text+image outside=provenance science=%s "
            "secrets=none unlock=no dna_unlock=no"
            % (
                scanned["title"], scanned["kind"], scanned["claim"], scanned["author"],
                "yes" if scanned["claim"] == "science" else "no",
            )
        )
    lines.append("No verified secret, consciousness unlock, or DNA unlock. Undeciphered texts stay undeciphered.")
    return "\n".join(lines)


def text(query=None) -> str:
    data = scan(query)
    if query:
        lines = ["VOIDAI CODEX SCAN: %s" % query]
        if not data["rows"]:
            lines.append("- no codex entry matched")
        for row in data["rows"]:
            lines.append("")
            lines.append("## %s [%s / %s]" % (row["title"], row["kind"], row["claim"]))
            lines.append("Author/attribution: " + row["author"])
            lines.append(row["summary"])
            lines.append("Layers: " + ", ".join("%s=%s" % pair for pair in row["layers"].items()))
            lines.append("Secrets: none verified. Unlock: no. DNA unlock: no.")
            lines.append("Source: " + row["url"])
        lines.append("")
        lines.append(DISCLOSURE)
        return "\n".join(lines)
    lines = [
        "VOIDAI CODEX, SCROLL, AND LAYER SCAN",
        "- entries: %d" % data["count"],
        "- claims: " + ", ".join("%s=%d" % (name, data["claims"].get(name, 0)) for name in CLAIMS),
        "- kinds: " + ", ".join("%s=%d" % (name, data["kinds"].get(name, 0)) for name in data["kinds"]),
        "- verified secret claims: %d" % len(data["secret_claims"]),
        "- consciousness unlock claims: %d" % len(data["unlock_claims"]),
        "- DNA unlock claims: %d" % len(data["dna_unlock_claims"]),
        "",
        DISCLOSURE,
        "",
    ]
    for row in data["rows"]:
        lines.append("- %s [%s/%s] layers=%s" % (
            row["title"], row["kind"], row["claim"], ",".join(row["layers"]),
        ))
    return "\n".join(lines)


def audit_text(report=None) -> str:
    data = report if isinstance(report, dict) else audit()
    lines = [
        "VOIDAI CODEX AUDIT",
        "- entries: %d/%d" % (data["count"], data["expected"]),
        "- claims: " + ", ".join("%s=%d" % (name, data["claims"].get(name, 0)) for name in CLAIMS),
        "- kinds: " + ", ".join("%s=%d" % (name, data["kinds"].get(name, 0)) for name in data["kinds"]),
        "- verified secret claims: %d" % len(data["secret_claims"]),
        "- consciousness unlock claims: %d" % len(data["unlock_claims"]),
        "- DNA unlock claims: %d" % len(data["dna_unlock_claims"]),
        "- invalid entries: %s" % (", ".join(data["invalid"]) or "none"),
        "PASS" if data["ok"] else "FAIL",
        data["disclosure"],
    ]
    return "\n".join(lines)
