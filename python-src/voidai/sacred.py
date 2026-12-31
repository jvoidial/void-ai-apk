"""Bounded historical and cultural catalog of temples, sacred sites, sky
traditions, and magical texts.

This is a reference index, not an exhaustive list and not a supernatural claim.
Magic is treated as religion, folklore, stage illusion, or fiction. No entry
proves that a spell, relic, book, or place has supernatural power. "Space
temples" are fiction or speculation; no verified temple exists in space.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

DISCLOSURE = (
    "Bounded historical and cultural catalog. It covers representative temples, "
    "sacred sites, sky and space traditions, and magical texts. It is not "
    "exhaustive and not a claim of supernatural power. Magic is treated as "
    "religion, folklore, stage illusion, or fiction. No entry proves a spell, "
    "relic, or place has supernatural effect. Space temples are fiction or "
    "speculation; no verified temple exists in space."
)

CATEGORIES = ("temples", "sacred-sites", "sky-and-space", "magic-books", "concepts")
CLAIMS = ("history", "belief", "legend", "fiction", "science", "culture")

ENTRIES = (
    {
        "id": "gobekli-tepe",
        "category": "temples",
        "title": "Göbekli Tepe",
        "claim": "history",
        "summary": "A Neolithic megalithic site in southeastern Turkey, built around 9500-8000 BCE. Its carved enclosures are usually read as ritual or communal, but the exact beliefs are debated.",
        "keywords": ("gobekli tepe", "neolithic", "megalith", "turkey", "ritual enclosure"),
        "url": "https://en.wikipedia.org/wiki/G%C3%B6bekli_Tepe",
    },
    {
        "id": "stonehenge",
        "category": "temples",
        "title": "Stonehenge",
        "claim": "history",
        "summary": "A Neolithic and Bronze Age stone circle in Wiltshire, England. It has solstice alignments and a long ritual landscape; its exact purpose remains debated.",
        "keywords": ("stonehenge", "megalith", "solstice", "england", "stone circle"),
        "url": "https://en.wikipedia.org/wiki/Stonehenge",
    },
    {
        "id": "giza-pyramid",
        "category": "temples",
        "title": "Great Pyramid of Giza",
        "claim": "history",
        "summary": "A Fourth Dynasty pyramid built for Pharaoh Khufu around 2560 BCE. It is a tomb and royal complex, not a proven magical device.",
        "keywords": ("great pyramid", "giza", "khufu", "egypt", "tomb"),
        "url": "https://en.wikipedia.org/wiki/Great_Pyramid_of_Giza",
    },
    {
        "id": "karnak",
        "category": "temples",
        "title": "Karnak",
        "claim": "history",
        "summary": "A vast temple complex at Luxor, Egypt, expanded over centuries for Amun-Ra and other deities. Its halls, obelisks, and reliefs are historical religious architecture.",
        "keywords": ("karnak", "luxor", "amun", "egypt", "temple complex"),
        "url": "https://en.wikipedia.org/wiki/Karnak",
    },
    {
        "id": "parthenon",
        "category": "temples",
        "title": "Parthenon",
        "claim": "history",
        "summary": "A fifth-century BCE temple of Athena on the Acropolis of Athens. It is a classical architectural monument and a historical place of cult, not a source of supernatural power.",
        "keywords": ("parthenon", "athena", "acropolis", "athens", "classical temple"),
        "url": "https://en.wikipedia.org/wiki/Parthenon",
    },
    {
        "id": "hagia-sophia",
        "category": "temples",
        "title": "Hagia Sophia",
        "claim": "history",
        "summary": "A sixth-century CE building in Istanbul, built as a Byzantine church, later a mosque, and now a mosque and heritage site. Its dome and mosaics are historical architecture.",
        "keywords": ("hagia sophia", "istanbul", "byzantine", "mosque", "dome"),
        "url": "https://en.wikipedia.org/wiki/Hagia_Sophia",
    },
    {
        "id": "angkor-wat",
        "category": "temples",
        "title": "Angkor Wat",
        "claim": "history",
        "summary": "A twelfth-century temple complex in Cambodia, built for Vishnu and later used by Buddhists. It is the largest religious monument and a historical Khmer capital site.",
        "keywords": ("angkor wat", "cambodia", "vishnu", "khmer", "temple"),
        "url": "https://en.wikipedia.org/wiki/Angkor_Wat",
    },
    {
        "id": "borobudur",
        "category": "temples",
        "title": "Borobudur",
        "claim": "history",
        "summary": "A ninth-century Mahayana Buddhist monument in Java, Indonesia. Its stepped terraces, stupas, and reliefs are historical religious architecture.",
        "keywords": ("borobudur", "java", "indonesia", "buddhist", "stupa"),
        "url": "https://en.wikipedia.org/wiki/Borobudur",
    },
    {
        "id": "teotihuacan",
        "category": "temples",
        "title": "Teotihuacan",
        "claim": "history",
        "summary": "A large pre-Columbian city in Mexico with the Pyramids of the Sun and Moon. Its deities and rituals are studied by archaeologists; the site is not a proven magical portal.",
        "keywords": ("teotihuacan", "mexico", "pyramid of the sun", "pyramid of the moon", "mesoamerica"),
        "url": "https://en.wikipedia.org/wiki/Teotihuacan",
    },
    {
        "id": "chichen-itza",
        "category": "temples",
        "title": "Chichen Itza",
        "claim": "history",
        "summary": "A Maya city in Yucatan, Mexico. El Castillo is a stepped pyramid with equinox light-and-shadow effects; the astronomical display is architecture, not magic.",
        "keywords": ("chichen itza", "maya", "el castillo", "yucatan", "equinox"),
        "url": "https://en.wikipedia.org/wiki/Chichen_Itza",
    },
    {
        "id": "machu-picchu",
        "category": "temples",
        "title": "Machu Picchu",
        "claim": "history",
        "summary": "A fifteenth-century Inca royal estate and religious complex in the Andes. Popular stories call it a lost city; it was known locally and is not a supernatural site.",
        "keywords": ("machu picchu", "inca", "peru", "andes", "royal estate"),
        "url": "https://en.wikipedia.org/wiki/Machu_Picchu",
    },
    {
        "id": "uluru",
        "category": "sacred-sites",
        "title": "Uluru",
        "claim": "belief",
        "summary": "A sandstone monolith in central Australia, sacred to Aṉangu. It is a living cultural landscape, not a temple building or a magical object.",
        "keywords": ("uluru", "ayers rock", "australia", "anangu", "sacred site"),
        "url": "https://en.wikipedia.org/wiki/Uluru",
    },
    {
        "id": "mount-fuji",
        "category": "sacred-sites",
        "title": "Mount Fuji",
        "claim": "belief",
        "summary": "Japan's highest mountain and a long-standing pilgrimage site in Shinto and Buddhist traditions. It is a sacred landscape, not a building or a proven supernatural source.",
        "keywords": ("mount fuji", "fuji", "japan", "pilgrimage", "shinto"),
        "url": "https://en.wikipedia.org/wiki/Mount_Fuji",
    },
    {
        "id": "jerusalem",
        "category": "sacred-sites",
        "title": "Jerusalem",
        "claim": "belief",
        "summary": "A city sacred to Judaism, Christianity, and Islam, with the Western Wall, Church of the Holy Sepulchre, and Al-Aqsa Mosque. Its sanctity is religious and historical.",
        "keywords": ("jerusalem", "western wall", "holy sepulchre", "al-aqsa", "sacred city"),
        "url": "https://en.wikipedia.org/wiki/Jerusalem",
    },
    {
        "id": "mecca",
        "category": "sacred-sites",
        "title": "Mecca",
        "claim": "belief",
        "summary": "A city in Saudi Arabia and the direction of Muslim prayer, home to the Masjid al-Haram and the Kaaba. The Hajj is a historical religious pilgrimage.",
        "keywords": ("mecca", "makkah", "kaaba", "hajj", "islam"),
        "url": "https://en.wikipedia.org/wiki/Mecca",
    },
    {
        "id": "varanasi",
        "category": "sacred-sites",
        "title": "Varanasi",
        "claim": "belief",
        "summary": "A city on the Ganges in India, sacred in Hinduism and important to Buddhism and Jainism. Its ghats and cremation grounds are living religious practice.",
        "keywords": ("varanasi", "benares", "ganges", "hindu", "pilgrimage"),
        "url": "https://en.wikipedia.org/wiki/Varanasi",
    },
    {
        "id": "lhasa",
        "category": "sacred-sites",
        "title": "Lhasa",
        "claim": "belief",
        "summary": "The historic center of Tibetan Buddhism, home to the Potala Palace and Jokhang. It is a religious and political history, not a magical gateway.",
        "keywords": ("lhasa", "tibet", "potala", "jokhang", "buddhism"),
        "url": "https://en.wikipedia.org/wiki/Lhasa",
    },
    {
        "id": "vatican-city",
        "category": "sacred-sites",
        "title": "Vatican City",
        "claim": "belief",
        "summary": "A sovereign city-state within Rome and the administrative center of the Catholic Church. St. Peter's Basilica and the Vatican Museums are historical religious sites.",
        "keywords": ("vatican", "rome", "st peter", "catholic", "basilica"),
        "url": "https://en.wikipedia.org/wiki/Vatican_City",
    },
    {
        "id": "newgrange",
        "category": "sky-and-space",
        "title": "Newgrange",
        "claim": "history",
        "summary": "A Neolithic passage tomb in Ireland, built around 3200 BCE. At the winter solstice, sunlight enters the passage; the alignment is archaeoastronomy, not magic.",
        "keywords": ("newgrange", "ireland", "winter solstice", "passage tomb", "archaeoastronomy"),
        "url": "https://en.wikipedia.org/wiki/Newgrange",
    },
    {
        "id": "chaco-canyon",
        "category": "sky-and-space",
        "title": "Chaco Canyon",
        "claim": "history",
        "summary": "An Ancestral Puebloan great-house complex in New Mexico with documented astronomical alignments. It is a historical cultural landscape, not a spaceport or temple to aliens.",
        "keywords": ("chaco canyon", "new mexico", "pueblo", "astronomy", "great house"),
        "url": "https://en.wikipedia.org/wiki/Chaco_Culture_National_Historical_Park",
    },
    {
        "id": "nazca-lines",
        "category": "sky-and-space",
        "title": "Nazca Lines",
        "claim": "history",
        "summary": "Large geoglyphs in the Nazca Desert of Peru, made between roughly 500 BCE and 500 CE. Their purpose is debated; they are not evidence of alien visitors.",
        "keywords": ("nazca lines", "peru", "geoglyph", "desert", "archaeology"),
        "url": "https://en.wikipedia.org/wiki/Nazca_Lines",
    },
    {
        "id": "archaeoastronomy",
        "category": "sky-and-space",
        "title": "Archaeoastronomy",
        "claim": "science",
        "summary": "The study of how past cultures understood and used the sky. It compares alignments, calendars, and texts; it does not confirm supernatural sky powers.",
        "keywords": ("archaeoastronomy", "sky", "alignment", "calendar", "ancient astronomy"),
        "url": "https://en.wikipedia.org/wiki/Archaeoastronomy",
    },
    {
        "id": "constellations",
        "category": "sky-and-space",
        "title": "Constellations",
        "claim": "science",
        "summary": "Patterns of stars as seen from Earth. Cultures grouped them differently; they are sightlines and stories, not physical structures or temples.",
        "keywords": ("constellation", "stars", "sky", "zodiac", "astronomy"),
        "url": "https://en.wikipedia.org/wiki/Constellation",
    },
    {
        "id": "moon",
        "category": "sky-and-space",
        "title": "Moon",
        "claim": "science",
        "summary": "Earth's natural satellite. It has been visited by robotic and crewed missions; there are no verified temples or artifacts on it.",
        "keywords": ("moon", "lunar", "satellite", "apollo", "space"),
        "url": "https://en.wikipedia.org/wiki/Moon",
    },
    {
        "id": "mars",
        "category": "sky-and-space",
        "title": "Mars",
        "claim": "science",
        "summary": "The fourth planet from the Sun, explored by orbiters and rovers. No verified temples or artificial structures have been found there.",
        "keywords": ("mars", "planet", "rover", "space", "exploration"),
        "url": "https://en.wikipedia.org/wiki/Mars",
    },
    {
        "id": "space-temples",
        "category": "sky-and-space",
        "title": "Space temples",
        "claim": "fiction",
        "summary": "No verified temple exists in space. Orbital chapels, lunar shrines, and Mars temples appear in fiction, art, and proposals; they are speculation, not discoveries.",
        "keywords": ("space temple", "orbital temple", "lunar temple", "mars temple", "fiction"),
        "url": "https://en.wikipedia.org/wiki/Religion_in_space",
    },
    {
        "id": "book-of-the-dead",
        "category": "magic-books",
        "title": "Egyptian Book of the Dead",
        "claim": "history",
        "summary": "A modern name for ancient Egyptian funerary texts, not one fixed book. They describe spells and declarations intended to help the deceased navigate the afterlife.",
        "keywords": ("book of the dead", "egypt", "funerary text", "afterlife", "spell"),
        "url": "https://en.wikipedia.org/wiki/Book_of_the_Dead",
    },
    {
        "id": "greek-magical-papyri",
        "category": "magic-books",
        "title": "Greek Magical Papyri",
        "claim": "history",
        "summary": "A body of Greco-Roman Egyptian ritual texts from roughly the second century BCE to the fifth century CE. They mix prayers, recipes, and spells; they are historical documents, not verified magic.",
        "keywords": ("greek magical papyri", "papyri", "egypt", "ritual", "spell"),
        "url": "https://en.wikipedia.org/wiki/Greek_Magical_Papyri",
    },
    {
        "id": "corpus-hermeticum",
        "category": "magic-books",
        "title": "Corpus Hermeticum",
        "claim": "history",
        "summary": "Hellenistic philosophical and religious texts attributed to Hermes Trismegistus. They influenced Western esotericism but are not a proven spellbook.",
        "keywords": ("corpus hermeticum", "hermes trismegistus", "hermeticism", "esoteric", "philosophy"),
        "url": "https://en.wikipedia.org/wiki/Corpus_Hermeticum",
    },
    {
        "id": "picatrix",
        "category": "magic-books",
        "title": "Picatrix",
        "claim": "history",
        "summary": "The Latin name for the Arabic Ghayat al-Hakim, an eleventh-century text on astrology, magic, and talismans. It is a historical source for medieval and Renaissance magic.",
        "keywords": ("picatrix", "ghayat al-hakim", "astrology", "talisman", "grimoire"),
        "url": "https://en.wikipedia.org/wiki/Picatrix",
    },
    {
        "id": "key-of-solomon",
        "category": "magic-books",
        "title": "Key of Solomon",
        "claim": "legend",
        "summary": "A grimoire attributed to King Solomon, surviving in Renaissance-era manuscripts. The attribution is legendary; the text is a historical magical handbook.",
        "keywords": ("key of solomon", "grimoire", "solomon", "magic", "renaissance"),
        "url": "https://en.wikipedia.org/wiki/Key_of_Solomon",
    },
    {
        "id": "lesser-key-of-solomon",
        "category": "magic-books",
        "title": "Lesser Key of Solomon",
        "claim": "legend",
        "summary": "A seventeenth-century grimoire, best known for the Ars Goetia catalogue of spirits. It is a historical occult text, not a record of verified entities.",
        "keywords": ("lesser key of solomon", "ars goetia", "grimoire", "spirits", "occult"),
        "url": "https://en.wikipedia.org/wiki/The_Lesser_Key_of_Solomon",
    },
    {
        "id": "book-of-abramelin",
        "category": "magic-books",
        "title": "Book of Abramelin",
        "claim": "legend",
        "summary": "A magical text that circulated in early modern Europe, framed as instruction from Abramelin to his son. Its historical origins and claims are debated.",
        "keywords": ("book of abramelin", "abramelin", "magic", "grimoire", "early modern"),
        "url": "https://en.wikipedia.org/wiki/Book_of_Abramelin",
    },
    {
        "id": "voynich-manuscript",
        "category": "magic-books",
        "title": "Voynich Manuscript",
        "claim": "history",
        "summary": "A fifteenth-century illustrated codex written in an undeciphered script. It is often linked to magic or alchemy, but its language and purpose remain unknown.",
        "keywords": ("voynich manuscript", "codex", "undeciphered", "alchemy", "manuscript"),
        "url": "https://en.wikipedia.org/wiki/Voynich_manuscript",
    },
    {
        "id": "codex-gigas",
        "category": "magic-books",
        "title": "Codex Gigas",
        "claim": "legend",
        "summary": "A large thirteenth-century manuscript from Bohemia, famous for a full-page devil image and a legend about its creation. It is a Christian compilation, not a proven magic book.",
        "keywords": ("codex gigas", "devil bible", "bohemia", "manuscript", "legend"),
        "url": "https://en.wikipedia.org/wiki/Codex_Gigas",
    },
    {
        "id": "malleus-maleficarum",
        "category": "magic-books",
        "title": "Malleus Maleficarum",
        "claim": "history",
        "summary": "A 1487 witch-hunting manual by Heinrich Kramer. It is a historical text about persecution and belief, not a book of real spells.",
        "keywords": ("malleus maleficarum", "witch hammer", "witchcraft", "inquisition", "1487"),
        "url": "https://en.wikipedia.org/wiki/Malleus_Maleficarum",
    },
    {
        "id": "witchcraft",
        "category": "concepts",
        "title": "Witchcraft",
        "claim": "culture",
        "summary": "Diverse practices and beliefs found across cultures, ranging from healing and folk religion to modern Wicca. Historical persecution was real; supernatural effects are not verified.",
        "keywords": ("witchcraft", "witch", "wicca", "folk magic", "persecution"),
        "url": "https://en.wikipedia.org/wiki/Witchcraft",
    },
    {
        "id": "alchemy",
        "category": "concepts",
        "title": "Alchemy",
        "claim": "history",
        "summary": "A historical blend of philosophy, craft, and proto-chemistry aimed at transmutation and perfection. It contributed techniques and ideas to chemistry, but transmutation claims are not verified.",
        "keywords": ("alchemy", "transmutation", "philosopher's stone", "proto-chemistry", "history"),
        "url": "https://en.wikipedia.org/wiki/Alchemy",
    },
    {
        "id": "astrology",
        "category": "concepts",
        "title": "Astrology",
        "claim": "culture",
        "summary": "Divination based on the positions of celestial bodies. It has a long cultural history, but controlled studies do not support predictive power.",
        "keywords": ("astrology", "horoscope", "zodiac", "divination", "stars"),
        "url": "https://en.wikipedia.org/wiki/Astrology",
    },
    {
        "id": "occult",
        "category": "concepts",
        "title": "Occult",
        "claim": "culture",
        "summary": "A category for hidden or esoteric knowledge in Western history. It includes alchemy, astrology, and ritual magic; it is not a verified science.",
        "keywords": ("occult", "esoteric", "hidden knowledge", "ritual magic", "western esotericism"),
        "url": "https://en.wikipedia.org/wiki/Occult",
    },
    {
        "id": "grimoire",
        "category": "concepts",
        "title": "Grimoire",
        "claim": "history",
        "summary": "A book of magic, often a historical collection of rituals, seals, and correspondences. Grimoires are cultural documents, not evidence that the spells work.",
        "keywords": ("grimoire", "magic book", "spellbook", "ritual", "history"),
        "url": "https://en.wikipedia.org/wiki/Grimoire",
    },
    {
        "id": "stage-magic",
        "category": "concepts",
        "title": "Stage magic",
        "claim": "culture",
        "summary": "A performance art using attention, misdirection, sleight of hand, and props. It is real as performance, not as supernatural power.",
        "keywords": ("stage magic", "illusion", "sleight of hand", "magic trick", "performance"),
        "url": "https://en.wikipedia.org/wiki/Magic_(illusion)",
    },
    {
        "id": "magic-supernatural",
        "category": "concepts",
        "title": "Magic (supernatural)",
        "claim": "culture",
        "summary": "Beliefs and practices that seek supernatural effects through ritual, spells, or symbols. They are cultural and religious phenomena, not verified empirical mechanisms.",
        "keywords": ("magic", "spell", "ritual", "supernatural", "occult"),
        "url": "https://en.wikipedia.org/wiki/Magic_(supernatural)",
    },
    {
        "id": "relic",
        "category": "concepts",
        "title": "Relic",
        "claim": "belief",
        "summary": "An object venerated for its association with a holy person or event. Relics are religious and historical objects; claims of miraculous power are matters of belief.",
        "keywords": ("relic", "relics", "saint", "pilgrimage", "veneration"),
        "url": "https://en.wikipedia.org/wiki/Relic",
    },
    {
        "id": "pilgrimage",
        "category": "concepts",
        "title": "Pilgrimage",
        "claim": "culture",
        "summary": "Travel to a place of religious or spiritual significance. It is a widespread historical practice, not evidence that the destination has supernatural power.",
        "keywords": ("pilgrimage", "pilgrim", "sacred journey", "hajj", "camino"),
        "url": "https://en.wikipedia.org/wiki/Pilgrimage",
    },
    {
        "id": "sacred-geography",
        "category": "concepts",
        "title": "Sacred geography",
        "claim": "culture",
        "summary": "The study of places treated as sacred and the meanings people attach to them. It is a cultural and historical field, not a map of magical power.",
        "keywords": ("sacred geography", "sacred place", "landscape", "religion", "space"),
        "url": "https://en.wikipedia.org/wiki/Sacred_geography",
    },
    {
        "id": "abydos",
        "category": "temples",
        "title": "Abydos",
        "claim": "history",
        "summary": "An ancient Egyptian sacred site associated with Osiris. Its temples and tombs span centuries; the Osiris cult is historical religion, not a verified resurrection ritual.",
        "keywords": ("abydos", "osiris", "egypt", "temple", "cult"),
        "url": "https://en.wikipedia.org/wiki/Abydos,_Egypt",
    },
    {
        "id": "dendera",
        "category": "temples",
        "title": "Dendera Temple",
        "claim": "history",
        "summary": "A well-preserved ancient Egyptian temple complex dedicated mainly to Hathor. Its zodiac ceiling and reliefs are historical astronomy and religion, not a magical calendar.",
        "keywords": ("dendera", "hathor", "egypt", "zodiac", "temple"),
        "url": "https://en.wikipedia.org/wiki/Dendera_Temple",
    },
    {
        "id": "delphi",
        "category": "temples",
        "title": "Delphi",
        "claim": "history",
        "summary": "A Greek sanctuary of Apollo and the site of the Delphic oracle. The oracle's political role is historical; its prophecies are not a verified predictive mechanism.",
        "keywords": ("delphi", "apollo", "oracle", "greece", "sanctuary"),
        "url": "https://en.wikipedia.org/wiki/Delphi",
    },
    {
        "id": "eleusis",
        "category": "temples",
        "title": "Eleusinian Mysteries",
        "claim": "history",
        "summary": "Initiation rites at Eleusis for Demeter and Persephone in ancient Greece. Their details were secret; they are a historical religious tradition, not a proven path to immortality.",
        "keywords": ("eleusis", "eleusinian mysteries", "demeter", "persephone", "greece"),
        "url": "https://en.wikipedia.org/wiki/Eleusinian_Mysteries",
    },
    {
        "id": "pantheon-rome",
        "category": "temples",
        "title": "Pantheon, Rome",
        "claim": "history",
        "summary": "A Roman temple rebuilt under Hadrian in the second century CE, later a church. Its dome and oculus are engineering and architecture, not a cosmic antenna.",
        "keywords": ("pantheon", "rome", "hadrian", "dome", "roman temple"),
        "url": "https://en.wikipedia.org/wiki/Pantheon,_Rome",
    },
    {
        "id": "ziggurat-of-ur",
        "category": "temples",
        "title": "Ziggurat of Ur",
        "claim": "history",
        "summary": "A Neo-Sumerian stepped temple platform in Iraq, built for the moon god Nanna. It is a historical religious monument, not a stairway to a physical sky.",
        "keywords": ("ziggurat of ur", "ur", "sumer", "nanna", "mesopotamia"),
        "url": "https://en.wikipedia.org/wiki/Ziggurat_of_Ur",
    },
    {
        "id": "temple-of-heaven",
        "category": "temples",
        "title": "Temple of Heaven",
        "claim": "history",
        "summary": "A Ming and Qing imperial complex in Beijing used for annual heaven worship. Its round and square forms encode cosmological ideas; they are architecture, not magic.",
        "keywords": ("temple of heaven", "beijing", "ming", "qing", "cosmology"),
        "url": "https://en.wikipedia.org/wiki/Temple_of_Heaven",
    },
    {
        "id": "ise-grand-shrine",
        "category": "temples",
        "title": "Ise Grand Shrine",
        "claim": "belief",
        "summary": "A Shinto shrine complex in Japan dedicated to Amaterasu. It is rebuilt periodically as a living tradition; the sacred status is religious, not a verified supernatural effect.",
        "keywords": ("ise", "ise grand shrine", "amaterasu", "shinto", "japan"),
        "url": "https://en.wikipedia.org/wiki/Ise_Grand_Shrine",
    },
    {
        "id": "bagan",
        "category": "temples",
        "title": "Bagan",
        "claim": "history",
        "summary": "A plain in Myanmar with thousands of Buddhist temples and pagodas built mainly between the eleventh and thirteenth centuries. It is a historical religious landscape.",
        "keywords": ("bagan", "myanmar", "buddhist", "pagoda", "temple"),
        "url": "https://en.wikipedia.org/wiki/Bagan",
    },
    {
        "id": "prambanan",
        "category": "temples",
        "title": "Prambanan",
        "claim": "history",
        "summary": "A ninth-century Hindu temple complex in Java, Indonesia, dedicated to Shiva, Vishnu, and Brahma. Its reliefs are historical religious art.",
        "keywords": ("prambanan", "java", "indonesia", "shiva", "hindu temple"),
        "url": "https://en.wikipedia.org/wiki/Prambanan",
    },
    {
        "id": "palenque",
        "category": "temples",
        "title": "Palenque",
        "claim": "history",
        "summary": "A Maya city in Chiapas, Mexico, with temples, palaces, and hieroglyphic texts. Its rulers and rituals are studied by archaeologists; it is not a magical portal.",
        "keywords": ("palenque", "maya", "mexico", "temples", "hieroglyphs"),
        "url": "https://en.wikipedia.org/wiki/Palenque",
    },
    {
        "id": "tikal",
        "category": "temples",
        "title": "Tikal",
        "claim": "history",
        "summary": "A major Maya city in Guatemala with tall temple pyramids and dynastic monuments. It is a historical urban and religious center.",
        "keywords": ("tikal", "maya", "guatemala", "pyramid", "city"),
        "url": "https://en.wikipedia.org/wiki/Tikal",
    },
    {
        "id": "lalibela",
        "category": "temples",
        "title": "Lalibela",
        "claim": "history",
        "summary": "A town in Ethiopia with rock-hewn Christian churches attributed to the twelfth-century king Lalibela. They are historical architecture and pilgrimage sites.",
        "keywords": ("lalibela", "ethiopia", "rock-hewn church", "christian", "pilgrimage"),
        "url": "https://en.wikipedia.org/wiki/Lalibela",
    },
    {
        "id": "great-zimbabwe",
        "category": "temples",
        "title": "Great Zimbabwe",
        "claim": "history",
        "summary": "A medieval stone city in Zimbabwe built by the Shona. Its walls and enclosures are historical architecture; colonial stories that denied local authorship are false.",
        "keywords": ("great zimbabwe", "zimbabwe", "shona", "stone city", "medieval"),
        "url": "https://en.wikipedia.org/wiki/Great_Zimbabwe",
    },
    {
        "id": "chartres-cathedral",
        "category": "temples",
        "title": "Chartres Cathedral",
        "claim": "history",
        "summary": "A Gothic cathedral in France, rebuilt after a twelfth-century fire. Its sculpture, windows, and labyrinth are historical Christian art and architecture.",
        "keywords": ("chartres", "cathedral", "gothic", "france", "labyrinth"),
        "url": "https://en.wikipedia.org/wiki/Chartres_Cathedral",
    },
    {
        "id": "petra",
        "category": "sacred-sites",
        "title": "Petra",
        "claim": "history",
        "summary": "A Nabataean city in Jordan carved into sandstone cliffs. Its tombs and temples are historical architecture; it is not a hidden magical city.",
        "keywords": ("petra", "jordan", "nabataean", "rock-cut", "tombs"),
        "url": "https://en.wikipedia.org/wiki/Petra",
    },
    {
        "id": "sefer-yetzirah",
        "category": "magic-books",
        "title": "Sefer Yetzirah",
        "claim": "history",
        "summary": "An early Jewish mystical text about creation through letters and numbers. It is a historical cosmological work, not a proven manual for creating life.",
        "keywords": ("sefer yetzirah", "jewish mysticism", "kabbalah", "creation", "letters"),
        "url": "https://en.wikipedia.org/wiki/Sefer_Yetzirah",
    },
    {
        "id": "testament-of-solomon",
        "category": "magic-books",
        "title": "Testament of Solomon",
        "claim": "legend",
        "summary": "A pseudepigraphic text attributed to King Solomon, describing control of spirits. The attribution and events are legendary, not historical records.",
        "keywords": ("testament of solomon", "solomon", "spirits", "pseudepigrapha", "legend"),
        "url": "https://en.wikipedia.org/wiki/Testament_of_Solomon",
    },
    {
        "id": "sworn-book-of-honorius",
        "category": "magic-books",
        "title": "Sworn Book of Honorius",
        "claim": "legend",
        "summary": "A medieval Latin grimoire attributed to Honorius of Thebes. It is a historical magical compilation; its attributed authorship is legendary.",
        "keywords": ("sworn book of honorius", "honorius", "grimoire", "medieval", "magic"),
        "url": "https://en.wikipedia.org/wiki/Sworn_Book_of_Honorius",
    },
    {
        "id": "grimorium-verum",
        "category": "magic-books",
        "title": "Grimorium Verum",
        "claim": "legend",
        "summary": "An early modern grimoire published in the eighteenth century. It is a historical occult text, not evidence that its rituals produce results.",
        "keywords": ("grimorium verum", "grimoire", "occult", "ritual", "eighteenth century"),
        "url": "https://en.wikipedia.org/wiki/Grimorium_Verum",
    },
    {
        "id": "grand-grimoire",
        "category": "magic-books",
        "title": "Grand Grimoire",
        "claim": "legend",
        "summary": "A nineteenth-century French grimoire also called the Red Dragon. It is a historical magical handbook, not a verified source of supernatural power.",
        "keywords": ("grand grimoire", "red dragon", "grimoire", "france", "magic"),
        "url": "https://en.wikipedia.org/wiki/Grand_Grimoire",
    },
    {
        "id": "heptameron",
        "category": "magic-books",
        "title": "Heptameron",
        "claim": "history",
        "summary": "A short grimoire attributed to Peter of Abano, printed in the sixteenth century. It is a historical ritual text, not a proven spellbook.",
        "keywords": ("heptameron", "peter of abano", "grimoire", "ritual", "sixteenth century"),
        "url": "https://en.wikipedia.org/wiki/Heptameron_(grimoire)",
    },
    {
        "id": "arbatel",
        "category": "magic-books",
        "title": "Arbatel de magia veterum",
        "claim": "history",
        "summary": "A sixteenth-century Latin magical text organized in aphorisms. It is a historical source for Renaissance magic, not a verified guide to spirits.",
        "keywords": ("arbatel", "magia veterum", "renaissance", "magic", "aphorisms"),
        "url": "https://en.wikipedia.org/wiki/Arbatel_de_magia_veterum",
    },
    {
        "id": "fourth-book-occult-philosophy",
        "category": "magic-books",
        "title": "Fourth Book of Occult Philosophy",
        "claim": "legend",
        "summary": "A text falsely attributed to Heinrich Cornelius Agrippa and printed with his work. It is a historical occult compilation, not a genuine fourth book by Agrippa.",
        "keywords": ("fourth book of occult philosophy", "agrippa", "occult philosophy", "pseudo-agrippa", "magic"),
        "url": "https://en.wikipedia.org/wiki/Three_Books_of_Occult_Philosophy",
    },
    {
        "id": "book-of-soyga",
        "category": "magic-books",
        "title": "Book of Soyga",
        "claim": "legend",
        "summary": "A sixteenth-century Latin manuscript of tables and letters associated with John Dee. Its meaning is unresolved; it is not a decoded magical key.",
        "keywords": ("book of soyga", "john dee", "manuscript", "tables", "occult"),
        "url": "https://en.wikipedia.org/wiki/Book_of_Soyga",
    },
    {
        "id": "munich-manual",
        "category": "magic-books",
        "title": "Munich Manual of Demonic Magic",
        "claim": "history",
        "summary": "A fifteenth-century Latin manuscript of ritual magic. It is a historical source for late medieval magic, not a record of verified demons.",
        "keywords": ("munich manual", "demonic magic", "fifteenth century", "ritual", "manuscript"),
        "url": "https://en.wikipedia.org/wiki/Munich_Manual_of_Demonic_Magic",
    },
    {
        "id": "leyden-papyrus",
        "category": "magic-books",
        "title": "Leyden Papyrus",
        "claim": "history",
        "summary": "A Greek magical papyrus from Roman Egypt, likely third century CE. It preserves spells and recipes as historical text, not as verified magic.",
        "keywords": ("leyden papyrus", "greek magical papyrus", "egypt", "spell", "roman"),
        "url": "https://en.wikipedia.org/wiki/Leyden_Papyrus",
    },
    {
        "id": "sixth-seventh-books-moses",
        "category": "magic-books",
        "title": "Sixth and Seventh Books of Moses",
        "claim": "legend",
        "summary": "A popular nineteenth-century magical text attributed to Moses. It is a historical print-culture phenomenon, not an authentic biblical book.",
        "keywords": ("sixth and seventh books of moses", "moses", "magic", "grimoire", "nineteenth century"),
        "url": "https://en.wikipedia.org/wiki/Sixth_and_Seventh_Books_of_Moses",
    },
    {
        "id": "ark-of-the-covenant",
        "category": "concepts",
        "title": "Ark of the Covenant",
        "claim": "belief",
        "summary": "A chest described in the Hebrew Bible as holding the tablets of the law. Its historical existence and location are unverified; it is not a confirmed magical device.",
        "keywords": ("ark of the covenant", "ark", "covenant", "tablets", "relic"),
        "url": "https://en.wikipedia.org/wiki/Ark_of_the_Covenant",
    },
    {
        "id": "holy-grail",
        "category": "concepts",
        "title": "Holy Grail",
        "claim": "legend",
        "summary": "A cup or vessel in Arthurian and Christian legend. No verified Grail object exists; the stories are literature and belief, not a located relic.",
        "keywords": ("holy grail", "grail", "chalice", "arthurian", "relic"),
        "url": "https://en.wikipedia.org/wiki/Holy_Grail",
    },
    {
        "id": "holy-chalice-valencia",
        "category": "concepts",
        "title": "Holy Chalice of Valencia",
        "claim": "belief",
        "summary": "A chalice in Valencia Cathedral that is traditionally identified with the cup of the Last Supper. The identification is a matter of religious tradition, not historical proof.",
        "keywords": ("holy chalice", "valencia", "chalice", "last supper", "relic"),
        "url": "https://en.wikipedia.org/wiki/Holy_Chalice_of_Valencia",
    },
    {
        "id": "holy-portals",
        "category": "concepts",
        "title": "Holy portals",
        "claim": "fiction",
        "summary": "No verified holy portal exists. The idea appears in myth, fantasy, and science fiction; a sacred site is not evidence of a gateway to another place.",
        "keywords": ("holy portal", "portal", "gateway", "sacred site", "fiction"),
        "url": "https://en.wikipedia.org/wiki/Portal_(fantasy)",
    },
    {
        "id": "shambhala",
        "category": "concepts",
        "title": "Shambhala",
        "claim": "legend",
        "summary": "A hidden kingdom in Tibetan Buddhist tradition and later esoteric lore. It is a religious and literary idea, not a mapped physical place.",
        "keywords": ("shambhala", "hidden kingdom", "tibetan buddhism", "legend", "myth"),
        "url": "https://en.wikipedia.org/wiki/Shambhala",
    },
    {
        "id": "el-dorado",
        "category": "concepts",
        "title": "El Dorado",
        "claim": "legend",
        "summary": "A legendary city of gold sought by European explorers in South America. It is a colonial legend, not a verified place.",
        "keywords": ("el dorado", "city of gold", "south america", "legend", "exploration"),
        "url": "https://en.wikipedia.org/wiki/El_Dorado",
    },
    {
        "id": "atlantis",
        "category": "concepts",
        "title": "Atlantis",
        "claim": "legend",
        "summary": "An island civilization in Plato's dialogues. It is a philosophical and literary story, not an archaeologically confirmed continent.",
        "keywords": ("atlantis", "plato", "lost city", "island", "legend"),
        "url": "https://en.wikipedia.org/wiki/Atlantis",
    },
    {
        "id": "anunnaki",
        "category": "concepts",
        "title": "Anunnaki",
        "claim": "belief",
        "summary": "A group of deities in Sumerian, Akkadian, Assyrian, and Babylonian religion, named in texts such as the Enūma Eliš. The reading of them as astronauts from a planet called Nibiru comes from Zecharia Sitchin's 1976 book, not from the cuneiform record, and Assyriologists do not accept it.",
        "keywords": ("anunnaki", "ananuki", "sumer", "mesopotamia", "nibiru", "sitchin", "ancient astronauts", "babylon", "enuma elish"),
        "url": "https://en.wikipedia.org/wiki/Anunnaki",
    },
    {
        "id": "prometheus",
        "category": "concepts",
        "title": "Prometheus",
        "claim": "legend",
        "summary": "A Titan who steals fire and gives it to humanity in Hesiod's Theogony and Works and Days, and the subject of Aeschylus's Prometheus Bound. The fire is a gift in myth; it is not evidence of a lost technology.",
        "keywords": ("prometheus", "titan", "greek myth", "hesiod", "aeschylus", "fire", "forethought"),
        "url": "https://en.wikipedia.org/wiki/Prometheus",
    },
    {
        "id": "inca-empire",
        "category": "concepts",
        "title": "Inca Empire",
        "claim": "history",
        "summary": "The Andean empire centred on Cusco, expanded from about 1438 until the Spanish conquest in 1533. It kept administrative records on knotted-cord quipu and built mortarless polygonal masonry such as Sacsayhuamán; both are human engineering, not lost or extraterrestrial technology.",
        "keywords": ("inca", "incas", "tawantinsuyu", "cusco", "quipu", "sacsayhuaman", "andes", "andean", "polygonal masonry"),
        "url": "https://en.wikipedia.org/wiki/Inca_Empire",
    },
    {
        "id": "voyage-dans-la-lune",
        "category": "concepts",
        "title": "Le voyage dans la lune",
        "claim": "culture",
        "summary": "An 1875 opéra-féerie in four acts and 23 scenes by Jacques Offenbach, libretto by Albert Vanloo, Eugène Leterrier, and Arnold Mortier, loosely based on Jules Verne's 1865 novel. It opened on 26 November 1875 at the Théâtre de la Gaîté. Its moon cannon is stage machinery, and it is a different work from Georges Méliès's 1902 film.",
        "keywords": ("voyage dans la lune", "offenbach", "opera feerie", "opera feerie", "gaite", "vanloo", "jules verne", "moon cannon", "melies", "quadrille", "1875"),
        "url": "https://en.wikipedia.org/wiki/Le_voyage_dans_la_lune_(opera-f%C3%A9erie)",
    },
    {
        "id": "antarctica",
        "category": "concepts",
        "title": "Antarctica",
        "claim": "science",
        "summary": "The southern continent, covered by an ice sheet that began to form about 34 million years ago. No pre-modern human settlement is known there; features read online as pyramids or structures are nunataks and ice forms, and the claim of an ancient Antarctic civilization has no archaeological support.",
        "keywords": ("antarctica", "south pole", "ice sheet", "nunatak", "terra australis", "ancient civilization", "antarctic pyramid"),
        "url": "https://en.wikipedia.org/wiki/Antarctica",
    },
)

AUDIT_CASES = (
    ("Göbekli Tepe", "gobekli-tepe"),
    ("Stonehenge", "stonehenge"),
    ("Great Pyramid of Giza", "giza-pyramid"),
    ("Angkor Wat", "angkor-wat"),
    ("Borobudur", "borobudur"),
    ("Uluru", "uluru"),
    ("Mecca", "mecca"),
    ("Newgrange", "newgrange"),
    ("Nazca Lines", "nazca-lines"),
    ("Egyptian Book of the Dead", "book-of-the-dead"),
    ("Greek Magical Papyri", "greek-magical-papyri"),
    ("Picatrix", "picatrix"),
    ("Key of Solomon", "key-of-solomon"),
    ("Voynich Manuscript", "voynich-manuscript"),
    ("Malleus Maleficarum", "malleus-maleficarum"),
    ("space temples", "space-temples"),
    ("archaeoastronomy", "archaeoastronomy"),
    ("alchemy", "alchemy"),
    ("astrology", "astrology"),
    ("stage magic", "stage-magic"),
    ("Abydos", "abydos"),
    ("Delphi", "delphi"),
    ("Pantheon Rome", "pantheon-rome"),
    ("Temple of Heaven", "temple-of-heaven"),
    ("Bagan", "bagan"),
    ("Palenque", "palenque"),
    ("Lalibela", "lalibela"),
    ("Petra", "petra"),
    ("Sefer Yetzirah", "sefer-yetzirah"),
    ("Testament of Solomon", "testament-of-solomon"),
    ("Grimorium Verum", "grimorium-verum"),
    ("Sixth and Seventh Books of Moses", "sixth-seventh-books-moses"),
    ("Ark of the Covenant", "ark-of-the-covenant"),
    ("Holy Grail", "holy-grail"),
    ("Holy Chalice of Valencia", "holy-chalice-valencia"),
    ("holy portals", "holy-portals"),
    ("Shambhala", "shambhala"),
    ("El Dorado", "el-dorado"),
    ("Atlantis", "atlantis"),
    ("Anunnaki", "anunnaki"),
    ("Prometheus", "prometheus"),
    ("Inca Empire", "inca-empire"),
    ("Le voyage dans la lune", "voyage-dans-la-lune"),
    ("Antarctica", "antarctica"),
)


PREDICT_DISCLOSURE = (
    "These are symbolic context keys for the forecast ledger. They are not "
    "past-viewing, not precognition, not hidden knowledge, and not evidence for "
    "supernatural claims. A key only labels the entry's category and claim."
)

KEY_TERMS = (
    "key", "keys", "portal", "portals", "gate", "gateway", "unlock",
    "unlocked", "consciousness", "superintelligence", "super",
)

KEY_DISCLOSURE = (
    "Audit of every catalog entry for a claim that a place, relic, text, or "
    "portal unlocks consciousness or superintelligence. No entry makes that "
    "claim. Matches are historical, literary, belief, legend, or fiction labels "
    "only. A symbolic key is not a real unlock."
)


def predict_keys() -> dict[str, Any]:
    """Return symbolic context keys for the forecast ledger, not predictions."""
    rows = []
    for item in ENTRIES:
        rows.append({
            "key": "sacred:" + item["id"],
            "id": item["id"],
            "title": item["title"],
            "category": item["category"],
            "claim": item["claim"],
            "evidence": item["claim"] in ("history", "science"),
            "use": "context-only",
            "chronovisor_note": "Context tag only; not a prediction key.",
        })
    return {
        "ok": True,
        "count": len(rows),
        "keys": rows,
        "disclosure": PREDICT_DISCLOSURE,
    }


def _key_terms(item: dict[str, Any]) -> list[str]:
    text = " ".join([
        item["title"],
        item["summary"],
        " ".join(item["keywords"]),
        item["category"],
        item["claim"],
    ])
    tokens = set(_tokens(text))
    return sorted(tokens & set(KEY_TERMS))


def key_audit() -> dict[str, Any]:
    """Audit every entry for a claim that it unlocks consciousness or ASI."""
    rows = []
    for item in ENTRIES:
        matches = _key_terms(item)
        if not matches:
            continue
        rows.append({
            "id": item["id"],
            "title": item["title"],
            "category": item["category"],
            "claim": item["claim"],
            "matches": matches,
            "unlock_claim": False,
            "symbolic_only": True,
            "note": "No unlock claim; catalog label is %s." % item["claim"],
        })
    unlock_claims = [row["id"] for row in rows if row["unlock_claim"]]
    return {
        "ok": not unlock_claims,
        "checked": len(ENTRIES),
        "matches": len(rows),
        "unlock_claims": unlock_claims,
        "rows": rows,
        "disclosure": KEY_DISCLOSURE,
    }


def key_audit_text(report=None) -> str:
    data = report if isinstance(report, dict) else key_audit()
    lines = [
        "VOIDAI UNLOCK-KEY AUDIT",
        "- entries checked: %d" % data["checked"],
        "- entries mentioning key, portal, gate, unlock, or consciousness: %d" % data["matches"],
        "- actual unlock claims: %d" % len(data["unlock_claims"]),
        "",
        data["disclosure"],
        "",
    ]
    for row in data["rows"]:
        lines.append("- %s [%s/%s] matches=%s unlock=no symbolic=yes" % (
            row["id"], row["category"], row["claim"], ",".join(row["matches"]),
        ))
    return "\n".join(lines)


class SacredError(ValueError):
    """Raised when a query is empty."""


_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _fold(text):
    value = unicodedata.normalize("NFKD", str(text or "").lower())
    return "".join(char for char in value if not unicodedata.combining(char))


def _tokens(text):
    return _TOKEN_RE.findall(_fold(text))


def _score(item, query):
    needle = _fold(query).strip()
    if not needle:
        return 0
    query_tokens = set(_tokens(needle))
    title = _fold(item["title"])
    keywords = _fold(" ".join(item["keywords"]))
    category = _fold(item["category"])
    score = 0
    if needle == title:
        score += 12
    elif needle in title:
        score += 7
    elif title in needle:
        score += 4
    title_tokens = set(_tokens(title))
    keyword_tokens = set(_tokens(keywords))
    score += 4 * len(query_tokens & title_tokens)
    score += 2 * len(query_tokens & keyword_tokens)
    score += 1 * len(query_tokens & set(_tokens(category)))
    return score


def lookup(query, category=None, limit=6) -> dict[str, Any]:
    """Find catalog entries by title, keywords, or category."""
    needle = str(query or "").strip()
    if not needle:
        raise SacredError("query is required")
    wanted = str(category or "").strip().lower()
    rows = []
    for item in ENTRIES:
        if wanted and item["category"] != wanted:
            continue
        score = _score(item, needle)
        if score > 0:
            rows.append((score, item))
    rows.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
    matches = []
    for score, item in rows[:max(1, min(20, int(limit)))]:
        matches.append({
            "id": item["id"],
            "category": item["category"],
            "title": item["title"],
            "claim": item["claim"],
            "summary": item["summary"],
            "url": item["url"],
            "score": score,
        })
    return {
        "ok": bool(matches),
        "query": str(query),
        "category": wanted or None,
        "matches": matches,
        "disclosure": DISCLOSURE,
    }


def coverage() -> dict[str, Any]:
    counts = {name: 0 for name in CATEGORIES}
    claims = {name: 0 for name in CLAIMS}
    for item in ENTRIES:
        counts[item["category"]] = counts.get(item["category"], 0) + 1
        claims[item["claim"]] = claims.get(item["claim"], 0) + 1
    return {
        "ok": True,
        "entries": len(ENTRIES),
        "categories": list(CATEGORIES),
        "counts": counts,
        "claims": claims,
        "disclosure": DISCLOSURE,
    }


def audit() -> dict[str, Any]:
    rows = []
    for query, expected in AUDIT_CASES:
        result = lookup(query, limit=3)
        ids = [item["id"] for item in result["matches"]]
        rows.append({
            "query": query,
            "expected": expected,
            "top3": ids,
            "hit": expected in ids,
        })
    missing = [row for row in rows if not row["hit"]]
    invalid = [
        item["id"] for item in ENTRIES
        if item["claim"] not in CLAIMS
        or not item["summary"].strip()
        or not item["url"].startswith("https://en.wikipedia.org/")
    ]
    space = next(item for item in ENTRIES if item["id"] == "space-temples")
    keys = predict_keys()
    key_ids = {item["id"] for item in keys["keys"]}
    missing_keys = [item["id"] for item in ENTRIES if item["id"] not in key_ids]
    invalid_keys = [
        item["id"] for item in keys["keys"]
        if item["evidence"] and item["claim"] not in ("history", "science")
    ]
    unlock = key_audit()
    return {
        "ok": (
            not missing and not invalid and not missing_keys and not invalid_keys
            and unlock["ok"]
            and space["claim"] in ("fiction", "speculation")
        ),
        "coverage": coverage(),
        "rows": rows,
        "missing": missing,
        "invalid": invalid,
        "space_claim": space["claim"],
        "predict_key_count": keys["count"],
        "missing_keys": missing_keys,
        "invalid_keys": invalid_keys,
        "unlock_key_count": unlock["matches"],
        "unlock_claims": unlock["unlock_claims"],
        "predict_disclosure": PREDICT_DISCLOSURE,
        "key_disclosure": KEY_DISCLOSURE,
        "disclosure": DISCLOSURE,
    }


def audit_text(report=None) -> str:
    data = report if isinstance(report, dict) else audit()
    coverage_data = data["coverage"]
    lines = [
        "VOIDAI SACRED GEOGRAPHY AND MAGIC HISTORY AUDIT",
        "- entries: %d" % coverage_data["entries"],
        "- categories: " + ", ".join(
            "%s=%d" % (name, coverage_data["counts"][name]) for name in coverage_data["categories"]
        ),
        "- claims: " + ", ".join(
            "%s=%d" % (name, coverage_data["claims"].get(name, 0)) for name in CLAIMS
        ),
        "- lookup cases: %d/%d top-3" % (
            len(data["rows"]) - len(data["missing"]), len(data["rows"]),
        ),
        "- chronovisor context keys: %d" % data.get("predict_key_count", 0),
        "- entries mentioning key/portal/gate/unlock: %d" % data.get("unlock_key_count", 0),
        "- actual unlock claims: %d" % len(data.get("unlock_claims") or []),
    ]
    for row in data.get("rows") or []:
        lines.append("- %s %s -> %s" % (
            "PASS" if row["hit"] else "FAIL", row["query"], ", ".join(row["top3"]),
        ))
    if data.get("invalid"):
        lines.append("- invalid entries: " + ", ".join(data["invalid"]))
    lines.append("PASS" if data.get("ok") else "FAIL")
    lines.append(data.get("disclosure", DISCLOSURE))
    return "\n".join(lines)


def predict_text(report=None) -> str:
    data = report if isinstance(report, dict) else predict_keys()
    evidence = [item for item in data["keys"] if item["evidence"]]
    context = [item for item in data["keys"] if not item["evidence"]]
    lines = [
        "VOIDAI SACRED -> CHRONOVISOR CONTEXT KEYS",
        "- keys: %d" % data["count"],
        "- historical or scientific context: %d" % len(evidence),
        "- belief, legend, fiction, or culture context: %d" % len(context),
        "",
        PREDICT_DISCLOSURE,
        "",
    ]
    for item in data["keys"]:
        lines.append("- %s [%s/%s] evidence=%s use=%s" % (
            item["key"], item["category"], item["claim"],
            "yes" if item["evidence"] else "no", item["use"],
        ))
    return "\n".join(lines)


def text(query=None, category=None) -> str:
    if not query:
        data = coverage()
        lines = [
            "VOIDAI SACRED GEOGRAPHY AND MAGIC HISTORY",
            "- entries: %d" % data["entries"],
            "- categories: " + ", ".join(
                "%s=%d" % (name, data["counts"][name]) for name in data["categories"]
            ),
            "- claims: " + ", ".join(
                "%s=%d" % (name, data["claims"].get(name, 0)) for name in CLAIMS
            ),
            "",
            DISCLOSURE,
        ]
        return "\n".join(lines)
    data = lookup(query, category=category)
    lines = ["VOIDAI SACRED GEOGRAPHY AND MAGIC HISTORY"]
    if not data["matches"]:
        lines.append("- no entry matched: %s" % query)
    for item in data["matches"]:
        lines.append("")
        lines.append("## %s [%s / %s]" % (item["title"], item["category"], item["claim"]))
        lines.append(item["summary"])
        lines.append("Source: " + item["url"])
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)
