# Atlas and Word Keys

`python-src/voidai/atlas.py` is a bounded local index across the existing
catalogs:

| Source | Entries | Content |
| --- | ---: | --- |
| `sacred` | 81 | temples, sacred sites, sky-and-space, magic books, concepts |
| `codex` | 16 | Houdini, Da Vinci, Jesus, DNA, scrolls, codices |
| `mindscape` | 49 | brain, consciousness theories, practices, history, symbolic |
| `books` | 57 | classic literature, philosophy, religion, science |
| `knowledge` | 59 | Wikipedia-linked science and reference entries |
| `substrate` | 32 | symbolic metrics, physics, matter, DNA/RNA/mtDNA |
| `earth` | 46 | continents, oceans, regions, Earth systems |
| `metrics` | 34 | coherence, persistence, energy, veil, voxels, thresholds, decay |
| `longevity` | 32 | longevity, aging, immortality, resurrection, historical Jesus |
| `atlas` | 20 | paintings, records, manuscripts, portals, Vitruvian, layers |
| `magic` | 17 | Kabbalah and world magic timeline, labelled history, belief, or culture |

Total: 443 entries and 2,871 word keys.

## Word keys

`word_keys()` builds one deterministic key per indexed content word:

```text
word:vitruvian -> mindscape:vitruvian-geometry, atlas:vitruvian-man, atlas:vitruvian-layers
word:dna       -> codex:dna, knowledge:biology-dna, ...
word:portal    -> atlas:portal-architecture, ...
```

A word key is a retrieval label. It is not a secret key, password, cipher, or
unlock. The index covers every content word in the catalog, not every word in
every language or every book ever written.

## Commands

```bash
PYTHONPATH=python-src python3 -m voidai atlas
PYTHONPATH=python-src python3 -m voidai atlas audit
PYTHONPATH=python-src python3 -m voidai atlas words
PYTHONPATH=python-src python3 -m voidai atlas word vitruvian
PYTHONPATH=python-src python3 -m voidai atlas "Vitruvian Man"
PYTHONPATH=python-src python3 -m voidai atlas "portals"
```

BOT:

```text
/atlas
/atlas audit
/atlas words
/atlas word vitruvian
/atlas "Vitruvian Man"
```

## All-mode context

`atlas.context(text)` returns a compact `[ATLAS]` block when a title, keyword, or
strong catalog match is present. `chat.answer()` and
`VoidBot._compose_prompt()` append it in every local mode. The block includes
matching entries, their word keys, and the boundary statement.

## Boundary

The atlas found zero verified secret claims, zero consciousness unlock claims,
and zero real portal claims. Temples are historical or religious sites.
Paintings are art. Manuscripts and scrolls are historical objects. Portals are
architectural gateways. The Vitruvian and consciousness layers are symbolic
control and visualization models, not anatomy, physics, sentience, or a hidden
key.
