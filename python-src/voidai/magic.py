"""Bounded historical timeline of magic, Kabbalah, and ritual traditions.

This is a reference index, not an exhaustive atlas and not a supernatural
claim. Magic is treated as religion, theology, folklore, culture, or stage
illusion. No entry proves a spell, curse, relic, portal, energy, or key has
supernatural power.
"""

from __future__ import annotations

import re
from typing import Any

DISCLOSURE = (
    "Bounded historical and cultural timeline. It is not a complete atlas of every "
    "magical tradition, and no entry proves a spell, curse, relic, portal, energy, "
    "or key has supernatural power. Kabbalah is presented as Jewish theology and "
    "history, not as a magic device. Dates and attributions can be debated."
)

CLAIMS = ("history", "belief", "legend", "fiction", "science", "culture")

ENTRIES: tuple[dict[str, Any], ...] = (
    {
        "id": "heka-egypt",
        "title": "Heka in ancient Egypt",
        "category": "magic",
        "region": "Egypt",
        "period": "c. 3000 BCE-4th century CE",
        "claim": "history",
        "summary": "Heka is ritual and medical power in Egyptian texts. Temple and funerary spells are historical religion, not a verified supernatural effect.",
        "keywords": ("egypt", "heka", "ritual", "medicine", "temple"),
        "url": "https://en.wikipedia.org/wiki/Heka_(deity)",
    },
    {
        "id": "ashipu-mesopotamia",
        "title": "Ashipu and asu in Mesopotamia",
        "category": "magic",
        "region": "Mesopotamia (modern Iraq)",
        "period": "c. 2nd millennium BCE",
        "claim": "history",
        "summary": "Ashipu and asu specialists used incantations, amulets, and healing rituals. The cuneiform record is historical, not a working spell book.",
        "keywords": ("mesopotamia", "iraq", "ashipu", "incantation", "healing"),
        "url": "https://en.wikipedia.org/wiki/Ashipu",
    },
    {
        "id": "mageia-greece",
        "title": "Mageia and goeteia in the Greek world",
        "category": "magic",
        "region": "Greece and the eastern Mediterranean",
        "period": "5th century BCE-4th century CE",
        "claim": "history",
        "summary": "Curse tablets, amulets, and ritual specialists appear in Greek and Roman sources. Mageia was often a contested label, not a settled science.",
        "keywords": ("greece", "greek", "mageia", "goeteia", "curse tablet"),
        "url": "https://en.wikipedia.org/wiki/Mageia",
    },
    {
        "id": "hermetica",
        "title": "Hermetic texts",
        "category": "magic",
        "region": "Hellenistic Egypt",
        "period": "1st-3rd century CE",
        "claim": "history",
        "summary": "The Hermetica combine Greek philosophy, astrology, alchemy, and theurgy. They are historical texts, not a verified route to hidden power.",
        "keywords": ("hermes", "hermetic", "alchemy", "astrology", "theurgy"),
        "url": "https://en.wikipedia.org/wiki/Hermetica",
    },
    {
        "id": "kabbalah",
        "title": "Kabbalah",
        "category": "magic",
        "region": "Southern France and Spain, later Safed",
        "period": "12th-13th century CE; earlier roots",
        "claim": "belief",
        "summary": "Kabbalah is a Jewish mystical tradition. Ein Sof names the infinite divine source; the Sefirot are ten emanations often mapped as the Tree of Life. It is theology and interpretation, not a magic device.",
        "keywords": ("kabbalah", "kabbalistic", "sefirot", "ein sof", "tree of life", "zohar"),
        "url": "https://en.wikipedia.org/wiki/Kabbalah",
    },
    {
        "id": "sefer-yetzirah",
        "title": "Sefer Yetzirah (Book of Formation)",
        "category": "magic",
        "region": "Levant and Italy; provenance debated",
        "period": "early medieval, with earlier roots",
        "claim": "history",
        "summary": "A short Hebrew cosmological text on letters, numbers, and creation. Its date and transmission are debated; it is not a verified key to nature.",
        "keywords": ("sefer yetzirah", "book of formation", "hebrew", "letters", "creation"),
        "url": "https://en.wikipedia.org/wiki/Sefer_Yetzirah",
    },
    {
        "id": "bahir",
        "title": "Sefer ha-Bahir",
        "category": "magic",
        "region": "Provence, southern France",
        "period": "12th century CE",
        "claim": "belief",
        "summary": "An early Kabbalistic text that develops emanations, the Tree of Life, and symbolic readings of scripture. It is a historical theological work.",
        "keywords": ("bahir", "provence", "kabbalah", "emanation", "tree of life"),
        "url": "https://en.wikipedia.org/wiki/Sefer_ha-Bahir",
    },
    {
        "id": "zohar",
        "title": "The Zohar",
        "category": "magic",
        "region": "Castile, Spain",
        "period": "late 13th century CE",
        "claim": "belief",
        "summary": "The central medieval Kabbalistic work, traditionally attributed to Shimon bar Yochai and likely produced by Moses de Leon's circle. It is a layered commentary, not a secret unlock.",
        "keywords": ("zohar", "castile", "spain", "moses de leon", "shimon bar yochai"),
        "url": "https://en.wikipedia.org/wiki/Zohar",
    },
    {
        "id": "lurianic-safed",
        "title": "Lurianic Kabbalah in Safed",
        "category": "magic",
        "region": "Safed, Ottoman Galilee",
        "period": "16th century CE",
        "claim": "belief",
        "summary": "Isaac Luria's school taught tzimtzum (divine contraction), shevirat ha-kelim (breaking of the vessels), and tikkun olam (repair of the world). These are theological concepts.",
        "keywords": ("luria", "safed", "tzimtzum", "tikkun olam", "shevirat ha-kelim"),
        "url": "https://en.wikipedia.org/wiki/Lurianic_Kabbalah",
    },
    {
        "id": "jabir-alchemy",
        "title": "Jabirian alchemy",
        "category": "magic",
        "region": "Islamic world, especially Iraq and Iran",
        "period": "8th-10th century CE",
        "claim": "history",
        "summary": "The Jabirian corpus mixed alchemy, cosmology, and laboratory practice. It contributed techniques to chemistry while retaining symbolic and theological claims.",
        "keywords": ("jabir", "alchemy", "islamic", "chemistry", "corpus"),
        "url": "https://en.wikipedia.org/wiki/Jabir_ibn_Hayyan",
    },
    {
        "id": "chinese-fangshi",
        "title": "Fangshi traditions in China",
        "category": "magic",
        "region": "China",
        "period": "Warring States to Han dynasty",
        "claim": "history",
        "summary": "Fangshi specialists worked with wuxing, divination, elixirs, and ritual. The texts are historical; no elixir is a verified immortality treatment.",
        "keywords": ("china", "fangshi", "wuxing", "elixir", "divination"),
        "url": "https://en.wikipedia.org/wiki/Fangshi",
    },
    {
        "id": "indian-mantra",
        "title": "Mantra and yantra traditions",
        "category": "magic",
        "region": "South Asia",
        "period": "Vedic period to medieval India",
        "claim": "belief",
        "summary": "Mantra recitation and yantra diagrams are ritual and devotional practices in Hindu, Buddhist, and Jain traditions. They are not a measured energy technology.",
        "keywords": ("india", "mantra", "yantra", "ritual", "hindu", "buddhist"),
        "url": "https://en.wikipedia.org/wiki/Mantra",
    },
    {
        "id": "norse-runes",
        "title": "Runic writing and ritual",
        "category": "magic",
        "region": "Scandinavia and Germanic Europe",
        "period": "2nd-11th century CE",
        "claim": "history",
        "summary": "Runes are a writing system with historical ritual uses. Popular claims of runic magic are later interpretation, not a verified effect.",
        "keywords": ("norse", "runes", "scandinavia", "germanic", "writing"),
        "url": "https://en.wikipedia.org/wiki/Runes",
    },
    {
        "id": "ifa-yoruba",
        "title": "Ifá divination",
        "category": "magic",
        "region": "Yoruba-speaking West Africa",
        "period": "long oral tradition; documented from the 19th century",
        "claim": "belief",
        "summary": "Ifá is a divination system with a large oral corpus. It is a living religious and cultural practice, not a proven predictive technology.",
        "keywords": ("ifa", "yoruba", "west africa", "divination", "oral tradition"),
        "url": "https://en.wikipedia.org/wiki/If%C3%A1",
    },
    {
        "id": "maya-calendar",
        "title": "Maya calendar and ritual",
        "category": "magic",
        "region": "Mesoamerica",
        "period": "c. 1000 BCE-16th century CE",
        "claim": "history",
        "summary": "Maya calendars combine astronomical observation, ritual cycles, and political authority. The astronomy is historical; the calendar is not a magical countdown.",
        "keywords": ("maya", "mesoamerica", "calendar", "astronomy", "ritual"),
        "url": "https://en.wikipedia.org/wiki/Maya_calendar",
    },
    {
        "id": "grimoires-europe",
        "title": "European grimoires",
        "category": "magic",
        "region": "Europe",
        "period": "15th-18th century CE",
        "claim": "history",
        "summary": "Grimoires are manuscript and print collections of ritual instructions, often mixing astrology, folk medicine, and stagecraft. They are historical texts, not verified spell books.",
        "keywords": ("grimoire", "europe", "ritual", "astrology", "manuscript"),
        "url": "https://en.wikipedia.org/wiki/Grimoire",
    },
    {
        "id": "occult-revival",
        "title": "The modern occult revival",
        "category": "magic",
        "region": "Europe and the United States",
        "period": "19th-early 20th century CE",
        "claim": "culture",
        "summary": "Spiritualism, Theosophy, and orders such as the Golden Dawn reshaped older symbols for modern audiences. The movement is cultural history, not evidence of supernatural power.",
        "keywords": ("occult", "theosophy", "golden dawn", "spiritualism", "modern"),
        "url": "https://en.wikipedia.org/wiki/Occultism",
    },
)


