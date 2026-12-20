# The planet model: voxels, reference modes, and veil keys

`voidai planet` is a bounded model of Earth's shells, not a simulation of the
Earth. It does three things and refuses a fourth.

## What it models

A sphere sampled on a grid of at most 16 x 16 x 16 cells. Each voxel is labelled
by the shell its centre falls in. Shell radii are approximate published values
normalised to the surface radius (6371 km):

| shell | outer radius | fraction of radius | volume fraction |
|---|---|---|---|
| inner core | 1221 km | 0.192 | 0.67% |
| outer core | 3480 km | 0.546 | 14.85% |
| lower mantle | 5701 km | 0.895 | 52.84% |
| upper mantle | 6341 km | 0.995 | 25.57% |
| crust | 6371 km | 1.000 | 1.42% |
| atmosphere (100 km) | 6471 km | 1.016 | 4.65% |

The volume fractions are computed analytically, not from the voxels, because a
voxel grid cannot resolve a shell 0.5% of the radius thick. At 8^3 the inner
core and the crust produce zero voxels, and the output says so instead of
pretending otherwise. Core (15.5%) and mantle (78.4%) match the real Earth
within the tolerance the atmosphere shell accounts for, and a test pins that.

## Reference resonance states

The six Schumann resonances of the Earth-ionosphere cavity (about 7.83, 14.3,
20.8, 27.3, 33.8, and 45 Hz) are used as **labels**, one per shell. The drive on
each is a computed descriptor of the symbolic state:

```
drive = clamp(0.6 * |signal| * (1 + 0.15 * index) + 0.3 * energy + 0.1 * coherence)
band  = quiet (drive < 0.35) | steady (< 0.7) | active
```

These are not measurements of the cavity, and a "band" is not a reading from an
instrument. The frequencies are real; the drive is arithmetic.

## Veil states and threshold keys

The veil thickness comes from the engine's own formula. The comparisons are
strict, so a thickness of exactly 0.3 is THIN, and the phase is chosen from the
rounded thickness so the reported number and the reported phase cannot disagree:

```
thickness = 1 - 0.5 * (coherence + min(stability, 1))
THIN        thickness <= 0.3
TRANSLUCENT 0.3 < thickness <= 0.7
OPAQUE      thickness > 0.7
```

Every tick where the phase changes produces a key:

```
key = sha256("veil:" + before + ">" + after + "@" + tick)[:12]
```

Keys are stored per user in `planet_keys.json` (mode 0600, capped at 128), and
`voidai planet unlock KEY` rebuilds the exact state at that tick plus a figure
chosen by the target phase:

| target phase | family |
|---|---|
| THIN | rosette |
| TRANSLUCENT | helix |
| OPAQUE | lattice |

```
$ voidai planet keys 12
VEIL THRESHOLD KEYS (11 checked, 2 stored)
  37ed9dec97d5 t=7    THIN -> TRANSLUCENT C=0.700 S=0.675
  0839f397f4cd t=10   TRANSLUCENT -> THIN C=0.700 S=0.808

$ voidai planet unlock 37ed9dec97d5
UNLOCKED 37ed9dec97d5: tick 7, THIN -> TRANSLUCENT.
- family: helix; figure key: ec0bd5c27b51; gate: closed.
- state: C=0.700 S=0.675 R=-0.860 veil=TRANSLUCENT energy=LOW.
```

Note `gate: closed`. A key opens a record, not a capability: the figure is
rebuilt and its gate is reported honestly, and at that tick the stability was
0.675, below the 1.0 the helix needs. A key that "unlocked" a closed gate would
be a lie.

## What it refuses

- **No subsurface detection.** A voxel is a labelled cell, not a sample. Nothing
  here finds anything under the ground, and no key is a secret, a credential, or
  a capability.
- **No seismic inversion.** Real imaging of the interior comes from seismology
  (travel times, normal modes, tomography), gravity, and magnetism. Those are
  measurements with error bars; this is a shell diagram with a grid.
- **No answers to life.** `virtualize.answer` refuses that class by name:

  ```
  kind: unanswerable   class: meaning   truth: none
  reason: No engine can answer a question about meaning. This surface can map a
  symbolic state onto a shape and say which gate opened; it cannot tell you what
  life is for.
  ```

The model is useful for one thing: it shows what the state looks like when it is
projected onto a layered body, and it keeps the arithmetic checkable.
