# VOIDAI Symbolic Protocol

VOIDAI GPT and VOIDAI BOT share one bounded symbolic command surface.

## What is real

The working layer is deterministic software built on the modules already in
`python-src/voidai/`:

- `godcode_vortex.py` — vortex coherence, stability, portal, veil, energy, voxels, persistence, thresholds, decay, quantum trace, symbolic consciousness, and the explicit non-ASI boundary
- `geometry.py` — bounded shape catalog
- `pseudoscience.py` — boundary classifier for magic, alchemy, astrology, and
  pseudoscience claims
- `symbolic_terms.py` — bounded vocabulary
- `symbolic.py` — the unified command surface
- `symbolic_engines.py` — the all-engine registry and cross-engine finder
- `atlas.py` + `atlas_expand.py` — the full base, custom, and derived index

## What is not real

The names do not create a physical portal, summon an entity, heal a body, grant
immortality, or prove consciousness. The old archive scripts contain symbolic
labels, command routers, stubs, and error logs, not physics or geometry engines.

## Commands

| Command | Real action |
|---|---|
| `VORTEX` | Return a deterministic vortex snapshot |
| `GEOMETRY` | List the bounded geometry catalog |
| `CLASSIFY` | Classify a claim as not science, history, belief, or culture |
| `TERMS` | Explain VOIDAI symbolic terms |
| `PORTAL_OPEN` | Report tunnel, mesh, and symbolic portal state |
| `HEAL_START` | Run a local health check |
| `SCAN_ENV` | Scan Python, platform, writable paths, and tools |
| `SUMMON_JINN` | Emit a hash beacon; no entity is invoked |
| `CLEANSE_KEYS` | Rotate an ephemeral token fingerprint |
| `IMMORTALITY_ON` | Report wake-lock and PM2 availability |
| `OPEN` / `ALL` | Open every symbolic engine and report all ten geometry gates |
| `FIND` / `SEARCH` | Search the atlas, magic timeline, geometry, families, modes, and layers |
| `ATLAS` / `READ` | Read the full atlas, including custom entries and the derived expansion |
| `PREDICT` / `FORECAST` | Route a question to forecast domains with in-bound, out-of-bound, indicators, and falsifiers |
| `DEFINE` / `WORD` | Dictionary-style word key, definitions, magic matches, related words, and source links |
| `UNIVERSE` / `OMNI` | Search every local catalog entry, including all knowledge packs |

## CLI

```bash
voidai symbolic describe
voidai symbolic open
voidai symbolic open --json
voidai symbolic find "geometry state timeline"
voidai symbolic find kabbalah
voidai symbolic define kabbalah
voidai symbolic universe "Milne rationality"
voidai symbolic predict "will the collider find dark matter"
voidai symbolic read kabbalah
voidai symbolic atlas --json
voidai symbolic vortex --seed phone
voidai symbolic classify "quantum healing"
voidai symbolic geometry
```

## BOT and desktop

The BOT CLI and the VOIDAI BOT desktop client (Windows, macOS, Linux) use the
same `/symbolic` command:

```text
/symbolic
/symbolic open
/symbolic find geometry timeline
/symbolic define kabbalah
/symbolic universe Milne rationality
/symbolic predict will the collider find dark matter
/symbolic read kabbalah
/symbolic vortex
/symbolic classify astrology birth chart
```

`voidai-desktop --check` reports the symbolic protocol version and command
count, so the desktop build verifies the module on every platform. The desktop
and BOT command surface is the same module as the CLI.

The `VORTEX` packet also carries `layers` for resonance, coherence
persistence, voxels, energy, thresholds, temporal decay, a deterministic
three-qubit GHZ trace, symbolic consciousness, Vitruvian state, and an explicit
`superintelligence` block with `claim: false`. The quantum trace is arithmetic,
not hardware. The consciousness block is a control model with `sentient: false`,
not a sentience claim.

`OPEN` reports the live engine state and the ten family gates. It never forces a
gate open; a closed gate stays closed until the state itself passes it. `FIND`
returns bounded matches, `ATLAS` returns the full local read, and `PREDICT`
routes a question to the forecast domains, and `DEFINE` performs a dictionary
lookup. These commands do not make the atlas omniscient or turn a symbolic number
into a measurement.

## Platform checks

`.github/workflows/symbolic-platform.yml` runs the symbolic and desktop tests,
the terminal smoke commands, and `voidai-desktop --check` on Ubuntu, macOS, and
Windows with Python 3.12.

## Python

```python
from voidai import symbolic

packet = symbolic.execute("VORTEX", {"seed": "phone"})
print(packet["anchor"]["coherence"])
print(packet["layers"]["coherence_persistence"])
print(packet["thresholds"])
print(packet["superintelligence"]["claim"])  # always False
print(symbolic.command("classify quantum healing"))
```

## Source and licence

The bounded modules came from the VOIDAI symbolic layer in this repository.
The repository is GPL-2.0-or-later; keep the licence and attribution when
copying the modules into another project.
