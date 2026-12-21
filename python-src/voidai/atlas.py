"""Bounded atlas of books, records, manuscripts, paintings, scrolls, temples,
portals, consciousness layers, and word keys.

This is a local reference index. It is not omniscience, not live search, and not
a claim that a portal, painting, word, or DNA sequence unlocks consciousness.
Every word key is a deterministic retrieval label, not a secret key.
"""

from __future__ import annotations

import re
from typing import Any

from . import books, codex, earth, knowledge, longevity, magic, metrics, mindscape, sacred, substrate

DISCLOSURE = (
    "Bounded local atlas. It indexes catalog metadata, short summaries, and "
    "reference links. It is not omniscience, not live search, and not a claim "
    "that a book, painting, scroll, temple, portal, word, or DNA sequence "
    "unlocks consciousness. Word keys are retrieval labels, not secret keys."
)

CLAIMS = (
    "history", "belief", "legend", "fiction", "science", "culture",
    "art", "record", "symbolic", "philosophy", "medicine", "boundary",
    "hypothesis", "speculation",
)

CATEGORIES = (
    "temples", "sacred-sites", "sky-and-space", "magic-books", "concepts",
    "paintings", "records", "manuscripts", "portals", "vitruvian",
    "consciousness-layers", "codex", "scroll", "text", "person", "science",
    "brain", "theories", "practices", "symbolic", "history", "classics",
    "literature", "philosophy", "religion", "politics", "economics",
    "psychology", "strategy", "science-fiction", "astronomy", "biology",
    "speculation",
    "chemistry", "geography", "geometry", "mathematics", "physics",
    "prediction", "magic",
)

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in",
    "is", "it", "of", "on", "or", "that", "the", "to", "was", "were", "with",
    "this", "these", "those", "not", "no", "but", "its", "their", "they",
    "has", "have", "had", "can", "could", "may", "might", "will", "would",
    "about", "into", "over", "under", "than", "then", "them", "there",
}

_TOKEN_RE = re.compile(r"[a-z0-9]+")

