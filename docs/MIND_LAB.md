# Mind Lab

The Mind Lab is a set of local, deterministic helpers for math, science,
forecasting, timeline display, telemetry, question decomposition, layer
inspection, and static code work. None of it is a new consciousness layer, and
none of it claims sentience, physics, medicine, past-viewing, or precognition.

## Math

`python-src/voidai/mathlab.py` parses expressions with `ast` and evaluates them
against a whitelist. There is no `eval()`, no attribute access, no imports, no
network, and no file writes.

```bash
voidai math evaluate "2+3*4"
voidai math evaluate "x**2 + 1" --var x=3
voidai math solve_linear 2 -8
voidai math solve_quadratic 1 -3 2
voidai math derivative "x**2" 3
voidai math integral "x**2" 0 3
voidai math stats 1 2 3 4
voidai math regression 1,2 2,4 3,6
voidai math matrix_det "[[1,2],[3,4]]"
voidai math primes 100
voidai math factor 360
```

SDK:

```python
from voidai.sdk import VoidAIClient

client = VoidAIClient()
client.math.evaluate("2+3*4")
client.math.solve_quadratic(1, -3, 2)
client.math.stats([1, 2, 3, 4])
```

The result is a numeric evaluation, not a symbolic proof.

## Science

`python-src/voidai/science.py` is a reference calculator: constants, unit
conversion, molar mass, pH, dilution, orbital mechanics, escape velocity,
Schwarzschild radius, and DNA/RNA helpers.

```bash
voidai science constants
voidai science convert 1 km m
voidai science convert 0 C F
voidai science molar H2O
voidai science ph 0.001
voidai science orbit 1.496e11 1.989e30
voidai science escape 5.972e24 6.371e6
voidai science dna ACGT
voidai science transcribe ACGT
voidai science translate AUGUUU
```

It assumes standard reference constants and ideal conditions. It is not a
laboratory measurement, medical device, or professional safety analysis.

## Prediction ledger

`python-src/voidai/predict.py` stores structured forecasts under
`VOIDAI_HOME/users/<id>/predictions.json` with 0600 permissions. Each forecast
has a horizon, scenarios, leading indicators, falsifiers, a confidence label,
and a Brier score after resolution.

```bash
voidai predict template "Will battery density double by 2030?"
voidai predict new "Will battery density double by 2030?" --confidence 0.6 --horizon "5 years"
voidai predict list
voidai predict resolve fc-abc123 yes
voidai predict score
```

Forecasts are estimates, not certainty. They never include invented citations
or exact future dates.

## Chronovisor timeline

`python-src/voidai/chronovisor.py` displays a symbolic timeline of stored
forecasts and outcomes, plus scenario branches and what would have to be true
for each branch.

```bash
voidai chronovisor timeline
voidai chronovisor scenarios "Will battery density double by 2030?"
voidai chronovisor ledger
```

It is **not** actual past-viewing, not a chronovisor device, and not
precognition. It only reads stored forecasts and outcomes.

## Telemetry and hidden layers

`python-src/voidai/telemetry.py` records bounded local event names and small
fields under `VOIDAI_HOME/users/<id>/telemetry.json` (0600). It rejects message
content, prompts, credentials, and keys, and keeps at most 500 events.

`python-src/voidai/layers.py` is a read-only inspector for the PHB layers, the
workspace, the tool organs, the prediction score, and telemetry.

```bash
voidai telemetry
voidai telemetry --json
voidai telemetry --reset
voidai layers
voidai layers --json
```

The inspector does not add a layer. The PHB layers, workspace, veil, and tools
remain a functional control architecture.

## Understanding

`python-src/voidai/understanding.py` maps a question to a domain, intent,
entities, assumptions, and a tool plan. It is a routing scaffold, not
comprehension.

```bash
voidai understand "calculate force with mass 5 and acceleration 2"
voidai understand "chest pain and shortness of breath"
voidai understand "predict the future of battery density"
```

## Code helper

`python-src/voidai/codehelp.py` is static only. It never executes code, writes
files, installs packages, or uses the network.

```bash
voidai code outline --file python-src/voidai/physics.py
voidai code lint --file python-src/voidai/physics.py
voidai code scaffold my_tool --description "A small tool."
voidai code scaffold myTool --language javascript
voidai code error --file traceback.txt
voidai code json --file data.json
voidai code regex "a+" "baa baaa"
```

## SDK

```python
from voidai.sdk import VoidAIClient

client = VoidAIClient()
client.math.evaluate("2+3*4")
client.science.molar_mass("H2O")
client.predict.new("Will the test pass?", confidence=0.7)
client.chronovisor.timeline()
client.telemetry.record("math_eval", value=1)
client.understanding.analyze("calculate force")
client.layers.snapshot()
client.code.lint_python("x = 1\n")
```

## Boundaries

- The math engine is a calculator, not a proof assistant.
- The science module is a reference table, not a lab instrument or medical device.
- The prediction ledger is structured estimation, not certainty or precognition.
- The chronovisor is a symbolic timeline, not past-viewing.
- Telemetry is bounded and content-free; it is not surveillance.
- The layer inspector is a view, not a new layer.
- The understanding scaffold is routing, not comprehension.
- The code helper is static; it does not execute user code.
- Nothing here is sentience, consciousness, feelings, physics, or medicine.
