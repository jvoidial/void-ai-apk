# The mathematical audit

`voidai audit` recomputes what the engine claims and compares. It is the answer to
"is the geometry correct and does everything visualise" that does not rely on
trust: every check either recomputes a number or re-parses a drawing.

## Sections

| section | checks |
|---|---|
| math | coherence, golden drift, resonance, logistic, stability, veil, portal, vitruvian gate, energy bands |
| geometry | point finiteness, radius bound, path length, shoelace area, golden deviation, point counts, determinism, seed sensitivity, gate rules |
| svg | well-formedness, coordinate bounds, NaN, determinism, animated sequences, ascii grids |
| vitruvian | layer set, symmetry identity, threshold constants, symbolic boundary |
| modes | twelve unique modes, and that a mode never changes engine state |
| vortex | snapshot determinism, label sets, visit-order independence, transition counts |
| mindstate | deterministic snapshots, twelve symbolic sections, the Alice block, vitruvian readings, report digest |
| sdk | 32 resources, protocol inference, offline construction, URL rejection, version parity |
| pqc | FIPS 203/204 sizes, KEM and signature roundtrips, tamper rejection, file handling |

57 checks in total, and the command exits non-zero if any fails. The pqc section
skips cleanly (and says so) when `voidai[pqc]` is not installed.

## What each check pins

**coherence.** `0.48 + 0.52 * (1 - e^(-t/25))` starts at 0.48, rises strictly, and
never reaches 1.0.

**golden drift.** `0.1618 + 0.1618 * (phi - 1) * t/60` is 0.1618 at t=0 and
0.1618 * phi at t=60. The golden ratio is in the formula, not in the prose.

**resonance.** `c * cos(2 * pi * drift(t) * t)` equals c at t=0 and stays inside
[-c, c].

**logistic.** `1/(1+e^-x)` is 0.5 at 0, satisfies `L(-x) + L(x) = 1`, and stays
inside (0, 1).

**stability.** `(c + mean(channels)) / (1 + |r|)`, recomputed from the channels.

**veil.** `thickness = 1 - 0.5 * (c + min(s, 1))`, rounded to 4 places **before**
the phase is chosen. That order matters: with the phase computed from the
unrounded value, `veil(0.4, 1.0)` reported `thickness: 0.3` and
`phase: TRANSLUCENT`, so anyone applying the documented rule to the reported
number got the opposite answer. The audit caught it; the phase is now derived from
the rounded thickness, and a test pins `0.3 -> THIN`.

**portal.** `0.5c + 0.5 * min(s, 1)` crosses at 0.7 and 0.9.

**vitruvian gate.** `c >= 0.93 and s >= 0.80`, checked either side of both
boundaries.

**energy bands.** `|c * (1 + r)|` switches at 0.5 and 1.0. The gate constant
`ENERGY_THRESHOLD = 0.34` is a different number and is not a band boundary.

**geometry.** For all ten families: points are finite and inside radius 1.5; the
reported `path_length` equals a **closed** traversal (the last point connects back
to the first); `shoelace_area` equals the recomputed absolute signed area;
`golden_deviation` equals `|ratio - phi|`; a polygon has one point per symmetry
and a rosette two per petal; the same seed and state reproduce the same points,
and a different seed does not.

**gates.** `gate_ok` is compared against an independent restatement of the
documented rule for every family at 40 ticks, 400 comparisons.

**svg.** Every family parses as XML, no `nan` or `inf` reaches the output, every
polyline coordinate stays inside the viewBox, rendering is deterministic, a
multi-figure sequence parses and animates, and the ascii renderer fills the grid
it was asked for.

**mindstate and Alice.** The mind-state snapshot is deterministic and carries
`belief`, `coherence`, `persistence`, `concentration`, `threshold`, and `crossed`;
the symbolic snapshot returns all twelve sections; the Alice block is present with
`name` (≤60), `tone` (≤40), and `checkins` (int ≥ 0), and matches what `nora.load`
saved; the vitruvian block carries its five readings; and the deterministic report
digests identically on every call.

**sdk.** The client exposes 32 resources, constructs without network access, picks
the worker protocol from a gate key and the openai protocol from an API key,
rejects a URL with credentials in it, rejects a cross-origin absolute URL, and
reports the package version.

**pqc.** ML-KEM-768 is checked against FIPS 203: encapsulation key 1184 bytes,
ciphertext 1088, shared secret 32. ML-KEM-1024: 1568, 1568, 32. ML-DSA-44/65/87
against FIPS 204: public key 1312/1952/2592 and signature 2420/3309/4627. A
tampered ciphertext never returns the original secret (implicit rejection), two
encapsulations of the same key differ and both open, a modified file and a
modified signature both fail verification, and the wrapper writes private keys as
`0600`.

Private keys serialise as **seeds** — 64 bytes for ML-KEM, 32 for ML-DSA — not as
the expanded `dk`/`sk` (2400 and 4032 bytes). That is the standard encoding: the
expanded key is derived from the seed, and it is what `cryptography` and OpenSSL
store. The audit pins the seed sizes so the difference from the FIPS table is
documented rather than mistaken for truncation.

## What the audit does not do

- It does not measure the world. The formulas are the engine's own; the figures
  are drawings of a symbolic state.
- It does not judge whether a figure is beautiful, meaningful, or "fantastic".
  It checks that the numbers agree with each other.
- It cannot make the system an ASI. There is no ASI here: twelve prompt modes, a
  deterministic state machine, and a geometry renderer are not a superintelligence,
  and calling them one would be the same lie the chronovisor refuses.
