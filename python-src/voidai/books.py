"""Local catalog of classic books and public-domain reference links.

The catalog stores metadata and short summaries, not full texts. It links to
Wikipedia and Project Gutenberg search pages. Copyright and availability vary
by country; check the source before downloading or redistributing a work.
"""

from __future__ import annotations

import re
from typing import Any

DISCLOSURE = (
    "Book catalog with metadata and reference links. No full texts are bundled. "
    "Copyright and availability vary by country. Check Wikipedia or Project "
    "Gutenberg before downloading or redistributing a work."
)

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in",
    "is", "it", "of", "on", "or", "that", "the", "to", "was", "what", "who",
    "why", "with", "about", "book", "books", "read", "wrote", "written",
}

BOOKS = (
    {
        "id": "book-golden-bough",
        "title": "The Golden Bough",
        "author": "James George Frazer",
        "year": "1890",
        "domain": "anthropology",
        "summary": "A comparative study of magic, religion, and folklore, tracing ritual and belief across cultures.",
        "url": "https://en.wikipedia.org/wiki/The_Golden_Bough",
    },
    {
        "id": "book-odyssey",
        "title": "The Odyssey",
        "author": "Homer",
        "year": "8th century BCE",
        "domain": "classics",
        "summary": "An epic poem of Odysseus's long return from Troy, combining adventure, hospitality, loyalty, and divine interference.",
        "url": "https://en.wikipedia.org/wiki/Odyssey",
    },
    {
        "id": "book-iliad",
        "title": "The Iliad",
        "author": "Homer",
        "year": "8th century BCE",
        "domain": "classics",
        "summary": "An epic poem about the Trojan War, focused on rage, honor, mortality, and the relationship between mortals and gods.",
        "url": "https://en.wikipedia.org/wiki/Iliad",
    },
    {
        "id": "book-aeneid",
        "title": "The Aeneid",
        "author": "Virgil",
        "year": "29-19 BCE",
        "domain": "classics",
        "summary": "A Latin epic following Aeneas from Troy to Italy, linking Roman origins to myth and duty.",
        "url": "https://en.wikipedia.org/wiki/Aeneid",
    },
    {
        "id": "book-divine-comedy",
        "title": "The Divine Comedy",
        "author": "Dante Alighieri",
        "year": "c. 1320",
        "domain": "classics",
        "summary": "An allegorical journey through Hell, Purgatory, and Paradise, blending theology, politics, and poetry.",
        "url": "https://en.wikipedia.org/wiki/Divine_Comedy",
    },
    {
        "id": "book-canterbury-tales",
        "title": "The Canterbury Tales",
        "author": "Geoffrey Chaucer",
        "year": "c. 1400",
        "domain": "classics",
        "summary": "A frame narrative of pilgrims telling stories, offering a cross-section of medieval society and satire.",
        "url": "https://en.wikipedia.org/wiki/The_Canterbury_Tales",
    },
    {
        "id": "book-paradise-lost",
        "title": "Paradise Lost",
        "author": "John Milton",
        "year": "1667",
        "domain": "classics",
        "summary": "An epic retelling of the fall of humanity, free will, obedience, and the politics of heaven and hell.",
        "url": "https://en.wikipedia.org/wiki/Paradise_Lost",
    },
    {
        "id": "book-hamlet",
        "title": "Hamlet",
        "author": "William Shakespeare",
        "year": "c. 1600",
        "domain": "literature",
        "summary": "A tragedy of revenge, grief, doubt, and political corruption in the Danish court.",
        "url": "https://en.wikipedia.org/wiki/Hamlet",
    },
    {
        "id": "book-macbeth",
        "title": "Macbeth",
        "author": "William Shakespeare",
        "year": "c. 1606",
        "domain": "literature",
        "summary": "A tragedy about ambition, prophecy, guilt, and the destructive cost of power.",
        "url": "https://en.wikipedia.org/wiki/Macbeth",
    },
    {
        "id": "book-don-quixote",
        "title": "Don Quixote",
        "author": "Miguel de Cervantes",
        "year": "1605",
        "domain": "literature",
        "summary": "A comic and metafictional novel about an idealistic knight and his pragmatic squire, often called a foundation of the modern novel.",
        "url": "https://en.wikipedia.org/wiki/Don_Quixote",
    },
    {
        "id": "book-pride-prejudice",
        "title": "Pride and Prejudice",
        "author": "Jane Austen",
        "year": "1813",
        "domain": "literature",
        "summary": "A novel of manners about Elizabeth Bennet, Mr. Darcy, marriage, class, judgment, and self-correction.",
        "url": "https://en.wikipedia.org/wiki/Pride_and_Prejudice",
    },
    {
        "id": "book-jane-eyre",
        "title": "Jane Eyre",
        "author": "Charlotte Bronte",
        "year": "1847",
        "domain": "literature",
        "summary": "A Gothic coming-of-age novel about independence, conscience, class, and love.",
        "url": "https://en.wikipedia.org/wiki/Jane_Eyre",
    },
    {
        "id": "book-wuthering-heights",
        "title": "Wuthering Heights",
        "author": "Emily Bronte",
        "year": "1847",
        "domain": "literature",
        "summary": "A Gothic novel of passion, revenge, social class, and the moors, framed through multiple narrators.",
        "url": "https://en.wikipedia.org/wiki/Wuthering_Heights",
    },
    {
        "id": "book-great-expectations",
        "title": "Great Expectations",
        "author": "Charles Dickens",
        "year": "1861",
        "domain": "literature",
        "summary": "A bildungsroman about Pip, class mobility, shame, loyalty, and the gap between expectation and reality.",
        "url": "https://en.wikipedia.org/wiki/Great_Expectations",
    },
    {
        "id": "book-tale-two-cities",
        "title": "A Tale of Two Cities",
        "author": "Charles Dickens",
        "year": "1859",
        "domain": "literature",
        "summary": "A historical novel set in London and Paris around the French Revolution, centered on sacrifice and resurrection.",
        "url": "https://en.wikipedia.org/wiki/A_Tale_of_Two_Cities",
    },
    {
        "id": "book-moby-dick",
        "title": "Moby-Dick",
        "author": "Herman Melville",
        "year": "1851",
        "domain": "literature",
        "summary": "A whaling epic and philosophical novel about obsession, knowledge, nature, and Captain Ahab's pursuit of the white whale.",
        "url": "https://en.wikipedia.org/wiki/Moby-Dick",
    },
    {
        "id": "book-frankenstein",
        "title": "Frankenstein",
        "author": "Mary Shelley",
        "year": "1818",
        "domain": "literature",
        "summary": "A Gothic novel about creation, responsibility, isolation, and the consequences of abandoning a created being.",
        "url": "https://en.wikipedia.org/wiki/Frankenstein",
    },
    {
        "id": "book-dracula",
        "title": "Dracula",
        "author": "Bram Stoker",
        "year": "1897",
        "domain": "literature",
        "summary": "An epistolary Gothic novel about Count Dracula, fear of the other, science, superstition, and modern communication.",
        "url": "https://en.wikipedia.org/wiki/Dracula",
    },
    {
        "id": "book-dorian-gray",
        "title": "The Picture of Dorian Gray",
        "author": "Oscar Wilde",
        "year": "1890",
        "domain": "literature",
        "summary": "A novel about beauty, hedonism, conscience, and a portrait that bears the cost of the protagonist's choices.",
        "url": "https://en.wikipedia.org/wiki/The_Picture_of_Dorian_Gray",
    },
    {
        "id": "book-time-machine",
        "title": "The Time Machine",
        "author": "H. G. Wells",
        "year": "1895",
        "domain": "science-fiction",
        "summary": "A foundational science-fiction novella about time travel, class, evolution, and the far future.",
        "url": "https://en.wikipedia.org/wiki/The_Time_Machine",
    },
    {
        "id": "book-war-worlds",
        "title": "The War of the Worlds",
        "author": "H. G. Wells",
        "year": "1898",
        "domain": "science-fiction",
        "summary": "An invasion novel about Martians, imperialism, technology, and human vulnerability.",
        "url": "https://en.wikipedia.org/wiki/The_War_of_the_Worlds",
    },
    {
        "id": "book-alice",
        "title": "Alice's Adventures in Wonderland",
        "author": "Lewis Carroll",
        "year": "1865",
        "domain": "literature",
        "summary": "A dreamlike children's novel of logic, language, absurdity, and identity.",
        "url": "https://en.wikipedia.org/wiki/Alice%27s_Adventures_in_Wonderland",
    },
    {
        "id": "book-huckleberry-finn",
        "title": "Adventures of Huckleberry Finn",
        "author": "Mark Twain",
        "year": "1884",
        "domain": "literature",
        "summary": "A novel of race, freedom, conscience, and the Mississippi, narrated by Huck Finn.",
        "url": "https://en.wikipedia.org/wiki/Adventures_of_Huckleberry_Finn",
    },
    {
        "id": "book-monte-cristo",
        "title": "The Count of Monte Cristo",
        "author": "Alexandre Dumas",
        "year": "1844",
        "domain": "literature",
        "summary": "An adventure novel of wrongful imprisonment, escape, wealth, revenge, and mercy.",
        "url": "https://en.wikipedia.org/wiki/The_Count_of_Monte_Cristo",
    },
    {
        "id": "book-les-miserables",
        "title": "Les Miserables",
        "author": "Victor Hugo",
        "year": "1862",
        "domain": "literature",
        "summary": "A sprawling novel of justice, poverty, revolution, redemption, and social institutions in France.",
        "url": "https://en.wikipedia.org/wiki/Les_Mis%C3%A9rables",
    },
    {
        "id": "book-war-and-peace",
        "title": "War and Peace",
        "author": "Leo Tolstoy",
        "year": "1869",
        "domain": "literature",
        "summary": "A historical novel of Russian aristocratic families during the Napoleonic wars, mixing war, society, and philosophy.",
        "url": "https://en.wikipedia.org/wiki/War_and_Peace",
    },
    {
        "id": "book-anna-karenina",
        "title": "Anna Karenina",
        "author": "Leo Tolstoy",
        "year": "1878",
        "domain": "literature",
        "summary": "A novel of marriage, desire, society, faith, and rural life in imperial Russia.",
        "url": "https://en.wikipedia.org/wiki/Anna_Karenina",
    },
    {
        "id": "book-crime-punishment",
        "title": "Crime and Punishment",
        "author": "Fyodor Dostoevsky",
        "year": "1866",
        "domain": "literature",
        "summary": "A psychological novel about guilt, alienation, morality, and redemption after a murder.",
        "url": "https://en.wikipedia.org/wiki/Crime_and_Punishment",
    },
    {
        "id": "book-brothers-karamazov",
        "title": "The Brothers Karamazov",
        "author": "Fyodor Dostoevsky",
        "year": "1880",
        "domain": "literature",
        "summary": "A philosophical novel about faith, doubt, family, freedom, and responsibility, framed by a murder.",
        "url": "https://en.wikipedia.org/wiki/The_Brothers_Karamazov",
    },
    {
        "id": "book-metamorphosis",
        "title": "The Metamorphosis",
        "author": "Franz Kafka",
        "year": "1915",
        "domain": "literature",
        "summary": "A novella about a man who wakes as an insect, exploring alienation, family, bureaucracy, and identity.",
        "url": "https://en.wikipedia.org/wiki/The_Metamorphosis",
    },
    {
        "id": "book-the-trial",
        "title": "The Trial",
        "author": "Franz Kafka",
        "year": "1925",
        "domain": "literature",
        "summary": "A novel about an opaque legal process, guilt, bureaucracy, and power without clear reasons.",
        "url": "https://en.wikipedia.org/wiki/The_Trial",
    },
    {
        "id": "book-republic",
        "title": "The Republic",
        "author": "Plato",
        "year": "c. 375 BCE",
        "domain": "philosophy",
        "summary": "A dialogue on justice, the ideal city, education, knowledge, and the famous allegory of the cave.",
        "url": "https://en.wikipedia.org/wiki/Republic_(Plato)",
    },
    {
        "id": "book-prince",
        "title": "The Prince",
        "author": "Niccolo Machiavelli",
        "year": "1532",
        "domain": "politics",
        "summary": "A political treatise on power, statecraft, fortune, and the gap between ideal and effective rule.",
        "url": "https://en.wikipedia.org/wiki/The_Prince",
    },
    {
        "id": "book-leviathan",
        "title": "Leviathan",
        "author": "Thomas Hobbes",
        "year": "1651",
        "domain": "politics",
        "summary": "A political philosophy of sovereignty, social contract, fear, and order, written during the English Civil War.",
        "url": "https://en.wikipedia.org/wiki/Leviathan_(Hobbes_book)",
    },
    {
        "id": "book-social-contract",
        "title": "The Social Contract",
        "author": "Jean-Jacques Rousseau",
        "year": "1762",
        "domain": "politics",
        "summary": "A treatise on legitimate authority, the general will, freedom, and civic obligation.",
        "url": "https://en.wikipedia.org/wiki/The_Social_Contract",
    },
    {
        "id": "book-utopia",
        "title": "Utopia",
        "author": "Thomas More",
        "year": "1516",
        "domain": "politics",
        "summary": "A fictional dialogue about an ideal society, property, labor, law, and the limits of political imagination.",
        "url": "https://en.wikipedia.org/wiki/Utopia_(book)",
    },
    {
        "id": "book-wealth-nations",
        "title": "The Wealth of Nations",
        "author": "Adam Smith",
        "year": "1776",
        "domain": "economics",
        "summary": "A foundational work on markets, division of labor, prices, trade, and the role of self-interest and institutions.",
        "url": "https://en.wikipedia.org/wiki/The_Wealth_of_Nations",
    },
    {
        "id": "book-communist-manifesto",
        "title": "The Communist Manifesto",
        "author": "Karl Marx and Friedrich Engels",
        "year": "1848",
        "domain": "politics",
        "summary": "A political pamphlet on class struggle, capitalism, history, and revolutionary change.",
        "url": "https://en.wikipedia.org/wiki/The_Communist_Manifesto",
    },
    {
        "id": "book-origin-species",
        "title": "On the Origin of Species",
        "author": "Charles Darwin",
        "year": "1859",
        "domain": "science",
        "summary": "The foundational argument for evolution by natural selection, supported by evidence from species, fossils, and geography.",
        "url": "https://en.wikipedia.org/wiki/On_the_Origin_of_Species",
    },
    {
        "id": "book-voyage-beagle",
        "title": "The Voyage of the Beagle",
        "author": "Charles Darwin",
        "year": "1839",
        "domain": "science",
        "summary": "Darwin's travel narrative and field observations from the Beagle expedition, a background to his later work.",
        "url": "https://en.wikipedia.org/wiki/The_Voyage_of_the_Beagle",
    },
    {
        "id": "book-relativity",
        "title": "Relativity: The Special and the General Theory",
        "author": "Albert Einstein",
        "year": "1916",
        "domain": "science",
        "summary": "Einstein's popular exposition of special and general relativity, spacetime, gravity, and the equivalence principle.",
        "url": "https://en.wikipedia.org/wiki/Relativity:_The_Special_and_General_Theory",
    },
    {
        "id": "book-elements",
        "title": "Elements",
        "author": "Euclid",
        "year": "c. 300 BCE",
        "domain": "mathematics",
        "summary": "A foundational axiomatic treatment of geometry, proportion, and number theory.",
        "url": "https://en.wikipedia.org/wiki/Euclid%27s_Elements",
    },
    {
        "id": "book-flatland",
        "title": "Flatland",
        "author": "Edwin A. Abbott",
        "year": "1884",
        "domain": "mathematics",
        "summary": "A satirical novella about dimensions, social hierarchy, and the difficulty of imagining a higher-dimensional world.",
        "url": "https://en.wikipedia.org/wiki/Flatland",
    },
    {
        "id": "book-interpretation-dreams",
        "title": "The Interpretation of Dreams",
        "author": "Sigmund Freud",
        "year": "1899",
        "domain": "psychology",
        "summary": "Freud's theory of dreams, the unconscious, wish fulfillment, and dream interpretation. Historical psychology, not a validated clinical manual.",
        "url": "https://en.wikipedia.org/wiki/The_Interpretation_of_Dreams",
    },
    {
        "id": "book-art-of-war",
        "title": "The Art of War",
        "author": "Sun Tzu",
        "year": "5th century BCE",
        "domain": "strategy",
        "summary": "A short treatise on strategy, deception, terrain, intelligence, and winning before battle.",
        "url": "https://en.wikipedia.org/wiki/The_Art_of_War",
    },
    {
        "id": "book-five-rings",
        "title": "The Book of Five Rings",
        "author": "Miyamoto Musashi",
        "year": "1645",
        "domain": "strategy",
        "summary": "A martial-arts and strategy text on timing, rhythm, stance, and practical training.",
        "url": "https://en.wikipedia.org/wiki/The_Book_of_Five_Rings",
    },
    {
        "id": "book-analects",
        "title": "The Analects",
        "author": "Confucius",
        "year": "c. 4th century BCE",
        "domain": "philosophy",
        "summary": "Collected sayings on ethics, ritual, education, government, and social relationships.",
        "url": "https://en.wikipedia.org/wiki/Analects",
    },
    {
        "id": "book-tao-te-ching",
        "title": "Tao Te Ching",
        "author": "Laozi",
        "year": "c. 4th century BCE",
        "domain": "philosophy",
        "summary": "A foundational Daoist text on the Way, non-action, simplicity, and governance.",
        "url": "https://en.wikipedia.org/wiki/Tao_Te_Ching",
    },
    {
        "id": "book-dhammapada",
        "title": "The Dhammapada",
        "author": "Buddhist tradition",
        "year": "c. 3rd century BCE",
        "domain": "religion",
        "summary": "A collection of verses on ethics, mind, suffering, and the Buddhist path.",
        "url": "https://en.wikipedia.org/wiki/Dhammapada",
    },
    {
        "id": "book-federalist",
        "title": "The Federalist Papers",
        "author": "Hamilton, Madison, and Jay",
        "year": "1788",
        "domain": "politics",
        "summary": "Essays arguing for the U.S. Constitution, covering factions, separation of powers, and federal authority.",
        "url": "https://en.wikipedia.org/wiki/The_Federalist_Papers",
    },
    {
        "id": "book-democracy-america",
        "title": "Democracy in America",
        "author": "Alexis de Tocqueville",
        "year": "1835",
        "domain": "politics",
        "summary": "An analysis of American democracy, equality, associations, religion, and the risks of majority tyranny.",
        "url": "https://en.wikipedia.org/wiki/Democracy_in_America",
    },
    {
        "id": "book-histories",
        "title": "The Histories",
        "author": "Herodotus",
        "year": "c. 430 BCE",
        "domain": "history",
        "summary": "An early historical work on the Greco-Persian Wars, geography, customs, and the limits of inquiry.",
        "url": "https://en.wikipedia.org/wiki/Histories_(Herodotus)",
    },
    {
        "id": "book-peloponnesian-war",
        "title": "The History of the Peloponnesian War",
        "author": "Thucydides",
        "year": "c. 400 BCE",
        "domain": "history",
        "summary": "A critical history of the war between Athens and Sparta, power, fear, and political decision-making.",
        "url": "https://en.wikipedia.org/wiki/History_of_the_Peloponnesian_War",
    },
    {
        "id": "book-decline-fall",
        "title": "The Decline and Fall of the Roman Empire",
        "author": "Edward Gibbon",
        "year": "1776-1789",
        "domain": "history",
        "summary": "A multi-volume history of Rome's decline, with influential and debated arguments about politics, religion, and decay.",
        "url": "https://en.wikipedia.org/wiki/The_History_of_the_Decline_and_Fall_of_the_Roman_Empire",
    },
    {
        "id": "book-marco-polo",
        "title": "The Travels of Marco Polo",
        "author": "Marco Polo",
        "year": "c. 1300",
        "domain": "history",
        "summary": "A travel account of Asia, trade, cities, and customs, shaped by collaboration and later editing.",
        "url": "https://en.wikipedia.org/wiki/The_Travels_of_Marco_Polo",
    },
    {
        "id": "book-souls-black-folk",
        "title": "The Souls of Black Folk",
        "author": "W. E. B. Du Bois",
        "year": "1903",
        "domain": "history",
        "summary": "Essays on race, education, double consciousness, and Black life in America after Reconstruction.",
        "url": "https://en.wikipedia.org/wiki/The_Souls_of_Black_Folk",
    },
    {
        "id": "book-varieties-religious-experience",
        "title": "The Varieties of Religious Experience",
        "author": "William James",
        "year": "1902",
        "domain": "psychology",
        "summary": "A psychological study of religious experience, conversion, mysticism, and the limits of medical reduction.",
        "url": "https://en.wikipedia.org/wiki/The_Varieties_of_Religious_Experience",
    },
)

