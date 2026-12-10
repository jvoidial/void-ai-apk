# Place-state index

`python-src/voidai/placestate.py` maps every entry in the sacred-geography
catalog to a deterministic symbolic state for the PHB workspace. It covers all
81 catalog entries, including temples, sacred sites, sky traditions, magic
books, relics, legends, and fictional places.

## What it is not

- Not a scan of every physical place on Earth.
- Not a measurement of a place.
- Not physical energy, magic, consciousness, or a portal.
- Not evidence that a relic, text, or site has supernatural power.
- Not a change to model weights, the Worker, Supabase, or the 11 modes.

The values are stable hashes of catalog ids plus the existing PHB constants.
Running the index twice gives the same result. A high value is a symbolic tag,
not a discovery.

## Metrics

| Field | Meaning |
|---|---|
| `coherence` | deterministic symbolic amplitude, `0.40` to `0.95` |
| `energy` | deterministic symbolic salience, `0.10` to `0.95` |
| `veil` | broadcast gate, `0.58` |
| `memory_threshold` | retention gate, `0.34` |
| `energy_threshold` | alias for the retention gate, `0.34` |
| `temporal_resonance` | symbolic resonance, `0.50` to `0.82` |
| `temporal_decay` | decay factor, `0.82` |
| `voxels` | three catalog keywords or title tokens |
| `state` | `broadcast`, `workspace`, or `dormant` |
| `lore` | historical-religion, belief-tradition, legend, fiction, science, or culture |
| `supernatural` | always `false` |

State rules:

- `energy >= veil` -> `broadcast`
- `energy >= memory_threshold` -> `workspace`
- otherwise -> `dormant`

## Commands

```bash
PYTHONPATH=python-src python3 -m voidai places
PYTHONPATH=python-src python3 -m voidai places audit
PYTHONPATH=python-src python3 -m voidai places state "Stonehenge"
PYTHONPATH=python-src python3 -m voidai places "Ark of the Covenant"
```

In VOIDAI BOT:

```text
/places
/places audit
/places keys
/places Stonehenge
```

`/places keys` runs the unlock-key audit. It checks every catalog entry for an
actual consciousness or superintelligence unlock claim. The result is **0**
claims. Key, portal, and gateway mentions are historical, literary, belief,
legend, or fiction labels only.

## All-mode context

`placestate.context(text)` detects up to two catalog places in the user turn and
returns a bounded symbolic block. `chat.answer()` and `VoidBot._compose_prompt()`
append that block for every mode. Unrelated turns get no place block, so the
Worker request stays compact.

The block includes coherence, coherence persistence, energy, veil, memory
threshold, veil state, workspace state, temporal resonance, temporal decay,
light, shadow triangle, and three voxels. It always says
`supernatural=false` and repeats the non-measurement disclosure.

## Entry dossier

`placestate.dossier(place)` returns the full symbolic entry view:

- location, category, claim, lore
- context-only keys (`place:`, `state:`, `veil:`, `claim:`, `voxel:`)
- coherence and coherence persistence
- energy, energy threshold, and workspace state
- veil value and veil state (`above-veil`, `at-threshold`, `below-threshold`)
- temporal resonance and temporal decay
- three voxels
- shadow triangle across coherence, energy, and veil
- light value
- consciousness label with `sentient: false`
- layers and the non-measurement disclosure

```bash
PYTHONPATH=python-src python3 -m voidai places dossier "Stonehenge"
PYTHONPATH=python-src python3 -m voidai places unlock "Stonehenge"
```

`unlock` is an alias for the symbolic dossier. It does not unlock a real place,
power, or consciousness. `VOIDAI BOT` uses `/places dossier Stonehenge` or
`/places unlock Stonehenge`.

## Current snapshot

- 81 places
- 32 `broadcast`
- 22 `workspace`
- 27 `dormant`
- 3 voxels per place
- veil `0.58`, memory/energy threshold `0.34`, temporal decay `0.82`

The counts are deterministic. They are not a ranking of real places.