def timeline(query=None, limit=8) -> dict[str, Any]:
    """Search the bounded timeline by title, region, period, or keyword."""
    text = str(query or "").strip().lower()
    tokens = [token for token in re.findall(r"[a-z0-9]+", text) if len(token) >= 4]
    scored = []
    for item in ENTRIES:
        haystack = " ".join(
            [item["title"], item["region"], item["period"], item["summary"]]
        ).lower()
        keywords = [word for word in item["keywords"] if word in text]
        score = len(keywords) + (3 if item["title"].lower() in text else 0)
        if text and score == 0 and not any(token in haystack for token in tokens):
            continue
        scored.append((score, item))
    scored.sort(key=lambda pair: (-pair[0], pair[1]["title"]))
    rows = [dict(item) for _, item in scored[: max(1, min(int(limit or 8), len(ENTRIES)))]]
    return {
        "ok": True,
        "query": query or "",
        "count": len(rows),
        "total": len(ENTRIES),
        "entries": rows,
        "disclosure": DISCLOSURE,
    }


def scan() -> dict[str, Any]:
    claims = {name: 0 for name in CLAIMS}
    regions = {}
    for item in ENTRIES:
        claims[item["claim"]] = claims.get(item["claim"], 0) + 1
        regions[item["region"]] = regions.get(item["region"], 0) + 1
    return {
        "ok": True,
        "count": len(ENTRIES),
        "claims": claims,
        "regions": regions,
        "entries": [dict(item) for item in ENTRIES],
        "disclosure": DISCLOSURE,
    }


def text(query=None, limit=8) -> str:
    data = timeline(query, limit)
    lines = [
        "VOIDAI MAGIC TIMELINE (%d shown, %d bounded entries)" % (data["count"], data["total"])
    ]
    for item in data["entries"]:
        lines.append("- %s [%s] %s — %s" % (item["title"], item["claim"], item["region"], item["period"]))
        lines.append("  " + item["summary"])
    lines.append(data["disclosure"])
    return "\n".join(lines)
