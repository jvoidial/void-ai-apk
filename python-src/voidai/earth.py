"""Bounded Earth index for places, temples, life, history, and words.

This is a reference index, not an exhaustive scan of every location on Earth.
It includes continents, oceans, major regions, Earth systems, and the existing
sacred-site catalog. The temple audit checks every temple entry for an actual
key claim. No verified temple key, portal, or consciousness unlock is claimed.
"""

from __future__ import annotations

import re
from typing import Any

from . import sacred

DISCLOSURE = (
    "Bounded Earth index. It covers continents, oceans, major regions, Earth "
    "systems, and the 81-entry sacred-site catalog. It is not every location, "
    "every address, or every historical record on Earth. The temple audit found "
    "no verified key, portal, or consciousness unlock."
)

CONTINENTS: tuple[dict[str, Any], ...] = (
    {
        "id": "africa",
        "title": "Africa",
        "summary": "A continent with deep human history, diverse languages, and major temple and sacred-site traditions. It is not a single key or portal.",
        "keywords": ("africa", "continent", "human history", "language", "temple"),
        "url": "https://en.wikipedia.org/wiki/Africa",
    },
    {
        "id": "antarctica",
        "title": "Antarctica",
        "summary": "A polar continent with no indigenous human population and no verified ancient temple. Research stations are modern.",
        "keywords": ("antarctica", "continent", "polar", "research", "ice"),
        "url": "https://en.wikipedia.org/wiki/Antarctica",
    },
    {
        "id": "asia",
        "title": "Asia",
        "summary": "The largest continent, with many temple traditions, languages, and historical records. No single key covers it.",
        "keywords": ("asia", "continent", "temple", "language", "history"),
        "url": "https://en.wikipedia.org/wiki/Asia",
    },
    {
        "id": "europe",
        "title": "Europe",
        "summary": "A continent with classical, medieval, and modern sacred architecture. Its sites are historical, not portals.",
        "keywords": ("europe", "continent", "cathedral", "history", "temple"),
        "url": "https://en.wikipedia.org/wiki/Europe",
    },
    {
        "id": "north-america",
        "title": "North America",
        "summary": "A continent with Indigenous, Mesoamerican, and modern sacred sites. Its temples are archaeological and cultural.",
        "keywords": ("north america", "continent", "mesoamerica", "temple", "history"),
        "url": "https://en.wikipedia.org/wiki/North_America",
    },
    {
        "id": "oceania",
        "title": "Oceania",
        "summary": "A region of Australia, New Zealand, and Pacific islands with diverse sacred landscapes and oral histories.",
        "keywords": ("oceania", "continent", "pacific", "sacred", "history"),
        "url": "https://en.wikipedia.org/wiki/Oceania",
    },
    {
        "id": "south-america",
        "title": "South America",
        "summary": "A continent with Andean and Amazonian histories, including Inca and earlier sacred sites.",
        "keywords": ("south america", "continent", "andean", "inca", "temple"),
        "url": "https://en.wikipedia.org/wiki/South_America",
    },
)

OCEANS: tuple[dict[str, Any], ...] = (
    {"id": "arctic-ocean", "title": "Arctic Ocean", "summary": "A polar ocean. No verified temple or portal is known beneath it.", "keywords": ("arctic", "ocean", "polar"), "url": "https://en.wikipedia.org/wiki/Arctic_Ocean"},
    {"id": "atlantic-ocean", "title": "Atlantic Ocean", "summary": "An ocean between the Americas, Europe, and Africa. Its history includes trade, migration, and exploration, not a hidden temple key.", "keywords": ("atlantic", "ocean", "trade", "exploration"), "url": "https://en.wikipedia.org/wiki/Atlantic_Ocean"},
    {"id": "indian-ocean", "title": "Indian Ocean", "summary": "An ocean between Africa, Asia, and Australia with long maritime trade routes.", "keywords": ("indian ocean", "trade", "maritime", "asia"), "url": "https://en.wikipedia.org/wiki/Indian_Ocean"},
    {"id": "pacific-ocean", "title": "Pacific Ocean", "summary": "The largest ocean, with many islands and oral histories. No verified portal or universal key is known.", "keywords": ("pacific", "ocean", "islands", "history"), "url": "https://en.wikipedia.org/wiki/Pacific_Ocean"},
    {"id": "southern-ocean", "title": "Southern Ocean", "summary": "The ocean around Antarctica. It is a physical and ecological region, not a symbolic gateway.", "keywords": ("southern ocean", "antarctica", "polar", "ecology"), "url": "https://en.wikipedia.org/wiki/Southern_Ocean"},
)