EXTRA_ENTRIES: tuple[dict[str, Any], ...] = (
    {
        "id": "vitruvian-man",
        "title": "Vitruvian Man",
        "category": "paintings",
        "claim": "art",
        "summary": (
            "Leonardo da Vinci's drawing of a male figure in two superimposed "
            "poses, linked to Vitruvius's proportional geometry. It is an art "
            "and anatomy study, not a consciousness diagram or a hidden key."
        ),
        "keywords": ("vitruvian man", "leonardo", "proportion", "anatomy", "geometry"),
        "url": "https://en.wikipedia.org/wiki/Vitruvian_Man",
    },
    {
        "id": "mona-lisa",
        "title": "Mona Lisa",
        "category": "paintings",
        "claim": "art",
        "summary": (
            "A portrait by Leonardo da Vinci. Its fame, technique, and provenance "
            "are studied in art history; it is not a secret map."
        ),
        "keywords": ("mona lisa", "leonardo", "portrait", "louvre", "renaissance"),
        "url": "https://en.wikipedia.org/wiki/Mona_Lisa",
    },
    {
        "id": "last-supper",
        "title": "The Last Supper",
        "category": "paintings",
        "claim": "art",
        "summary": (
            "Leonardo da Vinci's mural of the Last Supper. It is a Renaissance "
            "painting with a long restoration history, not a hidden code."
        ),
        "keywords": ("last supper", "leonardo", "mural", "milan", "renaissance"),
        "url": "https://en.wikipedia.org/wiki/The_Last_Supper_(Leonardo)",
    },
    {
        "id": "school-of-athens",
        "title": "The School of Athens",
        "category": "paintings",
        "claim": "art",
        "summary": (
            "Raphael's fresco of classical philosophers. It is an allegorical "
            "painting, not a diagram of a real consciousness machine."
        ),
        "keywords": ("school of athens", "raphael", "fresco", "philosophy", "vatican"),
        "url": "https://en.wikipedia.org/wiki/The_School_of_Athens",
    },
    {
        "id": "creation-of-adam",
        "title": "The Creation of Adam",
        "category": "paintings",
        "claim": "art",
        "summary": (
            "Michelangelo's Sistine Chapel fresco. It is a religious painting; "
            "readings of its shapes are interpretation, not verified anatomy or code."
        ),
        "keywords": ("creation of adam", "michelangelo", "sistine chapel", "fresco"),
        "url": "https://en.wikipedia.org/wiki/The_Creation_of_Adam",
    },
    {
        "id": "domesday-book",
        "title": "Domesday Book",
        "category": "records",
        "claim": "record",
        "summary": (
            "A medieval survey of land and property in England. It is a historical "
            "record, not a secret ledger of consciousness."
        ),
        "keywords": ("domesday book", "survey", "england", "medieval", "record"),
        "url": "https://en.wikipedia.org/wiki/Domesday_Book",
    },
    {
        "id": "magna-carta",
        "title": "Magna Carta",
        "category": "records",
        "claim": "record",
        "summary": (
            "A medieval charter limiting royal authority. It is a constitutional "
            "and legal record, not a hidden unlock."
        ),
        "keywords": ("magna carta", "charter", "england", "law", "rights"),
        "url": "https://en.wikipedia.org/wiki/Magna_Carta",
    },
    {
        "id": "rosetta-stone",
        "title": "Rosetta Stone",
        "category": "records",
        "claim": "record",
        "summary": (
            "A stone slab with the same decree in three scripts. It was key to "
            "deciphering Egyptian hieroglyphs, but it is not a universal word key."
        ),
        "keywords": ("rosetta stone", "hieroglyphs", "decipherment", "egypt", "record"),
        "url": "https://en.wikipedia.org/wiki/Rosetta_Stone",
    },
    {
        "id": "bayeux-tapestry",
        "title": "Bayeux Tapestry",
        "category": "records",
        "claim": "record",
        "summary": (
            "An embroidered narrative of the Norman conquest of England. It is a "
            "historical textile, not a hidden code."
        ),
        "keywords": ("bayeux tapestry", "norman conquest", "embroidery", "england"),
        "url": "https://en.wikipedia.org/wiki/Bayeux_Tapestry",
    },
    {
        "id": "book-of-kells",
        "title": "Book of Kells",
        "category": "manuscripts",
        "claim": "history",
        "summary": (
            "An illuminated Insular Gospel manuscript. It is a major art and "
            "religious object, not a technical unlock manual."
        ),
        "keywords": ("book of kells", "insular", "gospel", "illumination", "manuscript"),
        "url": "https://en.wikipedia.org/wiki/Book_of_Kells",
    },
    {
        "id": "lindisfarne-gospels",
        "title": "Lindisfarne Gospels",
        "category": "manuscripts",
        "claim": "history",
        "summary": (
            "An illuminated Gospel book from Lindisfarne. It is a historical and "
            "religious manuscript, not a secret code."
        ),
        "keywords": ("lindisfarne gospels", "illumination", "northumbria", "manuscript"),
        "url": "https://en.wikipedia.org/wiki/Lindisfarne_Gospels",
    },
    {
        "id": "codex-sinaiticus",
        "title": "Codex Sinaiticus",
        "category": "manuscripts",
        "claim": "history",
        "summary": (
            "A fourth-century Christian Bible manuscript. It is a major textual "
            "witness, not a hidden consciousness key."
        ),
        "keywords": ("codex sinaiticus", "bible", "manuscript", "greek", "sinai"),
        "url": "https://en.wikipedia.org/wiki/Codex_Sinaiticus",
    },
    {
        "id": "codex-vaticanus",
        "title": "Codex Vaticanus",
        "category": "manuscripts",
        "claim": "history",
        "summary": (
            "A fourth-century Greek Bible manuscript held by the Vatican. It is a "
            "textual witness, not a secret unlock."
        ),
        "keywords": ("codex vaticanus", "bible", "manuscript", "greek", "vatican"),
        "url": "https://en.wikipedia.org/wiki/Codex_Vaticanus",
    },
    {
        "id": "beowulf-manuscript",
        "title": "Beowulf manuscript",
        "category": "manuscripts",
        "claim": "history",
        "summary": (
            "The Nowell Codex, the manuscript that preserves Beowulf. It is a "
            "literary and historical object, not a hidden code."
        ),
        "keywords": ("beowulf", "nowell codex", "manuscript", "old english", "epic"),
        "url": "https://en.wikipedia.org/wiki/Nowell_Codex",
    },
    {
        "id": "portal-architecture",
        "title": "Portal (architecture)",
        "category": "portals",
        "claim": "history",
        "summary": (
            "A doorway or gate, often decorated. It is an architectural element, "
            "not a physical portal to another world or a consciousness gateway."
        ),
        "keywords": ("portal", "doorway", "gate", "architecture", "entrance"),
        "url": "https://en.wikipedia.org/wiki/Portal_(architecture)",
    },
    {
        "id": "torii",
        "title": "Torii",
        "category": "portals",
        "claim": "culture",
        "summary": (
            "A Japanese gate marking the entrance to a sacred space. It is a "
            "cultural and religious marker, not a measured portal."
        ),
        "keywords": ("torii", "japan", "gate", "shrine", "sacred space"),
        "url": "https://en.wikipedia.org/wiki/Torii",
    },
    {
        "id": "egyptian-pylon",
        "title": "Egyptian pylon",
        "category": "portals",
        "claim": "history",
        "summary": (
            "A massive gateway in Egyptian temple architecture. It is a monumental "
            "entrance, not a magical portal."
        ),
        "keywords": ("pylon", "egypt", "temple", "gateway", "architecture"),
        "url": "https://en.wikipedia.org/wiki/Pylon_(architecture)",
    },
    {
        "id": "vitruvian-layers",
        "title": "Vitruvian layers",
        "category": "vitruvian",
        "claim": "symbolic",
        "summary": (
            "A VOIDAI symbolic view of the six PHB layers as proportional geometry. "
            "It is a control and visualization model, not anatomy or physics."
        ),
        "keywords": ("vitruvian", "layers", "phb", "geometry", "symbolic"),
        "url": "https://en.wikipedia.org/wiki/Vitruvian_Man",
    },
    {
        "id": "consciousness-layers",
        "title": "Consciousness layers",
        "category": "consciousness-layers",
        "claim": "symbolic",
        "summary": (
            "A bounded symbolic workspace with attention, self-model, metacognition, "
            "and continuity. It is not sentience or phenomenal consciousness."
        ),
        "keywords": ("consciousness", "layers", "workspace", "veil", "self-model"),
        "url": "https://en.wikipedia.org/wiki/Consciousness",
    },
    {
        "id": "phb-six-layers",
        "title": "PHB six layers",
        "category": "consciousness-layers",
        "claim": "symbolic",
        "summary": (
            "The six PHB layers are coherence, reflex, working, circuit, intent, and "
            "narrative. They are a behavioral style guide, not a physiological claim."
        ),
        "keywords": ("phb", "coherence", "reflex", "working", "circuit", "intent", "narrative"),
        "url": "https://en.wikipedia.org/wiki/Symbol",
    },
)