DOMAINS = tuple(sorted({book["domain"] for book in BOOKS}))

AUDIT_QUESTIONS = (
    ("literature", "Who wrote Pride and Prejudice?"),
    ("literature", "What is Moby-Dick about?"),
    ("classics", "What is The Odyssey?"),
    ("philosophy", "What is The Republic about?"),
    ("politics", "What is The Prince about?"),
    ("economics", "What is The Wealth of Nations?"),
    ("science", "What is On the Origin of Species?"),
    ("mathematics", "What is Euclid's Elements?"),
    ("psychology", "What is The Interpretation of Dreams?"),
    ("strategy", "What is The Art of War?"),
    ("history", "What is The Histories by Herodotus?"),
    ("science-fiction", "What is The Time Machine?"),
)


class BooksError(ValueError):
    """Raised when a query is empty."""


def _tokens(text):
    return {
        token for token in re.findall(r"[a-z0-9]+", str(text or "").lower())
        if token not in STOPWORDS
    }


def _score(book, needle_tokens, needle_text):
    title = str(book["title"]).lower()
    title_tokens = _tokens(title)
    author_tokens = _tokens(book["author"])
    summary_tokens = _tokens(book["summary"])
    domain_tokens = _tokens(book["domain"])
    score = 0
    if needle_text and (needle_text in title or title in needle_text):
        score += 6
    score += 2 * len(needle_tokens & title_tokens)
    score += len(needle_tokens & author_tokens)
    score += len(needle_tokens & summary_tokens)
    score += 2 * len(needle_tokens & domain_tokens)
    if book["domain"].lower() in needle_text:
        score += 2
    return score


