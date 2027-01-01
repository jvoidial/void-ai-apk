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
| `science` | 63 | constants, identities, thresholds, decays, entanglement bounds, dated milestones, open problems |

Total: 448 base entries. The base and derived catalog expose 3,300 indexed
word keys, and every key resolves to entries across the full read.

## Full read and expansion

`python-src/voidai/atlas_expand.py` derives a read-only expansion from the live
symbolic modules:

- 24 geometry atlas shapes, 18 scan sections, and 10 generative families
- 6 PHB layers and 5 reasoning circuits
- 5 veil, energy, decay, narrative, and voxel thresholds
- 12 VOIDAI modes
- PHB, Vitruvian, vortex/Godcode, energy/veil, system AI, and atlas surfaces
- 23 forecast domains covering science, math, magic/Kabbalah, and the boundary
- 18 science, mind, and health reference entries for hydrogen, particle
  colliders, antimatter, dark matter, viruses, disease, cures, vaccines,
  antibiotics, mathematics, Schumann modes, KPI, chaos theory, radio frequency,
  frequency, decoding, the evidence boundary, and the health-index boundary

That is 128 derived entries. `atlas.read()` returns the base atlas, custom
entries, and the expansion; a fresh install therefore reads 576 entries.

```bash
PYTHONPATH=python-src python3 -m voidai atlas read
PYTHONPATH=python-src python3 -m voidai atlas read "geometry timeline"
PYTHONPATH=python-src python3 -m voidai atlas expansion vortex
PYTHONPATH=python-src python3 -m voidai atlas read --limit 0 --json
```

## Atlas index

`atlas.index()` is the explicit index of the atlas: one row per entry with its
source, category, claim, title, and keywords, plus the counts behind it.

- 448 entries across 11 sources (sacred 81, knowledge 59, books 57, mindscape
  49, earth 46, metrics 39, longevity 32, substrate 32, atlas 20, magic 17,
  codex 16)
- 3,324 word keys and 1,951 keyword links
- claims stay bounded: science, history, culture, symbolic, belief, legend,
  philosophy, boundary, art, record, fiction, hypothesis, speculation,
  medicine

```bash
PYTHONPATH=python-src python3 -m voidai atlas index
PYTHONPATH=python-src python3 -m voidai atlas index all --json --limit 0
```

## Universal local index

`atlas.universe()` adds every local knowledge-pack entry to the atlas view. It
does not add a new factual claim; it makes the existing packs searchable from
the same dictionary surface.

- 1,918 local entries: 576 atlas entries plus 1,347 pack entries
- 7,833 indexed word keys across the combined catalog
- `atlas.pack_rows()` keeps the pack provenance in `source_id`
- `atlas.universe_lookup()` searches all local entries
- `atlas.universe_stats()` reports sources and counts

```bash
PYTHONPATH=python-src python3 -m voidai atlas universe
PYTHONPATH=python-src python3 -m voidai atlas universe "Milne rationality"
PYTHONPATH=python-src python3 -m voidai symbolic universe "bio-resonator"
PYTHONPATH=python-src python3 -m voidai symbolic define "NIST CODATA"
```

The universal index is still a bounded local catalog. It is not live search,
not a complete model of all reality, and not a claim that every answer exists in
the index. Pack entries retain their own license, source, and disclosure.

Custom entries are stored per user at `VOIDAI_HOME/users/<id>/atlas_entries.json`
with mode 0600, capped at 500, and validated for an HTTPS reference and a known
claim label:

```bash
PYTHONPATH=python-src python3 -m voidai atlas add \
  --title "Kabbalah source note" \
  --summary "A bounded, source-linked note." \
  --url "https://example.com/source" \
  --claim history --category magic --keyword kabbalah

PYTHONPATH=python-src python3 -m voidai atlas custom
PYTHONPATH=python-src python3 -m voidai atlas remove <id>
```

The expansion and custom entries are read-only or local records. They do not
create a physical measurement, a portal, a magic effect, or a consciousness
unlock.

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
/atlas read
/atlas read geometry
/atlas expansion vortex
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

## Science index

`python-src/voidai/science.py` carries 63 entries in `science.INDEX` and they are
merged into the atlas as source `science`:

| Category | Entries | Content |
| --- | ---: | --- |
| physics | 26 | constants and derived values, thresholds, half-lives, entanglement bounds |
| history | 16 | dated milestones, Principia 1687 through AlphaFold 2020 |
| mathematics | 12 | Millennium problems, Collatz, Goldbach, twin primes, Fermat, four colour |
| chemistry | 4 | Avogadro, gas constant, Faraday, shell capacity |
| geometry | 4 | Euler characteristic, golden ratio, Pythagoras, Platonic solids |
| astronomy | 1 | Kepler third law |
| total | 63 | 28 numeric and recomputed, 9 open, 3 solved |

Every numeric entry carries a `compute` expression. `verify_index()` evaluates it
and compares the result with the stated value:

    PYTHONPATH=python-src python3 -c "from voidai import science; print(science.verify_index())"

An empty list means the file agrees with itself. This is how a typo in a constant
is caught: the first run of the check found the Kepler value off by 431 seconds.

The index does not solve anything. `science.open_problems()` lists the ones that
are open, and `science.millennium()` shows six open and one solved, Poincare by
Perelman. Claims that are experiments or theorems say so in `status` instead of
borrowing the authority of a number.
