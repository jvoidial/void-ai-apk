# Cross-surface coherence audit

`voidai coherence` checks that the symbolic surfaces are wired to the same
state and catalog. It is a local audit, not a measurement.

It checks:

- engine coherence, stability, energy, veil, portal, and thresholds
- continuity and PHB layer state
- workspace voxels and their bounded energy
- chronovisor timeline readability
- Vitruvian gate and symbolic systems entry
- atlas universe, knowledge packs, and word keys
- 24 geometry shapes and 18 scan sections
- all twelve PHB modes
- persona, Nora, and Alice continuity
- requested terms: coherence, persistence, voxels, energy, thresholds,
  chronovisor, Vitruvian, persona, Alice, consciousness, PHB, continuity,
  atlas, geometry, portal, hydrogen, collider, science, maths, coding, and
  scriptures

```bash
PYTHONPATH=python-src python3 -m voidai coherence
PYTHONPATH=python-src python3 -m voidai coherence --json
```

SDK: `client.coherence.report()` and `client.coherence.text()`. HTTP server:
`GET /coherence`. The universal index is also available as
`client.atlas.universe()` and `GET /atlas/universe?q=...`.

The report also prints production-model readiness from `ownmodel.status()`:
base model, train/serve/on-device gates, dataset counts, CUDA availability, and
missing dependencies. `production_ready` is true only when both the training
and serving gates pass. A false value means the 8B target is not trained or
servable yet; the 0.6B Hugging Face preview is not the production model.

`PASS` means the surfaces are present and internally connected. It does not
mean the symbolic values are physical, and it is not a sentience claim.