def lookup(query, domain=None, limit=8) -> dict[str, Any]:
    """Find catalog entries by title, author, domain, or summary words."""
    text = str(query or "").strip()
    if not text:
        raise BooksError("query is required")
    needle = text.lower()
    needle_tokens = _tokens(needle)
    wanted = str(domain or "").strip().lower()
    rows = []
    for book in BOOKS:
        if wanted and book["domain"] != wanted:
            continue
        score = _score(book, needle_tokens, needle)
        if score > 0:
            rows.append((score, book))
    rows.sort(key=lambda pair: (-pair[0], pair[1]["title"]))
    matches = []
    for score, book in rows[:max(1, min(20, int(limit)))]:
        matches.append({
            "id": book["id"],
            "title": book["title"],
            "author": book["author"],
            "year": book["year"],
            "domain": book["domain"],
            "summary": book["summary"],
            "url": book["url"],
            "gutenberg_search": "https://www.gutenberg.org/ebooks/search/?query=" + book["title"].replace(" ", "+"),
            "score": score,
        })
    return {
        "ok": bool(matches),
        "query": text,
        "domain": wanted or None,
        "matches": matches,
        "disclosure": DISCLOSURE,
    }


def coverage() -> dict[str, Any]:
    counts = {name: 0 for name in DOMAINS}
    for book in BOOKS:
        counts[book["domain"]] += 1
    return {
        "ok": True,
        "domains": list(DOMAINS),
        "counts": counts,
        "books": len(BOOKS),
        "audit_questions": len(AUDIT_QUESTIONS),
        "disclosure": DISCLOSURE,
    }


