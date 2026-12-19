# Coherence persistence: three ordinary statistics

`voidai persistence` computes three standard quantities over a window of
symbolic states, plus the share of ticks above each engine threshold. None of it
is a measurement of the world; all of it is checkable arithmetic on numbers the
engine already produces.

## Dwell time

For a series `x[0..n]` and a threshold `t`, a **dwell run** is a maximal stretch
of consecutive ticks with `x > t` (or `x <= t`). Reported: the run lengths, their
count, mean, and maximum.

```
x = [1, 1, 0, 1], t = 0.5   ->   above: [2, 1]  mean 1.5  max 2
                                 below: [1]
```

Dwell answers "how long does a band hold", which is the ordinary meaning of
persistence for a threshold crossing.

## Peak prominence

For each strict local maximum, the **prominence** is its height minus the higher
of the two basin minima reached before a taller point (or the series end). This
is the merge-tree pairing of 0-dimensional persistent homology, restricted to a
single dimension.

```
x = [0, 1, 0, 2, 0]
  peak at index 1, value 1: basins 0 and 0        -> prominence 1
  peak at index 3, value 2: basins 0 and 0        -> prominence 2
```

A monotonic series has no peaks. A plateau contributes one representative peak.
Prominence is never negative, and the output is sorted by prominence.

## Band entropy

The value histogram over `b` equal-width bins, then Shannon entropy in bits:

```
H = -sum p_i * log2(p_i)        normalized = H / log2(b)
```

Uniform occupancy of 8 bins gives exactly 3.000 bits and normalized 1.000; a
constant series gives 0.000 bits. Entropy says how spread the state is, not how
"complex" or "alive" it is.

## Threshold shares

The engine's constants, with the fraction of ticks above each:

| threshold | value |
|---|---|
| energy threshold | engine `ENERGY_THRESHOLD` (0.34) |
| stability gate | 1.0 |
| coherence gate | 0.5 |
| veil thin below | 0.3 |
| veil opaque above | 0.7 |

The three veil shares sum to 1 by construction, and a test pins that.

## What these numbers do not say

- A long dwell is a long dwell. It is not focus, flow, or depth of experience.
- A tall peak is a tall peak. It is not insight.
- High entropy is spread, not richness; low entropy is concentration, not
  certainty.
- Every quantity here is a function of oscillator phases and engine constants, so
  it is reproducible by anyone running the same tick. That is the whole claim.

## Version audit

`voidai versions` reads every version string in the tree and reports the two
tracks:

- **package**: `python-src/voidai/__init__.py` and `pyproject.toml` must match
  exactly (currently 0.7.15).
- **release**: the Android `versionName`, the release index, and the per-release
  manifest must match exactly (currently 1.8.59); the changelog may name the next
  unreleased version (1.8.60).
- **other**: the Cloudflare worker version is reported, not enforced.

The command exits non-zero on drift, so it can gate a release. It audits strings
in the tree; it does not publish anything.
