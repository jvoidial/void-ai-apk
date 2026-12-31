# Sacred geography and magic history

`python-src/voidai/sacred.py` is a bounded reference catalog of temples, sacred
sites, sky traditions, and magical texts. It is not an exhaustive list, not a
travel guide, and not a claim of supernatural power.

## Boundary

- Magic is treated as religion, folklore, stage illusion, or fiction.
- No entry proves that a spell, relic, book, or place has supernatural effect.
- "Space temples" are fiction or speculation. No verified temple exists in
  space.
- A threshold in the symbolic consciousness layer is a control gate, not a
  metaphysical key. There is no key to consciousness or superintelligence in
  this catalog.

## Coverage

| Category | Entries | Examples |
|---|---:|---|
| temples | 26 | Göbekli Tepe, Stonehenge, Great Pyramid, Karnak, Parthenon, Hagia Sophia, Angkor Wat, Borobudur, Teotihuacan, Chichen Itza, Machu Picchu, Abydos, Dendera, Delphi, Eleusis, Pantheon, Ziggurat of Ur, Temple of Heaven, Ise, Bagan, Prambanan, Palenque, Tikal, Lalibela, Great Zimbabwe, Chartres |
| sacred-sites | 8 | Uluru, Mount Fuji, Jerusalem, Mecca, Varanasi, Lhasa, Vatican City, Petra |
| sky-and-space | 8 | Newgrange, Chaco Canyon, Nazca Lines, archaeoastronomy, constellations, Moon, Mars, space temples |
| magic-books | 22 | Egyptian Book of the Dead, Greek Magical Papyri, Corpus Hermeticum, Picatrix, Key of Solomon, Lesser Key of Solomon, Book of Abramelin, Voynich Manuscript, Codex Gigas, Malleus Maleficarum, Sefer Yetzirah, Testament of Solomon, Sworn Book of Honorius, Grimorium Verum, Grand Grimoire, Heptameron, Arbatel, Fourth Book of Occult Philosophy, Book of Soyga, Munich Manual, Leyden Papyrus, Sixth and Seventh Books of Moses |
| concepts | 22 | witchcraft, alchemy, astrology, occult, grimoire, stage magic, supernatural magic, relic, pilgrimage, sacred geography, Ark of the Covenant, Holy Grail, Holy Chalice of Valencia, holy portals, Shambhala, El Dorado, Atlantis, Anunnaki, Prometheus, Inca Empire, Le voyage dans la lune, Antarctica |

Every entry carries a `claim` label: `history`, `belief`, `legend`, `fiction`,
`science`, or `culture`. The label tells you what kind of statement the summary
is making.

## Commands

```bash
python3 scripts/eval_sacred.py
PYTHONPATH=python-src python3 -m voidai sacred audit
PYTHONPATH=python-src python3 -m voidai sacred "Stonehenge"
PYTHONPATH=python-src python3 -m voidai sacred keys
PYTHONPATH=python-src python3 -m voidai sacred
PYTHONPATH=python-src python3 -m voidai places state "Stonehenge"
PYTHONPATH=python-src python3 -c 'from voidai import sacred; print(sacred.text("Stonehenge"))'
```

`python-src/voidai/placestate.py` gives every catalog entry a deterministic
symbolic coherence, energy, veil, memory-threshold, voxel, resonance, and decay
tag. See [PLACE_STATE.md](PLACE_STATE.md). The tags are not measurements of a
physical place and not evidence of magic.

## Unlock-key audit

`sacred.key_audit()` checks all 81 entries for a claim that a place, relic,
text, or portal unlocks consciousness or superintelligence.

Result: **0 actual unlock claims**. Seven entries mention key, portal, or
gateway language: Teotihuacan, Lhasa, Key of Solomon, Lesser Key of Solomon,
Palenque, Book of Soyga, and holy portals. Every one is labeled `history`,
`belief`, `legend`, or `fiction`. A symbolic key is not a real unlock.

```bash
PYTHONPATH=python-src python3 -m voidai sacred keyaudit
```

VOIDAI BOT exposes the same audit through `/places keys`.

`voidai places dossier "Stonehenge"` and `/places unlock Stonehenge` return the
symbolic entry dossier: location, context-only keys, coherence persistence,
energy threshold, veil state, temporal resonance and decay, voxels, shadow
triangle, light, and a `sentient: false` workspace label. `unlock` is a
symbolic view, not a real unlock.

## Chronovisor context keys

`sacred.predict_keys()` emits one `sacred:<id>` context key per entry for the
symbolic forecast ledger. A key only labels the entry's category and claim. It
is not past-viewing, not precognition, not hidden knowledge, and not evidence
for a supernatural claim. Keys whose claim is `belief`, `legend`, `fiction`, or
`culture` are marked `evidence=false`.

The audit checks entry count, category coverage, labels, source URLs, 39 lookup
cases, and full chronovisor-key coverage. It exits non-zero if an expected entry
is missing, an entry has an invalid label, or a key is missing.

## Adding entries

Keep summaries short and source-linked. Use Wikipedia or another stable
reference. Do not add a claim that a ritual, relic, or place has verified
supernatural power. Use `fiction` or `speculation` for space temples, fictional
grimoires, and unverified legends.
