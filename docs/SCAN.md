# Aggregate Knowledge Scan

`python-src/voidai/scan.py` composes every local VOIDAI knowledge catalog into
one bounded coverage report.

It does not perform live search and it is not a complete global inventory.

## Coverage

| Surface | Count |
| --- | ---: |
| Atlas entries | 411 |
| Atlas word keys | 2,693 |
| Earth entries | 127 |
| Sacred sites | 81 |
| Temples audited | 26 |
| Portal entries | 4 |
| Codex entries | 16 |
| Books | 56 across 12 domains |
| Knowledge entries | 51 across 10 domains |
| Mindscape entries | 49 |
| Substrate entries | 32 |
| Metric keys | 28 |
| Longevity entries | 32 |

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

## Use

```bash
voidai scan
voidai scan temples
voidai scan portals
voidai scan audit
voidai scan "all temples portals everywhere"
```

BOT:

```text
/scan
/scan temples
/scan portals
/scan audit
```

HTTP:

```bash
curl http://127.0.0.1:3000/scan
curl 'http://127.0.0.1:3000/scan?topic=temples'
```

The shared mobile UI also exposes `/scan`, `/scan temples`, and `/scan portals`
with the same bounded summary.

## Boundary

The Earth index is bounded. It covers continents, oceans, major regions, Earth
systems, 81 sacred sites, and 26 major temple entries. It is not every temple,
every portal, every address, or every historical record on Earth. A complete
global inventory would require a live geographic database and field
verification.

No verified temple key. No real portal. No consciousness unlock. No immortality
method. No resurrection proof. No secret key.