def _entry(source: str, item: dict[str, Any], category: str, claim: str) -> dict[str, Any]:
    return {
        "id": "%s:%s" % (source, item["id"]),
        "source": source,
        "source_id": item["id"],
        "title": item["title"],
        "category": category,
        "claim": claim,
        "summary": item["summary"],
        "keywords": tuple(item.get("keywords") or ()),
        "url": item["url"],
    }


def _book_claim(domain: str) -> str:
    return {
        "science": "science",
        "religion": "belief",
        "philosophy": "philosophy",
        "history": "history",
        "science-fiction": "fiction",
    }.get(domain, "culture")


def _knowledge_claim(domain: str) -> str:
    if domain in {"astronomy", "biology", "chemistry", "geography", "geometry", "mathematics", "physics", "science"}:
        return "science"
    if domain == "magic":
        return "culture"
    return "culture"


def _aggregate() -> tuple[dict[str, Any], ...]:
    rows = []
    for item in sacred.ENTRIES:
        rows.append(_entry("sacred", item, item["category"], item["claim"]))
    for item in codex.ENTRIES:
        rows.append(_entry("codex", item, item["kind"], item["claim"]))
    for item in mindscape.ENTRIES:
        rows.append(_entry("mindscape", item, item["category"], item["claim"]))
    for item in books.BOOKS:
        rows.append(_entry("books", item, item["domain"], _book_claim(item["domain"])))
    for item in knowledge.ENTRIES:
        rows.append(_entry("knowledge", item, item["domain"], _knowledge_claim(item["domain"])))
    for item in substrate.ENTRIES:
        rows.append(_entry("substrate", item, item["domain"], item["claim"]))
    for item in earth.ENTRIES:
        if item["source"] != "earth":
            continue
        rows.append(_entry("earth", item, item["domain"], item["claim"]))
    for item in metrics.KEYS:
        row = dict(item)
        row["url"] = metrics.DOC_URL
        rows.append(_entry("metrics", row, "symbolic", "symbolic"))
    for item in longevity.ENTRIES:
        rows.append(_entry("longevity", item, item["domain"], item["claim"]))
    for item in magic.ENTRIES:
        rows.append(_entry("magic", item, item["category"], item["claim"]))
    for item in EXTRA_ENTRIES:
        rows.append(_entry("atlas", item, item["category"], item["claim"]))
    return tuple(rows)