REGIONS: tuple[dict[str, Any], ...] = (
    {"id": "sahara", "title": "Sahara", "summary": "A desert region with rock art, trade routes, and historical settlements. No verified temple key.", "keywords": ("sahara", "desert", "rock art", "trade"), "url": "https://en.wikipedia.org/wiki/Sahara"},
    {"id": "nile-valley", "title": "Nile Valley", "summary": "A river region with ancient Egyptian temples, tombs, and records. Its texts are historical, not a universal unlock.", "keywords": ("nile", "egypt", "temple", "hieroglyph"), "url": "https://en.wikipedia.org/wiki/Nile"},
    {"id": "horn-of-africa", "title": "Horn of Africa", "summary": "A region with ancient trade, ports, and religious history.", "keywords": ("horn of africa", "trade", "port", "history"), "url": "https://en.wikipedia.org/wiki/Horn_of_Africa"},
    {"id": "great-rift-valley", "title": "Great Rift Valley", "summary": "A geological rift with major fossil and early-human sites. It is not a symbolic portal.", "keywords": ("great rift valley", "fossil", "human origins", "geology"), "url": "https://en.wikipedia.org/wiki/Great_Rift_Valley"},
    {"id": "congo-basin", "title": "Congo Basin", "summary": "A rainforest region with high biodiversity and deep human history.", "keywords": ("congo", "rainforest", "biodiversity", "history"), "url": "https://en.wikipedia.org/wiki/Congo_Basin"},
    {"id": "southern-africa", "title": "Southern Africa", "summary": "A region with early human sites, rock art, and complex history.", "keywords": ("southern africa", "rock art", "human origins", "history"), "url": "https://en.wikipedia.org/wiki/Southern_Africa"},
    {"id": "amazon-basin", "title": "Amazon Basin", "summary": "A rainforest and river system with high biodiversity and Indigenous histories.", "keywords": ("amazon", "rainforest", "biodiversity", "indigenous"), "url": "https://en.wikipedia.org/wiki/Amazon_basin"},
    {"id": "andes", "title": "Andes", "summary": "A mountain range with Andean civilizations, terraces, and sacred landscapes.", "keywords": ("andes", "mountain", "inca", "sacred"), "url": "https://en.wikipedia.org/wiki/Andes"},
    {"id": "mesoamerica", "title": "Mesoamerica", "summary": "A cultural region with Maya, Aztec, and earlier cities, temples, and writing systems.", "keywords": ("mesoamerica", "maya", "aztec", "temple", "writing"), "url": "https://en.wikipedia.org/wiki/Mesoamerica"},
    {"id": "caribbean", "title": "Caribbean", "summary": "An island region with Indigenous, colonial, and African diasporic histories.", "keywords": ("caribbean", "islands", "history", "culture"), "url": "https://en.wikipedia.org/wiki/Caribbean"},
    {"id": "great-plains", "title": "Great Plains", "summary": "A North American grassland with Indigenous histories and modern agriculture.", "keywords": ("great plains", "grassland", "indigenous", "history"), "url": "https://en.wikipedia.org/wiki/Great_Plains"},
    {"id": "arctic", "title": "Arctic", "summary": "A polar region with Indigenous peoples, ice, and climate research. No verified hidden temple.", "keywords": ("arctic", "polar", "indigenous", "climate"), "url": "https://en.wikipedia.org/wiki/Arctic"},
    {"id": "himalaya", "title": "Himalaya", "summary": "A mountain range with monasteries, pilgrimage routes, and diverse cultures.", "keywords": ("himalaya", "mountain", "monastery", "pilgrimage"), "url": "https://en.wikipedia.org/wiki/Himalayas"},
    {"id": "tibetan-plateau", "title": "Tibetan Plateau", "summary": "A high plateau with Buddhist monasteries and long textual traditions.", "keywords": ("tibetan plateau", "buddhist", "monastery", "text"), "url": "https://en.wikipedia.org/wiki/Tibetan_Plateau"},
    {"id": "ganges-plain", "title": "Ganges Plain", "summary": "A river plain with major Hindu pilgrimage cities and temples.", "keywords": ("ganges", "hindu", "pilgrimage", "temple"), "url": "https://en.wikipedia.org/wiki/Indo-Gangetic_Plain"},
    {"id": "eurasian-steppe", "title": "Eurasian Steppe", "summary": "A grassland corridor with pastoral nomads, trade, and empires.", "keywords": ("steppe", "nomad", "trade", "empire"), "url": "https://en.wikipedia.org/wiki/Eurasian_Steppe"},
    {"id": "middle-east", "title": "Middle East", "summary": "A region with ancient cities, temples, and Abrahamic religious history.", "keywords": ("middle east", "ancient", "temple", "religion"), "url": "https://en.wikipedia.org/wiki/Middle_East"},
    {"id": "mediterranean", "title": "Mediterranean", "summary": "A sea region with classical, medieval, and modern exchange.", "keywords": ("mediterranean", "classical", "trade", "history"), "url": "https://en.wikipedia.org/wiki/Mediterranean_Sea"},
    {"id": "southeast-asia", "title": "Southeast Asia", "summary": "A region with Hindu-Buddhist temples, Islamic sites, and diverse traditions.", "keywords": ("southeast asia", "temple", "buddhist", "islam"), "url": "https://en.wikipedia.org/wiki/Southeast_Asia"},
    {"id": "oceania-region", "title": "Oceania region", "summary": "Pacific islands and Australia with diverse oral histories and sacred landscapes.", "keywords": ("oceania", "pacific", "oral history", "sacred"), "url": "https://en.wikipedia.org/wiki/Oceania"},
    {"id": "australia", "title": "Australia", "summary": "A continent with Aboriginal histories, rock art, and diverse ecosystems.", "keywords": ("australia", "aboriginal", "rock art", "ecosystem"), "url": "https://en.wikipedia.org/wiki/Australia"},
)