def audit() -> dict[str, Any]:
    rows = []
    for domain, question in AUDIT_QUESTIONS:
        result = lookup(question, domain=domain, limit=1)
        rows.append({
            "domain": domain,
            "question": question,
            "matched": result["ok"],
            "top": result["matches"][0]["id"] if result["matches"] else None,
        })
    missing = [row for row in rows if not row["matched"]]
    return {
        "ok": not missing,
        "coverage": coverage(),
        "rows": rows,
        "missing": missing,
        "disclosure": DISCLOSURE,
    }


def audit_text(report=None) -> str:
    data = report if isinstance(report, dict) else audit()
    lines = [
        "VOIDAI BOOK CATALOG AUDIT",
        "- ok: %s" % ("yes" if data.get("ok") else "no"),
        "- books: %d across %d domains" % (
            data["coverage"]["books"], len(data["coverage"]["domains"]),
        ),
    ]
    for row in data.get("rows") or []:
        lines.append("- %s %s: %s" % (
            "PASS" if row["matched"] else "FAIL", row["domain"], row["question"],
        ))
    if data.get("missing"):
        lines.append("- missing:")
        for row in data["missing"]:
            lines.append("  - %s: %s" % (row["domain"], row["question"]))
    lines.append("")
    lines.append(data.get("disclosure", DISCLOSURE))
    return "\n".join(lines)


def text(query=None, domain=None) -> str:
    if not query:
        data = coverage()
        lines = [
            "VOIDAI BOOK CATALOG",
            "- books: %d across %d domains" % (data["books"], len(data["domains"])),
            "- domains: " + ", ".join(data["domains"]),
        ]
        for name in data["domains"]:
            lines.append("  - %s: %d" % (name, data["counts"][name]))
        lines.append("")
        lines.append(DISCLOSURE)
        return "\n".join(lines)
    data = lookup(query, domain=domain)
    lines = ["VOIDAI BOOK CATALOG"]
    if not data["matches"]:
        lines.append("- no catalog entry matched: %s" % query)
    for book in data["matches"]:
        lines.append("")
        lines.append("## %s [%s]" % (book["title"], book["domain"]))
        lines.append("%s, %s" % (book["author"], book["year"]))
        lines.append(book["summary"])
        lines.append("Source: " + book["url"])
        lines.append("Gutenberg search: " + book["gutenberg_search"])
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)