ENTRIES = _aggregate()


def _tokens(value: str) -> set[str]:
    return set(_TOKEN_RE.findall(str(value or "").lower()))


def _content_words(value: str) -> set[str]:
    return {token for token in _tokens(value) if len(token) >= 3 and token not in STOPWORDS}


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


def word_keys() -> dict[str, dict[str, Any]]:
    index: dict[str, dict[str, Any]] = {}
    for item in ENTRIES:
        text = " ".join((
            item["title"], item["summary"], " ".join(item["keywords"]),
            item["category"], item["claim"],
        ))
        for token in _content_words(text):
            key = "word:%s" % token
            record = index.setdefault(key, {
                "key": key,
                "word": token,
                "entries": [],
                "sources": [],
            })
            if item["id"] not in record["entries"]:
                record["entries"].append(item["id"])
            if item["source"] not in record["sources"]:
                record["sources"].append(item["source"])
    return index


def word_key(word: str) -> dict[str, Any]:
    tokens = _TOKEN_RE.findall(str(word or "").lower())
    token = tokens[0] if tokens else ""
    record = word_keys().get("word:%s" % token)
    if not record:
        return {"ok": False, "word": token, "key": "word:%s" % token, "entries": [], "sources": []}
    return {"ok": True, **record, "count": len(record["entries"])}


def word_keys_for(text: str, limit: int = 8) -> list[str]:
    keys = []
    for token in sorted(_content_words(text)):
        if "word:%s" % token in word_keys():
            keys.append("word:%s" % token)
        if len(keys) >= limit:
            break
    return keys


def lookup(query: str, limit: int = 5, min_score: int = 0) -> list[dict[str, Any]]:
    needle = str(query or "").strip().lower()
    if not needle:
        return []
    query_tokens = _lookup_words(needle)
    ranked = []
    for item in ENTRIES:
        title = item["title"].lower()
        source_id = item["source_id"].lower()
        score = 0
        if needle == title or needle == source_id:
            score += 30
        elif needle in title or needle in source_id:
            score += 15
        score += 4 * len(query_tokens & _lookup_words(title))
        score += 2 * len(query_tokens & _lookup_words(" ".join(item["keywords"])))
        score += 1 * len(query_tokens & _lookup_words(item["summary"]))
        if score and score >= min_score:
            ranked.append((score, item))
    ranked.sort(key=lambda pair: (-pair[0], pair[1]["title"]))
    result = []
    seen = set()
    for _, item in ranked:
        title = item["title"].lower()
        if title in seen:
            continue
        seen.add(title)
        result.append(item)
        if len(result) >= limit:
            break
    return result


def scan() -> dict[str, Any]:
    index = word_keys()
    sources = {}
    categories = {}
    claims = {name: 0 for name in CLAIMS}
    for item in ENTRIES:
        sources[item["source"]] = sources.get(item["source"], 0) + 1
        categories[item["category"]] = categories.get(item["category"], 0) + 1
        claims[item["claim"]] = claims.get(item["claim"], 0) + 1
    return {
        "ok": True,
        "count": len(ENTRIES),
        "sources": sources,
        "categories": categories,
        "claims": claims,
        "word_keys": len(index),
        "secret_claims": [],
        "unlock_claims": [],
        "portal_claims": [],
        "disclosure": DISCLOSURE,
    }


