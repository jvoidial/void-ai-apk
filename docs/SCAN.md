# Aggregate Knowledge Scan

`python-src/voidai/scan.py` composes every local VOIDAI knowledge catalog into
one bounded coverage report, including the derived atlas expansion.

It does not perform live search and it is not a complete global inventory.

## Coverage

| Surface | Count |
| --- | ---: |
| Atlas entries | 443 |
| Atlas word keys | 3,300 |
| Earth entries | 127 |
| Sacred sites | 81 |
| Temples audited | 26 |
| Portal entries | 4 |
| Codex entries | 16 |
| Books | 57 across 12 domains |
| Knowledge entries | 59 across 11 domains |
| Mindscape entries | 49 |
| Substrate entries | 32 |
| Metric keys | 34 |
| Geometry families | 24 across 18 scan sections |
| Symbolic place states | 81 |
| Longevity entries | 32 |
| Magic timeline entries | 17 |
| Derived atlas expansion | 127 |
| Local notes | per user, bounded (500 CLI/server; 200 mobile) |

## Temples

The 26 audited temples are:

Göbekli Tepe, Stonehenge, Great Pyramid of Giza, Karnak, Parthenon, Hagia
Sophia, Angkor Wat, Borobudur, Teotihuacan, Chichen Itza, Machu Picchu, Abydos,
Dendera Temple, Delphi, Eleusinian Mysteries, Pantheon, Ziggurat of Ur, Temple
of Heaven, Ise Grand Shrine, Bagan, Prambanan, Palenque, Tikal, Lalibela, Great
Zimbabwe, and Chartres Cathedral.

The audit found no verified temple key and no consciousness unlock.

## Portals

The portal audit covers four bounded entries:

- Holy portals
- Portal (architecture)
- Torii
- Egyptian pylon

No verified gateway, real portal, or secret key exists.

## Geometry and resonance

`python-src/voidai/geometry.py` labels 24 geometry families and maps every scan
section to its shapes. It also computes the symbolic shadow triangle:

- shadows: `1 - coherence`, `1 - energy`, `1 - veil`
- triangle area: Heron's formula on the three shadow values
- `light = 1 - mean(shadows)`
- `light_ratio = light / (light + mean(shadows))`
- `light_ratio_decay = light_ratio * decay^cycles`

These are control-model values, not physical light, shadow, energy, or
spacetime. The 4D/5D shapes are mathematical projections.

The Schumann reference lists the measured Earth-ionosphere cavity modes near
7.83, 14.3, 20.8, 27.3, and 33.8 Hz. They are geophysical values, not
brainwaves, consciousness, magic, or a portal signal.

## Notes over time

`python-src/voidai/scan_notes.py` stores bounded per-user notes under
`VOIDAI_HOME/users/<id>/scan_notes.json` with 0600 permissions. Notes can cover
temples, portals, manuscripts, books, magic, science, maths, coding,
consciousness, superintelligence, geometry, and resonance.

```bash
voidai scan notes add "Temple of Heaven" "Circular altar and geometry note." \
  --category temple --place Beijing --tag geometry
voidai scan notes list --category temple
voidai scan notes remove NOTE_ID
voidai scan notes audit
```

Notes are redacted and credential-shaped text is rejected. They are local,
not live search, not a verified field report, and not evidence of magic, a
portal, a secret key, consciousness, or superintelligence.

## Use

```bash
voidai scan
voidai scan temples
voidai scan portals
voidai scan geometry
voidai scan schumann
voidai scan shadow
voidai scan topics
voidai scan notes
voidai scan audit
voidai scan "all temples portals everywhere"
```

BOT:

```text
/scan
/scan temples
/scan portals
/scan geometry
/scan schumann
/scan shadow
/scan topics
/scan notes
/scan note TITLE | BODY [| CATEGORY]
/scan audit
```

HTTP:

```bash
curl http://127.0.0.1:3000/scan
curl 'http://127.0.0.1:3000/scan?topic=temples'
curl 'http://127.0.0.1:3000/scan/notes?query=temple'
curl -X POST http://127.0.0.1:3000/scan/notes \
  -H 'Content-Type: application/json' \
  -d '{"action":"add","title":"Temple note","body":"Local observation.","category":"temple"}'
```

The shared mobile UI also exposes `/scan`, `/scan temples`, `/scan portals`,
`/scan geometry`, `/scan schumann`, `/scan shadow`, `/scan topics`, `/scan notes`,
and `/scan note TITLE | BODY [| CATEGORY]` with the same bounded summary and a
device-local note store.

## Boundary

The Earth index is bounded. It covers continents, oceans, major regions, Earth
systems, 81 sacred sites, and 26 major temple entries. It is not every temple,
every portal, every address, or every historical record on Earth. A complete
global inventory would require a live geographic database and field
verification.

No verified temple key. No real portal. No consciousness unlock. No immortality
method. No resurrection proof. No secret key. Notes are user-supplied local
text, not verified evidence. Schumann values are physical references, not a
mind signal.