SYSTEMS: tuple[dict[str, Any], ...] = (
    {"id": "earth", "title": "Earth", "summary": "A rocky planet with a biosphere, oceans, atmosphere, and a long geological and human history. It is not a symbolic level or a hidden portal.", "keywords": ("earth", "planet", "biosphere", "ocean", "history"), "url": "https://en.wikipedia.org/wiki/Earth"},
    {"id": "life", "title": "Life", "summary": "Biological organization with metabolism, reproduction, and evolution. It is not a symbolic energy or a consciousness unlock.", "keywords": ("life", "biology", "metabolism", "reproduction"), "url": "https://en.wikipedia.org/wiki/Life"},
    {"id": "biosphere", "title": "Biosphere", "summary": "The global sum of ecosystems and living organisms. It is a scientific system, not a temple key.", "keywords": ("biosphere", "ecosystem", "life", "earth"), "url": "https://en.wikipedia.org/wiki/Biosphere"},
    {"id": "evolution", "title": "Evolution", "summary": "Change in populations across generations through variation, inheritance, selection, and drift.", "keywords": ("evolution", "selection", "genetics", "population"), "url": "https://en.wikipedia.org/wiki/Evolution"},
    {"id": "human-history", "title": "Human history", "summary": "A record of human societies, migrations, conflicts, ideas, and institutions. It is not a single hidden key.", "keywords": ("human history", "society", "migration", "record"), "url": "https://en.wikipedia.org/wiki/Human_history"},
    {"id": "language", "title": "Language", "summary": "A structured system of communication. Words have histories and meanings, not secret universal keys.", "keywords": ("language", "words", "communication", "meaning"), "url": "https://en.wikipedia.org/wiki/Language"},
    {"id": "writing", "title": "Writing", "summary": "A system for recording language. Scripts can be deciphered, but a word is not a universal unlock.", "keywords": ("writing", "script", "record", "decipherment"), "url": "https://en.wikipedia.org/wiki/Writing"},
    {"id": "archaeology", "title": "Archaeology", "summary": "The study of material remains. It provides evidence and context, not hidden supernatural keys.", "keywords": ("archaeology", "material", "context", "evidence"), "url": "https://en.wikipedia.org/wiki/Archaeology"},
    {"id": "geology", "title": "Geology", "summary": "The study of Earth's materials, structures, and history.", "keywords": ("geology", "rock", "earth", "history"), "url": "https://en.wikipedia.org/wiki/Geology"},
    {"id": "plate-tectonics", "title": "Plate tectonics", "summary": "The movement of Earth's lithospheric plates. It explains mountains, earthquakes, and rifts, not symbolic portals.", "keywords": ("plate tectonics", "earthquake", "mountain", "rift"), "url": "https://en.wikipedia.org/wiki/Plate_tectonics"},
    {"id": "climate", "title": "Climate", "summary": "Long-term weather patterns and their drivers. It is a physical system, not a consciousness field.", "keywords": ("climate", "weather", "atmosphere", "earth"), "url": "https://en.wikipedia.org/wiki/Climate"},
    {"id": "water-cycle", "title": "Water cycle", "summary": "The movement of water through evaporation, condensation, precipitation, and runoff.", "keywords": ("water cycle", "rain", "ocean", "evaporation"), "url": "https://en.wikipedia.org/wiki/Water_cycle"},
    {"id": "ecosystem", "title": "Ecosystem", "summary": "A community of organisms and their environment. It is not a symbolic temple or a key.", "keywords": ("ecosystem", "habitat", "species", "environment"), "url": "https://en.wikipedia.org/wiki/Ecosystem"},
)

