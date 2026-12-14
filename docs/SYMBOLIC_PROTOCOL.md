# VOIDAI Symbolic Protocol

VOIDAI GPT and VOIDAI BOT share one bounded symbolic command surface.

## What is real

The working layer is deterministic software built on the modules already in
`python-src/voidai/`:

- `godcode_vortex.py` — vortex coherence, stability, portal, veil, energy, voxels
- `geometry.py` — bounded shape catalog
- `pseudoscience.py` — boundary classifier for magic, alchemy, astrology, and
  pseudoscience claims
- `symbolic_terms.py` — bounded vocabulary
- `symbolic.py` — the unified command surface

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

## CLI

```bash
voidai symbolic describe
voidai symbolic vortex --seed phone
voidai symbolic classify "quantum healing"
voidai symbolic geometry
```

## BOT and desktop

The BOT CLI and the VOIDAI BOT desktop client (Windows, macOS, Linux) use the
same `/symbolic` command:

```text
/symbolic
/symbolic vortex
/symbolic classify astrology birth chart
```

`voidai-desktop --check` reports the symbolic protocol version and command
count, so the desktop build verifies the module on every platform.

## Platform checks

`.github/workflows/symbolic-platform.yml` runs the symbolic and desktop tests,
the terminal smoke commands, and `voidai-desktop --check` on Ubuntu, macOS, and
Windows with Python 3.12.

## Python

```python
from voidai import symbolic

packet = symbolic.execute("VORTEX", {"seed": "phone"})
print(packet["anchor"]["coherence"])
print(symbolic.command("classify quantum healing"))
```

## Source and licence

The bounded modules came from the VOIDAI symbolic layer in this repository.
The repository is GPL-2.0-or-later; keep the licence and attribution when
copying the modules into another project.
