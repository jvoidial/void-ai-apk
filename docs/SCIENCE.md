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
change the 11 modes, the PHB persona, or the existing UI.

## Boundaries

- Neither helper is sentience, consciousness, physics, or medicine.
- The physics helper is a calculator, not a simulator or measurement.
- The medical helper is a safety router, not a diagnosis or prescription tool.
- The Worker and Python registries must stay aligned when formulas or red flags
  change. `tests/test_physics.py`, `tests/test_medical.py`, and
  `tests/test_voidai.py` guard the surfaces.
