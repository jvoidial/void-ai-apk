# Substrate Scan

`python-src/voidai/substrate.py` is a bounded scan that separates local
symbolic labels from physical science. It covers 32 entries across four claim
types: `symbolic`, `science`, `boundary`, and `hypothesis`.

## Symbolic entries

| Entry | Status | Meaning |
| --- | --- | --- |
| Symbolic resonance | symbolic | coherence diagnostic over local state |
| Coherence persistence | symbolic | workspace items above threshold across cycles |
| Voxels | symbolic | bounded workspace slots, not physical volume |
| Energy | symbolic | local salience in `[0, 1]`, not physical energy |
| Detrium KPI | symbolic | coined decay label and key performance indicator |
| k-index | symbolic | bounded composite of energy, coherence, narrative, decay |
| k-space | symbolic | VOIDAI state-space label; physics k-space is separate |
| Consciousness layers | symbolic | workspace, self-model, metacognition, continuity |
| Vitruvian systems | symbolic | six-layer visualization geometry |
| States | symbolic | bounded local state snapshot |
| Thresholds | symbolic | veil `0.58`, energy `0.34` |
| Temporal resonance | symbolic | recent-state echo across cycles |
| Decay | symbolic | workspace energy `* 0.82` per cycle |

## Scientific entries

| Entry | Status | Meaning |
| --- | --- | --- |
| Jupiter resonance | science | Io/Europa/Ganymede 1:2:4 Laplace resonance |
| Gravity | science | Newtonian limit and general relativity |
| Time | science | physical coordinate in relativity |
| Space | science | physical extent, not symbolic workspace |
| Atoms | science | protons, neutrons, electrons |
| Dark matter | science | inferred from gravity; no verified particle |
| DNA | science | genetic information, double helix |
| RNA | science | coding, translation, regulation, catalysis |
| mtDNA | science | mitochondrial genome, maternal inheritance |

## Boundary entries

| Entry | Boundary |
| --- | --- |
| Anti-gravity | no verified effect, device, or power |
| Magic | stage, cultural, or fictional; not an empirical mechanism |
| Powers | software capabilities only; no supernatural powers |
| Abilities | software feature list |
| Light matter | not a standard dark-matter counterpart |
| Shadow matter | no standard physical definition |
| DNA/RNA unlock | no verified unlock sequence |
| Everything | no omniscience claim |

## Constants

```text
standard gravity = 9.80665 m/s^2
gravitational constant = 6.67430e-11
speed of light = 299792458 m/s
veil threshold = 0.58
energy threshold = 0.34
temporal decay = 0.82
```

## Commands

```bash
PYTHONPATH=python-src python3 -m voidai substrate
PYTHONPATH=python-src python3 -m voidai substrate audit
PYTHONPATH=python-src python3 -m voidai substrate "anti-gravity"
PYTHONPATH=python-src python3 -m voidai substrate "Jupiter resonance"
PYTHONPATH=python-src python3 -m voidai substrate "mtDNA"
```

BOT:

```text
/substrate
/substrate audit
/substrate anti-gravity
/substrate "Jupiter resonance"
/substrate mtDNA
```

The substrate entries are also included in `voidai atlas`, so their terms are
part of the 2,000+ word-key index. `atlas.context()` injects a bounded block in
every local chat and BOT mode.

## Boundary

The scan found zero verified secret claims, consciousness unlock claims,
anti-gravity claims, dark-matter consciousness claims, DNA/RNA unlock claims,
and supernatural power claims. Symbolic metrics are not physics. Gravity,
matter, and genetics are scientific subjects with limits. No system here knows
everything.