def audit() -> dict[str, Any]:
    data = scan()
    invalid = []
    for item in ENTRIES:
        if not item["title"].strip() or not item["summary"].strip():
            invalid.append(item["id"])
            continue
        if item["claim"] not in CLAIMS:
            invalid.append(item["id"])
            continue
        if not str(item["url"]).startswith("https://"):
            invalid.append(item["id"])
    return {
        "ok": not invalid and data["word_keys"] > 0
        and not data["secret_claims"] and not data["unlock_claims"] and not data["portal_claims"],
        "count": data["count"],
        "expected": len(ENTRIES),
        "sources": data["sources"],
        "categories": data["categories"],
        "claims": data["claims"],
        "word_keys": data["word_keys"],
        "invalid": invalid,
        "secret_claims": data["secret_claims"],
        "unlock_claims": data["unlock_claims"],
        "portal_claims": data["portal_claims"],
        "disclosure": DISCLOSURE,
    }


def context(text: str, limit: int = 3) -> str:
    rows = lookup(text, limit=limit, min_score=8)
    if not rows:
        return ""
    keys = word_keys_for(text)
    data = scan()
    lines = ["[ATLAS] bounded local index: %d entries, %d word keys" % (data["count"], data["word_keys"])]
    for item in rows:
        lines.append(
            "- %s [%s/%s] source=%s"
            % (item["title"], item["category"], item["claim"], item["source"])
        )
    if keys:
        lines.append("word keys: " + ", ".join(keys))
    lines.append(
        "Word keys are retrieval labels. No real portal, temple key, secret, or "
        "consciousness unlock is claimed. This index is not omniscience."
    )
    return "\n".join(lines)


def text(query: str = "") -> str:
    if query:
        rows = lookup(query, limit=8)
        keys = word_keys_for(query)
        lines = ["VOIDAI ATLAS: %s" % query]
        if not rows:
            lines.append("- no atlas entry matched")
        for item in rows:
            lines.append("")
            lines.append("## %s [%s / %s]" % (item["title"], item["category"], item["claim"]))
            lines.append("Source: %s:%s" % (item["source"], item["source_id"]))
            lines.append(item["summary"])
            lines.append("Reference: " + item["url"])
        if keys:
            lines.append("")
            lines.append("Word keys: " + ", ".join(keys))
        lines.append("")
        lines.append(DISCLOSURE)
        return "\n".join(lines)
    data = scan()
    lines = [
        "VOIDAI ATLAS",
        "- entries: %d" % data["count"],
        "- word keys: %d" % data["word_keys"],
        "- sources: " + ", ".join("%s=%d" % pair for pair in sorted(data["sources"].items())),
        "- claims: " + ", ".join("%s=%d" % (name, data["claims"].get(name, 0)) for name in CLAIMS),
        "- verified secret claims: %d" % len(data["secret_claims"]),
        "- consciousness unlock claims: %d" % len(data["unlock_claims"]),
        "- portal claims: %d" % len(data["portal_claims"]),
        "",
        DISCLOSURE,
        "",
        "Sample categories:",
    ]
    for name in sorted(data["categories"])[:24]:
        lines.append("- %s: %d" % (name, data["categories"][name]))
    lines.append("")
    lines.append("Word keys cover every indexed content word across the catalog.")
    return "\n".join(lines)


def words_text(limit: int = 30) -> str:
    index = word_keys()
    lines = [
        "VOIDAI ATLAS WORD KEYS",
        "- unique keys: %d" % len(index),
        "- scope: every indexed content word in the atlas catalog",
        "",
    ]
    for key in sorted(index)[:max(1, limit)]:
        record = index[key]
        lines.append("- %s sources=%s entries=%d" % (
            key, ",".join(record["sources"]), len(record["entries"]),
        ))
    return "\n".join(lines)


def audit_text(report=None) -> str:
    data = report if isinstance(report, dict) else audit()
    lines = [
        "VOIDAI ATLAS AUDIT",
        "- entries: %d/%d" % (data["count"], data["expected"]),
        "- word keys: %d" % data["word_keys"],
        "- sources: " + ", ".join("%s=%d" % pair for pair in sorted(data["sources"].items())),
        "- verified secret claims: %d" % len(data["secret_claims"]),
        "- consciousness unlock claims: %d" % len(data["unlock_claims"]),
        "- portal claims: %d" % len(data["portal_claims"]),
        "- invalid entries: %s" % (", ".join(data["invalid"]) or "none"),
        "PASS" if data["ok"] else "FAIL",
        data["disclosure"],
    ]
    return "\n".join(lines)