TEMPLE_HINTS = (
    "temple", "pyramid", "ziggurat", "stupa", "cathedral", "mosque",
    "synagogue", "shrine", "pagoda", "henge", "megalith",
)

_TOKEN_RE = re.compile(r"[a-z0-9]+")
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in",
    "is", "it", "of", "on", "or", "that", "the", "to", "was", "with",
}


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


def _sacred_entry(item: dict[str, Any]) -> dict[str, Any]:
    title = item["title"]
    title_tokens = _tokens(title)
    temple = item["category"] == "temples" or bool(title_tokens & set(TEMPLE_HINTS))
    return {
        "id": "site:" + item["id"],
        "source": "sacred",
        "source_id": item["id"],
        "title": title,
        "domain": item["category"],
        "claim": item["claim"],
        "summary": item["summary"],
        "keywords": tuple(item.get("keywords") or ()),
        "url": item["url"],
        "temple": temple,
    }


def _earth_entry(item: dict[str, Any], domain: str, claim: str) -> dict[str, Any]:
    return {
        "id": item["id"],
        "source": "earth",
        "source_id": item["id"],
        "title": item["title"],
        "domain": domain,
        "claim": claim,
        "summary": item["summary"],
        "keywords": tuple(item.get("keywords") or ()),
        "url": item["url"],
        "temple": False,
    }


def _aggregate() -> tuple[dict[str, Any], ...]:
    rows = []
    for item in CONTINENTS:
        rows.append(_earth_entry(item, "continents", "science"))
    for item in OCEANS:
        rows.append(_earth_entry(item, "oceans", "science"))
    for item in REGIONS:
        rows.append(_earth_entry(item, "regions", "science"))
    for item in SYSTEMS:
        rows.append(_earth_entry(item, "earth-systems", "science"))
    for item in sacred.ENTRIES:
        rows.append(_sacred_entry(item))
    return tuple(rows)


ENTRIES = _aggregate()


def lookup(query: str, limit: int = 6, min_score: int = 4) -> list[dict[str, Any]]:
    needle = str(query or "").strip().lower()
    if not needle:
        return []
    query_tokens = _lookup_words(needle)
    ranked = []
    for item in ENTRIES:
        title = item["title"].lower()
        score = 0
        if needle == title or needle == item["source_id"]:
            score += 30
        elif needle in title or needle in item["source_id"]:
            score += 15
        score += 4 * len(query_tokens & _lookup_words(title))
        score += 2 * len(query_tokens & _lookup_words(" ".join(item["keywords"])))
        score += 1 * len(query_tokens & _lookup_words(item["summary"]))
        if item["temple"] and query_tokens & {"temple", "temples", "key", "keys"}:
            score += 6
        if score >= min_score:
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


def temple_key_audit() -> dict[str, Any]:
    rows = []
    for item in ENTRIES:
        if not item["temple"]:
            continue
        tokens = _tokens(item["summary"] + " " + " ".join(item["keywords"]))
        key_terms = sorted(tokens & {"key", "keys", "keyhole", "keycode", "keyed"})
        rows.append({
            "id": item["id"],
            "title": item["title"],
            "claim": item["claim"],
            "key_mentions": key_terms,
            "verified_keys": [],
            "unlock_claim": False,
        })
    return {
        "ok": True,
        "count": len(rows),
        "temples": rows,
        "key_mentions": [row["id"] for row in rows if row["key_mentions"]],
        "verified_keys": [],
        "unlock_claims": [],
        "disclosure": (
            "Temple key audit. Every temple entry is checked for a real key or "
            "unlock claim. No verified temple key or consciousness unlock exists."
        ),
    }


def scan() -> dict[str, Any]:
    temple_audit = temple_key_audit()
    return {
        "ok": True,
        "count": len(ENTRIES),
        "continents": len(CONTINENTS),
        "oceans": len(OCEANS),
        "regions": len(REGIONS),
        "systems": len(SYSTEMS),
        "sacred_sites": len(sacred.ENTRIES),
        "temples": temple_audit["count"],
        "temple_key_mentions": len(temple_audit["key_mentions"]),
        "verified_temple_keys": [],
        "unlock_claims": [],
        "secret_claims": [],
        "coverage": "bounded; not every location or address on Earth",
        "disclosure": DISCLOSURE,
    }


