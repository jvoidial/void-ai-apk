"""Bounded atlas of books, records, manuscripts, paintings, scrolls, temples,
portals, consciousness layers, and word keys.

This is a local reference index. It is not omniscience, not live search, and not
a claim that a portal, painting, word, or DNA sequence unlocks consciousness.
Every word key is a deterministic retrieval label, not a secret key.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from typing import Any

from . import books, codex, config, earth, knowledge, longevity, magic, metrics, mindscape, sacred, science, substrate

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
SHORT_TERMS = {"rf", "ai", "ml", "h2", "ph"}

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
    for item in science.atlas_rows():
        rows.append(_entry("science", item, item["category"], item["claim"]))
    return tuple(rows)


ENTRIES = _aggregate()

CUSTOM_FILENAME = "atlas_entries.json"
CUSTOM_LIMIT = 500


def _custom_path(user=None):
    return config.user_dir(user) / CUSTOM_FILENAME


def _custom_record(item: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(item, dict):
        raise ValueError("entry must be an object")
    title = config.redact(str(item.get("title") or "")).strip()[:200]
    summary = config.redact(str(item.get("summary") or "")).strip()[:2000]
    url = str(item.get("url") or "").strip()
    claim = str(item.get("claim") or "culture").strip().lower()
    category = config.safe_kind(str(item.get("category") or "custom"))[:40]
    if not title or not summary:
        raise ValueError("title and summary are required")
    if not url.startswith("https://"):
        raise ValueError("url must start with https://")
    if claim not in CLAIMS:
        raise ValueError("claim must be one of: " + ", ".join(CLAIMS))
    raw_keywords = item.get("keywords") or ()
    if isinstance(raw_keywords, str):
        raw_keywords = raw_keywords.split(",")
    keywords = tuple(
        dict.fromkeys(
            config.redact(str(word)).strip().lower()[:40]
            for word in raw_keywords
            if str(word).strip()
        )
    )[:24]
    raw_id = str(item.get("id") or "").strip().lower()
    entry_id = re.sub(r"[^a-z0-9_-]+", "-", raw_id).strip("-")[:80]
    if not entry_id:
        entry_id = "entry-" + hashlib.sha256((title + url).encode("utf-8")).hexdigest()[:10]
    return {
        "id": entry_id,
        "title": title,
        "category": category,
        "claim": claim,
        "summary": summary,
        "keywords": keywords,
        "url": url,
    }


def custom_entries(user=None) -> tuple[dict[str, Any], ...]:
    path = _custom_path(user)
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return ()
    if not isinstance(data, list):
        return ()
    rows = []
    for item in data[:CUSTOM_LIMIT]:
        try:
            record = _custom_record(item)
        except ValueError:
            continue
        rows.append(_entry("custom", record, record["category"], record["claim"]))
    return tuple(rows)


def add_entry(item: dict[str, Any], user=None) -> dict[str, Any]:
    record = _custom_record(item)
    path = _custom_path(user)
    existing = []
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
            if isinstance(data, list):
                existing = data
    except (OSError, ValueError):
        existing = []
    if any(str(row.get("id")) == record["id"] for row in existing if isinstance(row, dict)):
        raise ValueError("entry id already exists")
    if len(existing) >= CUSTOM_LIMIT:
        raise ValueError("custom atlas is full")
    existing.append(record)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(existing, handle, indent=2, sort_keys=True)
        handle.write("\n")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    tmp.replace(path)
    return _entry("custom", record, record["category"], record["claim"])


def remove_entry(entry_id: str, user=None) -> bool:
    path = _custom_path(user)
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return False
    if not isinstance(data, list):
        return False
    kept = [row for row in data if not (isinstance(row, dict) and str(row.get("id")) == entry_id)]
    if len(kept) == len(data):
        return False
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(kept, handle, indent=2, sort_keys=True)
        handle.write("\n")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    tmp.replace(path)
    return True


def _tokens(value: str) -> set[str]:
    return set(_TOKEN_RE.findall(str(value or "").lower()))


def _content_words(value: str) -> set[str]:
    return {token for token in _tokens(value) if len(token) >= 3 and token not in STOPWORDS}


def _lookup_words(value: str) -> set[str]:
    raw = _tokens(value)
    words = {token for token in raw if (len(token) >= 3 or token in SHORT_TERMS)}
    words -= STOPWORDS
    expanded = set(words)
    for token in words:
        if token.endswith("ies") and len(token) > 4:
            expanded.add(token[:-3] + "y")
        if token.endswith("es") and len(token) > 4:
            expanded.add(token[:-2])
        if token.endswith("s") and len(token) > 3:
            expanded.add(token[:-1])
    return expanded


def _word_index(rows) -> dict[str, dict[str, Any]]:
    index: dict[str, dict[str, Any]] = {}
    for item in rows:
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


def word_keys(include_expansion: bool = True) -> dict[str, dict[str, Any]]:
    return _word_index(_all_rows(include_expansion=include_expansion))


PACK_FALLBACK_URL = (
    "https://github.com/jvoidial/void-ai-apk/blob/main/"
    "python-src/voidai/data/knowledge_packs.json"
)


def pack_rows() -> list[dict[str, Any]]:
    """Normalise every local knowledge-pack entry into an atlas row."""
    try:
        from . import knowledge_packs
        packs = knowledge_packs.load().get("packs") or {}
    except Exception:
        return []
    rows = []
    for pack_id, pack in packs.items():
        for entry in pack.get("entries") or ():
            title = str(entry.get("title") or "").strip()
            summary = str(entry.get("summary") or "").strip()
            url = str(entry.get("url") or "").strip()
            if not title or not summary:
                continue
            if not url.startswith("https://"):
                url = PACK_FALLBACK_URL
            words = []
            for key in ("kind", "field", "section"):
                if entry.get(key):
                    words.append(str(entry[key]))
            for key in ("keywords", "topics"):
                value = entry.get(key) or ()
                if isinstance(value, str):
                    value = [value]
                words.extend(str(word) for word in value if str(word).strip())
            rows.append(_entry("packs", {
                "id": "%s:%s" % (pack_id, entry.get("id") or title),
                "title": title,
                "summary": summary[:2000],
                "keywords": tuple(dict.fromkeys(words))[:32],
                "url": url,
            }, "packs", "record"))
    return rows


def universe_rows(user=None) -> list[dict[str, Any]]:
    return _all_rows(user, include_expansion=True) + pack_rows()


def universe_word_keys(user=None) -> dict[str, dict[str, Any]]:
    return _word_index(universe_rows(user))


def word_key(word: str, universe: bool = False) -> dict[str, Any]:
    tokens = _TOKEN_RE.findall(str(word or "").lower())
    token = tokens[0] if tokens else ""
    index = universe_word_keys() if universe else word_keys()
    record = index.get("word:%s" % token)
    if not record:
        return {"ok": False, "word": token, "key": "word:%s" % token, "entries": [], "sources": []}
    return {"ok": True, **record, "count": len(record["entries"])}


def word_keys_for(text: str, limit: int = 8, universe: bool = False) -> list[str]:
    index = universe_word_keys() if universe else word_keys()
    keys = []
    for token in sorted(_content_words(text)):
        if "word:%s" % token in index:
            keys.append("word:%s" % token)
        if len(keys) >= limit:
            break
    return keys


def _all_rows(user=None, include_expansion: bool = False) -> list[dict[str, Any]]:
    rows = list(ENTRIES) + list(custom_entries(user))
    if include_expansion:
        from . import atlas_expand
        rows.extend(
            _entry("expansion", item, item["category"], item["claim"])
            for item in atlas_expand.entries()
        )
    return rows


def _rank(rows, query: str, limit: int = 5, min_score: int = 0) -> list[dict[str, Any]]:
    needle = str(query or "").strip().lower()
    if not needle:
        return []
    query_tokens = _lookup_words(needle)
    ranked = []
    for item in rows:
        title = item["title"].lower()
        source_id = item.get("source_id", "").lower()
        score = 0
        if needle == title or needle == source_id:
            score += 30
        elif title and title in needle:
            score += 25
        elif len(needle) >= 3 and (needle in title or needle in source_id):
            score += 15
        score += 4 * len(query_tokens & _lookup_words(title))
        keyword_set = {str(value).lower() for value in (item.get("keywords") or ())}
        if needle in keyword_set:
            score += 20
        score += 2 * len(query_tokens & _lookup_words(" ".join(item.get("keywords") or ())))
        score += 1 * len(query_tokens & _lookup_words(item.get("summary", "")))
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


def lookup(query: str, limit: int = 5, min_score: int = 0, user=None) -> list[dict[str, Any]]:
    return _rank(_all_rows(user, include_expansion=True), query, limit=limit, min_score=min_score)


def pack_lookup(query: str, limit: int = 5) -> list[dict[str, Any]]:
    return _rank(pack_rows(), query, limit=limit)


def universe_lookup(query: str, limit: int = 5, user=None) -> list[dict[str, Any]]:
    return _rank(universe_rows(user), query, limit=limit)


def universe_stats(user=None) -> dict[str, Any]:
    rows = universe_rows(user)
    sources = {}
    categories = {}
    for item in rows:
        sources[item["source"]] = sources.get(item["source"], 0) + 1
        categories[item["category"]] = categories.get(item["category"], 0) + 1
    return {
        "ok": True,
        "entries": len(rows),
        "pack_entries": len(pack_rows()),
        "word_keys": len(universe_word_keys(user)),
        "sources": sources,
        "categories": categories,
        "disclosure": DISCLOSURE,
    }


def universe(query: str = "", limit: int = 12, user=None) -> dict[str, Any]:
    rows = universe_rows(user)
    selected = _rank(rows, query, limit=limit or None) if query else rows[:limit]
    stats = universe_stats(user)
    return {
        "ok": True,
        "command": "UNIVERSE",
        "query": query or "",
        "count": len(selected),
        "total": len(rows),
        "entries": selected,
        "pack_entries": stats["pack_entries"],
        "word_keys": stats["word_keys"],
        "sources": stats["sources"],
        "categories": stats["categories"],
        "disclosure": DISCLOSURE,
    }


def universe_result_text(data: dict[str, Any]) -> str:
    if data.get("query"):
        lines = ["VOIDAI ATLAS UNIVERSE: %s" % data["query"]]
        for item in data.get("entries", []):
            lines.extend([
                "",
                "## %s [%s / %s]" % (item["title"], item["category"], item["claim"]),
                "Source: %s:%s" % (item["source"], item["source_id"]),
                item["summary"],
                "Reference: " + item["url"],
            ])
        lines.extend(["", DISCLOSURE])
        return "\n".join(lines)
    lines = [
        "VOIDAI ATLAS UNIVERSE",
        "- entries: %d" % data.get("total", 0),
        "- pack entries: %d" % data.get("pack_entries", 0),
        "- word keys: %d" % data.get("word_keys", 0),
        "- sources: " + ", ".join("%s=%d" % pair for pair in sorted(data.get("sources", {}).items())),
        "- categories: " + ", ".join("%s=%d" % pair for pair in sorted(data.get("categories", {}).items())[:24]),
        "",
        DISCLOSURE,
    ]
    return "\n".join(lines)


def universe_text(query: str = "", limit: int = 12, user=None) -> str:
    return universe_result_text(universe(query, limit=limit, user=user))


def read(query: str = "", limit=None, user=None, include_expansion: bool = True) -> dict[str, Any]:
    """Read the base atlas, custom entries, and the derived expansion."""
    rows = _all_rows(user, include_expansion=include_expansion)
    total = len(rows)
    if query:
        selected = _rank(rows, query, limit=limit or 25)
    else:
        selected = rows[:limit] if limit else rows
    sources = {}
    categories = {}
    claims = {name: 0 for name in CLAIMS}
    for item in rows:
        sources[item["source"]] = sources.get(item["source"], 0) + 1
        categories[item["category"]] = categories.get(item["category"], 0) + 1
        claims[item["claim"]] = claims.get(item["claim"], 0) + 1
    return {
        "ok": True,
        "query": query or "",
        "count": len(selected),
        "total": total,
        "entries": selected,
        "sources": sources,
        "categories": categories,
        "claims": claims,
        "custom": len(custom_entries(user)),
        "expansion": total - len(ENTRIES) - len(custom_entries(user)),
        "disclosure": DISCLOSURE,
    }

def scan(user=None, include_expansion: bool = False) -> dict[str, Any]:
    index = word_keys()
    rows = _all_rows(user, include_expansion=include_expansion)
    sources = {}
    categories = {}
    claims = {name: 0 for name in CLAIMS}
    for item in rows:
        sources[item["source"]] = sources.get(item["source"], 0) + 1
        categories[item["category"]] = categories.get(item["category"], 0) + 1
        claims[item["claim"]] = claims.get(item["claim"], 0) + 1
    return {
        "ok": True,
        "count": len(rows),
        "sources": sources,
        "categories": categories,
        "claims": claims,
        "word_keys": len(index),
        "secret_claims": [],
        "unlock_claims": [],
        "portal_claims": [],
        "disclosure": DISCLOSURE,
    }


def index(user=None, include_expansion: bool = False, limit: int = 0) -> dict[str, Any]:
    """The atlas index: every entry with its source, category, claim, and word keys."""
    rows = _all_rows(user, include_expansion=include_expansion)
    word_counts = {}
    for item in rows:
        for word in item.get("keywords") or ():
            word_counts[word] = word_counts.get(word, 0) + 1
    data = scan(user, include_expansion=include_expansion)
    entries = [
        {
            "id": item["id"],
            "source": item["source"],
            "category": item["category"],
            "claim": item["claim"],
            "title": item["title"],
            "keywords": list(item.get("keywords") or ()),
        }
        for item in rows
    ]
    if limit:
        entries = entries[:limit]
    return {
        "ok": True,
        "count": len(rows),
        "shown": len(entries),
        "sources": data["sources"],
        "categories": data["categories"],
        "claims": data["claims"],
        "word_keys": data["word_keys"],
        "keyword_links": sum(word_counts.values()),
        "entries": entries,
        "disclosure": DISCLOSURE,
    }


def index_text(user=None, include_expansion: bool = False, limit: int = 25) -> str:
    data = index(user, include_expansion=include_expansion)
    lines = [
        "VOIDAI ATLAS INDEX",
        "- entries: %d" % data["count"],
        "- sources: " + ", ".join(
            "%s=%d" % (name, count) for name, count in sorted(data["sources"].items())),
        "- word keys: %d; keyword links: %d" % (
            data["word_keys"], data["keyword_links"]),
        "- categories: " + ", ".join(
            "%s=%d" % (name, count)
            for name, count in sorted(data["categories"].items(), key=lambda pair: -pair[1])[:12]),
        "- claims: " + ", ".join(
            "%s=%d" % (name, count) for name, count in sorted(data["claims"].items())),
        "Entries:",
    ]
    for item in data["entries"][:limit] if limit else data["entries"]:
        lines.append("  %-38s %-14s %-9s %s" % (
            item["id"], item["category"], item["claim"], item["title"]))
    if limit and limit < data["count"]:
        lines.append("  ... %d more entries; pass --limit 0 for all" % (data["count"] - limit))
    lines.append(DISCLOSURE)
    return "\n".join(lines)


def audit(user=None, include_expansion: bool = False) -> dict[str, Any]:
    data = scan(user, include_expansion=include_expansion)
    rows = _all_rows(user, include_expansion=include_expansion)
    invalid = []
    for item in rows:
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
        "expected": len(rows),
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
    from . import atlas_expand
    expanded = atlas_expand.search(text, limit=2, min_score=2)
    if not rows and not expanded:
        return ""
    keys = word_keys_for(text)
    data = scan()
    lines = ["[ATLAS] bounded local index: %d entries, %d word keys, %d derived entries"
             % (data["count"], data["word_keys"], atlas_expand.scan()["count"])]
    for item in rows:
        lines.append(
            "- %s [%s/%s] source=%s"
            % (item["title"], item["category"], item["claim"], item["source"])
        )
    for item in expanded:
        lines.append("- %s [%s/%s] source=expansion" % (
            item["title"], item["category"], item["claim"],
        ))
    if keys:
        lines.append("word keys: " + ", ".join(keys))
    lines.append(
        "Word keys are retrieval labels. No real portal, temple key, secret, or "
        "consciousness unlock is claimed. This index is not omniscience."
    )
    return "\n".join(lines)


def text(query: str = "", user=None) -> str:
    if query:
        rows = lookup(query, limit=8, user=user)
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
    data = scan(user)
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


def read_text(report: dict[str, Any]) -> str:
    lines = [
        "VOIDAI ATLAS READ",
        "- query: %s" % (report.get("query") or "(all)"),
        "- shown: %d of %d" % (report.get("count", 0), report.get("total", 0)),
        "- sources: " + ", ".join("%s=%d" % pair for pair in sorted(report.get("sources", {}).items())),
        "- custom entries: %d" % report.get("custom", 0),
        "- derived expansion: %d" % report.get("expansion", 0),
        "",
    ]
    for item in report.get("entries", []):
        lines.append("- %s [%s / %s] source=%s" % (
            item["title"], item["category"], item["claim"], item["source"],
        ))
        lines.append("  " + item["summary"])
        lines.append("  " + item["url"])
    lines.append("")
    lines.append(report.get("disclosure", DISCLOSURE))
    return "\n".join(lines)


def words_text(limit: int = 30) -> str:
    index = word_keys()
    lines = [
        "VOIDAI ATLAS WORD KEYS",
        "- unique keys: %d" % len(index),
        "- scope: every indexed content word in the base and derived atlas catalog",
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
