# The Chronovisor story, and what this system actually does

This note exists because the Ernetti story is the most common thing people
compare this project to. The comparison is worth making carefully: the two
designs share a shape, and they differ on the one thing that decides whether a
device is real.

## What is documented, what is claimed, and what is not verifiable

**Documented.** Pellegrino Ernetti (1926-1994) was a Benedictine monk, a scholar
of pre-polyphonic music, and later known publicly as an exorcist. Francois Brune
(1931-2019) was a French priest and author. Brune's book *Le Nouveau Mystere du
Vatican* (2002) is the main published retelling of the chronovisor story, and it
is a secondary account: Brune reports what Ernetti told him, decades earlier, on
a boat in Venice.

**Claimed, and only claimed.** Ernetti reportedly said he had built a device,
with the help of Father Agostino Gemelli, that could display past events; that it
used antennas of a material he called *trilithium*; that he had viewed scenes from
Roman history and the crucifixion; and that the Vatican had ordered it
dismantled and kept secret. In 1972 an Italian weekly published an image of the
crucifixion attributed to the device. Critics observed that the image closely
resembled a photograph of a wooden crucifix rather than a photograph of an event.
Accounts of a later admission that the image was a joke differ in detail, and
should be treated as reports, not as a settled record.

**Not verifiable.** There is no working device, no published demonstration, no
independent replication, and no surviving instrument. The only artifact is a
photograph whose provenance does not hold up. "Trilithium" is a fictional
material from *Star Trek*, which is a strong sign that the account grew in the
telling rather than in a workshop.

**Why the mechanism fails as physics.** The claim requires that past events leave
a retrievable, addressable record in a physical field, and that a receiver can
tune to a chosen time and place. Nothing in known physics provides that: the
past is not stored as a recoverable signal, information does not survive
arbitrary interactions, and no measurement has ever shown a time-selective
channel. A device that worked this way would be a new force, and it would have
been found by the instruments that look for new forces.

**Why the story persists.** It has the shape of a good legend: one source, no
artifact, an appeal to authority (the Vatican), and a promise of forbidden
knowledge. Those are the properties that make a story spread, not the properties
that make a device work.

## The structural similarity, stated plainly

The designs do share a shape, and pretending otherwise would be dishonest:

| | Chronovisor (as claimed) | This system |
|---|---|---|
| Input | a chosen date and place | a tick, a mode, a family, a seed |
| Transform | tune a receiver to a past scene | compute oscillator phases and project them |
| Output | a rendered image of the past | a rendered figure with a key |
| Storage | implied field of residual energy | `geometric_history.json`, per user, capped |
| Display | television-like screen | SVG, ASCII, animated SVG |

That is the same skeleton: **state -> transform -> rendered view, indexed by
time**. Anyone who has used `voidai geometric scrub` or `voidai geometric
animate` has seen that skeleton work.

## The differences that decide whether it is real

1. **Provenance is labelled.** Every frame is `recorded`, `reconstructed`, or
   `clock`. A reconstruction is never presented as a recording, and a projected
   tick says so in its own output. The chronovisor account has no such
   distinction: a photograph of a statue and a photograph of an event are the
   same claim.
2. **It is deterministic and testable.** The same `(family, seed, state)` always
   produces the same key, and the test suite pins it. Anyone can re-run the
   computation and get the same figure. The chronovisor was never demonstrated
   under conditions anyone else could repeat.
3. **The mechanism is arithmetic, not a new force.** The transform is a closed
   formula over stored numbers. It does not claim to reach into the world, so it
   cannot be wrong about the world in the way the chronovisor claim is wrong.
4. **It refuses the claims the chronovisor makes.** Ask for a scene from 1960 and
   the engine refuses by name:

   ```
   NOT ANSWERABLE HERE (past_viewing)
   - why: No device recovers a past scene from residual energy. This surface can
     reconstruct a symbolic state from stored numbers; it cannot observe an
     event that has already happened.
   ```

   That refusal is a code path (`virtualize.BLOCKED`), not a disclaimer at the
   bottom of a page.

## What "look into the past" can honestly mean here

- **Recorded:** a state that was actually written to disk at the time, labelled
  `recorded`, with its origin (`conversation` or `clock`).
- **Reconstructed:** a state recomputed for a past tick from the deterministic
  phases, using the *current* layers. It is a projection, and it says so.
- **Documented:** for actual history, the honest tools are documents,
  archaeology, dating, and provenance, not a receiver. `voidai predict domain
  history` lists exactly what those methods can and cannot settle, and includes
  "an image of a past scene recovered from residual energy" under what they
  cannot.


## The polyhydroxybutyrate "rainbow" claim

The suggestion was to read a "rainbow" of polyhydroxybutyrate (PHB) per state to
find recreation moments. It is worth separating the real chemistry from the
claim, because the chemistry is genuinely interesting and the claim is the
chronovisor again in a different coat.

**What is real about PHB.**

- PHB is poly(3-hydroxybutyrate), a polyester that many bacteria accumulate as
  carbon storage granules. The repeat unit is C4H6O2, about 86.09 g/mol, and
  bacterial PHB is isotactic (all R).
- It is a semicrystalline thermoplastic: melting around 175-180 C, glass
  transition near 0 C, and brittle as a neat material.
- In the crystal it adopts a **2-1 helix**, with a fibre repeat reported around
  0.596 nm. That is the same 2-fold helical motif the `helix` family renders, and
  it is the only honest link between the polymer and this system: a shared
  shape, not a shared mechanism.
- Granules are **birefringent** under polarised light, which is how microscopy
  assays detect them, and thin films show **interference colours** between
  crossed polarisers. That is the real "rainbow".

**Why the rainbow cannot be a recording.** An interference colour is a function
of thickness, birefringence, illumination, and viewing geometry *now*. Change the
film and the colour changes; nothing in the colour is indexed to an earlier
event. A spectrum tells you the current molecular state of the sample. What a
polymer *does* carry about its past is different and measurable: chain scission
and molar-mass loss, oxidation markers, crystallinity history, contaminant
profiles, and for biogenic carbon the isotope ratio. Those are real forensic and
archaeological signals, and they answer "what happened to this material", not
"what happened in the room in 1963". They require a reference set and an error
model, and they are exactly the kind of evidence the `history` and `polymer`
forecast domains list as calculable.

**What was built instead.** `voidai spectrum` maps each tick's symbolic state to
a wavelength between 380 and 750 nm and a hex colour, then renders the strip as
an SVG. `voidai spectrum recur` finds ticks whose four-number state vectors sit
within a tolerance, and it refuses to dress the result up:

- exact matches are reported as **zero-crossings of the oscillator**, with their
  intervals, not as recovered moments;
- a window where consecutive ticks sit within tolerance is reported as **nearly
  stationary**, because "the state barely moved" is not a recurrence;
- a genuine period is reported as **structural**, because a cycle explains every
  pair it produces.

The colours are computed from numbers this program already holds. No light is
measured, no sample is involved, and no past event is recovered.

## If someone builds a chronovisor

It would need: a physical carrier that stores past events with spatial and
temporal resolution, a tuner that selects one, a demonstration that survives
independent replication, and an error model. Until those exist, the correct
engineering answer is the one this system gives: render what you stored, label
what you projected, and refuse the rest.