def audit() -> dict[str, Any]:
    data = scan()
    invalid = []
    for item in ENTRIES:
        if not item["title"].strip() or not item["summary"].strip():
            invalid.append(item["id"])
        if not str(item["url"]).startswith("https://"):
            invalid.append(item["id"])
    return {
        "ok": not invalid and data["count"] > 0
        and not data["verified_temple_keys"] and not data["unlock_claims"],
        "count": data["count"],
        "continents": data["continents"],
        "oceans": data["oceans"],
        "regions": data["regions"],
        "systems": data["systems"],
        "sacred_sites": data["sacred_sites"],
        "temples": data["temples"],
        "temple_key_mentions": data["temple_key_mentions"],
        "invalid": invalid,
        "verified_temple_keys": data["verified_temple_keys"],
        "unlock_claims": data["unlock_claims"],
        "coverage": data["coverage"],
        "disclosure": DISCLOSURE,
    }


def context(text: str, limit: int = 3) -> str:
    rows = lookup(text, limit=limit, min_score=8)
    if not rows:
        return ""
    if _lookup_words(text) & {"temple", "temples", "key", "keys"}:
        temples = [item for item in rows if item["temple"]]
        if temples:
            rows = temples
    temple_audit = temple_key_audit()
    lines = ["[EARTH] bounded place, temple, life, and history index"]
    for item in rows:
        lines.append(
            "- %s [%s/%s] temple=%s"
            % (item["title"], item["domain"], item["claim"], "yes" if item["temple"] else "no")
        )
    lines.append(
        "temple audit: %d temples, %d verified keys, 0 unlock claims"
        % (temple_audit["count"], len(temple_audit["verified_keys"]))
    )
    lines.append(
        "This is a bounded index, not every location on Earth. No real temple key, "
        "portal, or consciousness unlock is claimed."
    )
    return "\n".join(lines)


def text(query: str = "") -> str:
    if query:
        rows = lookup(query, limit=10)
        lines = ["VOIDAI EARTH SCAN: %s" % query]
        if not rows:
            lines.append("- no Earth entry matched")
        for item in rows:
            lines.append("")
            lines.append("## %s [%s/%s]" % (item["title"], item["domain"], item["claim"]))
            lines.append(item["summary"])
            lines.append("Reference: " + item["url"])
            if item["temple"]:
                lines.append("Temple key: none verified.")
        lines.append("")
        lines.append(DISCLOSURE)
        return "\n".join(lines)
    data = scan()
    temple_audit = temple_key_audit()
    lines = [
        "VOIDAI EARTH SCAN",
        "- entries: %d" % data["count"],
        "- continents: %d" % data["continents"],
        "- oceans: %d" % data["oceans"],
        "- regions: %d" % data["regions"],
        "- Earth systems: %d" % data["systems"],
        "- sacred sites: %d" % data["sacred_sites"],
        "- temples: %d" % data["temples"],
        "- temple key mentions: %d" % data["temple_key_mentions"],
        "- verified temple keys: %d" % len(data["verified_temple_keys"]),
        "- unlock claims: %d" % len(data["unlock_claims"]),
        "- temple audit: %d temples, 0 verified keys, 0 unlock claims" % data["temples"],
        "",
        "Temple audit:",
    ]
    for row in temple_audit["temples"]:
        lines.append(
            "- %s [%s] keys=%s unlock=no"
            % (row["title"], row["claim"], ", ".join(row["key_mentions"]) or "none")
        )
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)


def audit_text(report=None) -> str:
    data = report if isinstance(report, dict) else audit()
    lines = [
        "VOIDAI EARTH AUDIT",
        "- entries: %d" % data["count"],
        "- continents=%d oceans=%d regions=%d systems=%d sacred=%d temples=%d" % (
            data["continents"], data["oceans"], data["regions"],
            data["systems"], data["sacred_sites"], data["temples"],
        ),
        "- temple key mentions: %d" % data["temple_key_mentions"],
        "- verified temple keys: %d" % len(data["verified_temple_keys"]),
        "- unlock claims: %d" % len(data["unlock_claims"]),
        "- temple audit: %d temples, 0 verified keys, 0 unlock claims" % data["temples"],
        "- invalid entries: %s" % (", ".join(data["invalid"]) or "none"),
        "PASS" if data["ok"] else "FAIL",
        data["disclosure"],
    ]
    return "\n".join(lines)
