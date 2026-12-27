# Physics and Medical Helpers

VOIDAI has two separate domain helpers. They are a deterministic calculator and
a safety-first triage router. They are not new chat modes, not consciousness,
and not clinical tools.

## Physics calculator

`python-src/voidai/physics.py` implements 30 SI formulas across mechanics,
energy, electricity, waves, and thermodynamics. Every result includes the
formula, the input units, the result unit, and the disclosure.

```bash
PYTHONPATH=python-src python3 -m voidai physics list
PYTHONPATH=python-src python3 -m voidai physics show kinetic_energy
PYTHONPATH=python-src python3 -m voidai physics solve force mass=5 acceleration=2
PYTHONPATH=python-src python3 -m voidai physics solve ohm_voltage current=2 resistance=5
```

Python SDK:

```python
from voidai.sdk import VoidAIClient

client = VoidAIClient()
result = client.physics.solve("force", mass=5, acceleration=2)
print(result["result"], result["unit"])  # 10.0 N
```

Worker:

```bash
curl -X POST "$VOIDAI_WORKER_URL/physics" \
  -H "X-VOID-KEY: $VOIDAI_WORKER_KEY" \
  -H "Content-Type: application/json" \
  -d '{"formula":"force","args":{"mass":5,"acceleration":2}}'
```

`GET /physics` lists the formula names and aliases. The Worker uses the same
formula registry as the Python module.

The calculator assumes ideal conditions, consistent SI units, and the stated
formula. It is not a physical simulation, measurement device, or professional
engineering/safety analysis.

## Medical triage helper

`python-src/voidai/medical.py` routes a symptom description to `emergency`,
`urgent`, or `routine`. It detects red flags, uses a regional emergency number,
and always returns a "not medical advice or diagnosis" disclosure. It does not
diagnose, prescribe, or dose.

```bash
PYTHONPATH=python-src python3 -m voidai medical triage "crushing chest pain and shortness of breath" --region UK
PYTHONPATH=python-src python3 -m voidai medical triage "fever and vomiting" --age 30
PYTHONPATH=python-src python3 -m voidai medical bmi --weight-kg 70 --height-m 1.75
PYTHONPATH=python-src python3 -m voidai medical bsa --weight-kg 70 --height-cm 175
```

Python SDK:

```python
from voidai.sdk import VoidAIClient

client = VoidAIClient()
result = client.medical.triage("chest pain", region="UK")
print(result["urgency"], result["emergency_number"])  # emergency 999
```

Worker:

```bash
curl -X POST "$VOIDAI_WORKER_URL/medical/triage" \
  -H "X-VOID-KEY: $VOIDAI_WORKER_KEY" \
  -H "Content-Type: application/json" \
  -d '{"symptoms":"chest pain","region":"UK"}'
```

`GET /medical/status` reports `mode: "triage_only"` and confirms that diagnosis,
prescription, and dosing are disabled.

The keyword lists are a safety net, not a clinically validated triage system.
For any emergency, call the local emergency number. For diagnosis and
treatment, see a qualified clinician.

## App commands

The shared mobile/iOS UI exposes both helpers:

```text
/physics list
/physics force mass=5 acceleration=2
/medical triage chest pain
```

The commands call the Worker routes and render the result in chat. They do not
change the 13 modes, the PHB persona, or the existing UI.

## DNA and binary representation

`voidai science` can convert a DNA sequence to a deterministic two-bit
representation and back. This is a compact encoding for display and testing,
not a genome file format or a compression claim.

```bash
voidai science binary ACGT
voidai science unbinary 00011011
```

The mapping is `A=00`, `C=01`, `G=10`, `T=11`. The SDK exposes
`client.science.dna_binary()` and `client.science.binary_dna()`.

## RF and UV

`voidai science` includes reference calculations for radio and ultraviolet
physics:

```bash
voidai science rf_wavelength 3500000000
voidai science rf_frequency 0.0857
voidai science friis 3500000000 100
voidai science power_density 1 10
voidai science dbm_to_watts 0
voidai science watts_to_dbm 1
voidai science photon 280
voidai science uv 365
voidai science uv_index 8
```

- `rf_wavelength` / `rf_frequency` use `c = f lambda`.
- `friis` is free-space path loss in dB for a far-field isotropic link.
- `power_density` is `P G / (4 pi d^2)`, an isotropic estimate.
- `photon` returns photon energy in joules and electronvolts.
- `uv` classifies UVA/UVB/UVC/visible/infrared bands.
- `uv_index` uses the WHO-style low/moderate/high/very high/extreme scale.

These are reference calculations, not RF exposure compliance measurements,
medical advice, or 5G health claims.

## Microbiology and genetics

```bash
voidai science growth 100 30 60
voidai science cfu 50 0.000001 0.1
voidai science revcomp ATGC
voidai science orf ATGAAATAG
```

- `growth` uses `N = N0 2^(t/d)` with a constant doubling time.
- `cfu` estimates CFU/mL from colonies, dilution fraction, and plated volume.
- `revcomp` returns the reverse complement of a DNA sequence.
- `orf` finds open reading frames in three forward frames.

These are informational models, not clinical or laboratory validation. For
diagnosis, treatment, or safety-critical microbiology, use a qualified lab.

## Curriculum and boundary classifier

`voidai curriculum` is a study reference for A-level maths, physics,
chemistry, and biology plus beyond-syllabus topics such as RF, UV, and
microbiology. `voidai boundary` classifies alchemy, magic, astrology,
perpetual motion, and similar claims as non-science. Neither command changes
the 13 modes or the PHB persona.

## Boundaries

- Neither helper is sentience, consciousness, physics, or medicine.
- The physics helper is a calculator, not a simulator or measurement.
- The medical helper is a safety router, not a diagnosis or prescription tool.
- The Worker and Python registries must stay aligned when formulas or red flags
  change. `tests/test_physics.py`, `tests/test_medical.py`, and
  `tests/test_voidai.py` guard the surfaces.
- "Free energy" means Gibbs or Helmholtz free energy, a thermodynamic
  potential; it is not unlimited power. Perpetual-motion and
  "Tesla/Eiffel Tower free energy" claims are classified as non-science.
