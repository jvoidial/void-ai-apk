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
voidai predict new "Will battery density double by 2030?" --confidence 0.6 --horizon "5 years" \
  --scenario "fast iteration" --scenario "slow materials" --scenario plateau \
  --indicator "cell Wh/kg" --falsifier "no 500 Wh/kg demo by 2028"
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

## Scenario geometry

```bash
voidai chronovisor geometry "Will battery density double by 2030?"
voidai predict geometry "Will battery density double by 2030?"
```

The geometry view joins the stored forecast with its scenario branches and
reports a probability simplex: dimensions, vertices, centroid, entropy in bits,
normalized entropy, concentration, dominant branch, and spread. Custom
scenarios share probability equally unless a stored forecast supplies explicit
probabilities. It is a symbolic probability geometry, not physical geometry,
not past-viewing, and not certainty.

## Continuity engine 0.1

```bash
voidai continuity
voidai continuity tick "Remember the plan: keep the thread."
voidai continuity context "what do you remember?"
voidai continuity detail
voidai continuity reset
```

The engine composes the PHB layers, top voxels, attention, thresholds, Nora
state, and the last twelve narrative turns into one local file. Chat and BOT
record each turn after their existing PHB/Nora/workspace updates. The prompt
block is gated on continuity words and capped at 1,200 characters.

It is a symbolic state tracker, not consciousness, sentience, or
superintelligence. The human brain does not run at 10%; essentially all of it is
in use, and 100% activity is normal.

## Symbolic resonance and verifier

```bash
voidai resonance
voidai resonance detail
voidai verify "reply text"
voidai verify "answer" --mode research
voidai calibrate
voidai calibrate --json
```

Resonance combines layer coherence, narrative consistency, attention,
persistence, threshold, and Nora grounding into a bounded `[0, 1]` diagnostic.
The verifier checks an answer for empty output, credential leaks, false
sentience or superintelligence claims, placeholders, missing research
citations, and repetition. `VOIDAI_VERIFY=1` enables one corrective retry in
chat and BOT.

The evaluation harness is `python3 scripts/eval_resonance.py`. It is
deterministic and network-free.

`voidai calibrate` sweeps `VEIL_THRESHOLD`, `ENERGY_THRESHOLD`,
`TEMPORAL_DECAY`, and `continuity.MAX_NARRATIVE` against retention and
freshness outcomes. The full sweep raised the continuity narrative bound from
12 to 16 and left the other three defaults unchanged. Resonance and `k_index`
had no predictive correlation with those outcomes in the sweep; the narrative
bound did. See [CALIBRATION.md](CALIBRATION.md).

The shared Android/iOS UI also has a local `RESONANCE` toolbar and `/resonance`
command. It scores coherence, continuity, persistence, attention, and grounding
over the active thread, shows a symbolic frequency band, and stores only numeric
diagnostics under `voidai_resonance_v1`. The band is not a physical frequency in
Hz. It sends nothing to the Worker or Supabase and does not change the PHB
persona or the 11 modes.

Resonance is a coherence diagnostic, not an intelligence score, and the
verifier is a guardrail, not a truth oracle.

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

## RF, UV, and microbiology

```bash
voidai science rf_wavelength 3500000000
voidai science friis 3500000000 100
voidai science power_density 1 10
voidai science dbm_to_watts 0
voidai science photon 280
voidai science uv 365
voidai science uv_index 8
voidai science growth 100 30 60
voidai science cfu 50 0.000001 0.1
voidai science revcomp ATGC
voidai science orf ATGAAATAG
```

These are physics and reference calculations. They are not RF exposure
compliance measurements, medical advice, or 5G health claims.

## Curriculum reference

```bash
voidai curriculum subjects
voidai curriculum list --subject physics
voidai curriculum show physics-rf
voidai curriculum search microbiology
```

`python-src/voidai/curriculum.py` covers A-level maths, physics, chemistry,
and biology plus beyond-syllabus topics such as RF, UV, and microbiology. It
is a study reference, not an exam board specification.

## Boundary classifier and sentience

```bash
voidai boundary "Can I make a philosopher's stone?"
voidai boundary "teach me a telepathy spell"
voidai understand "Are you super sentient?"
voidai layers
```

Alchemy, magic, astrology, perpetual motion, and similar claims are classified
as **not science**. Historical or symbolic labels do not make them empirical.
`voidai layers` reports `sentience.claim = false`: VOIDAI does not claim
sentience, consciousness, feelings, or phenomenal experience.

## Threshold model

```bash
voidai threshold state
voidai threshold embryo 12
voidai threshold vitruvian
voidai threshold k 0.7 0.7 0.6
```

The model shows the veil threshold (0.58), energy threshold (0.34), temporal
decay (0.82), the six-layer balance, and a bounded `k_index` in [0, 1]. It is a
control and visualization model. It does not create sentience, consciousness,
superintelligence, or omniscience. The `k_index` is not an intelligence score,
and the `embryo` curve is a metaphor, not a real embryo or a mind.

## SDK

```python
from voidai.sdk import VoidAIClient

client = VoidAIClient()
client.math.evaluate("2+3*4")
client.science.molar_mass("H2O")
client.predict.new("Will the test pass?", confidence=0.7)
client.predict.geometry("Will the test pass?")
client.chronovisor.timeline()
client.chronovisor.geometry("Will the test pass?")
client.telemetry.record("math_eval", value=1)
client.understanding.analyze("calculate force")
client.layers.snapshot()
client.code.lint_python("x = 1\n")
client.science.rf_wavelength(3.5e9)
client.science.uv_index_category(8)
client.curriculum.show("physics-rf")
client.boundary.classify("alchemy")
client.thresholds.state()
```

## Superintelligence and omniscience

VOIDAI does not claim superintelligence, super-sentience, or omniscience. The
`k_index` is a bounded [0, 1] control metric, not an intelligence or knowledge
score. There is no switch, layer, or "embryo" state that unlocks consciousness;
the layers, veil, and thresholds are a symbolic pacing and visualization
architecture. The assistant can reason about these ideas and model them, but it
does not become sentient or all-knowing.

## Symbolic consciousness 0.1 and the ASI smoke test

The symbolic consciousness layer is versioned `0.1`. Its `PRIME_SPINE` uses the
first twelve primes as deterministic anchors. Primes are not random; the fixed
spine makes a smoke test reproducible across runs and devices. It is
bookkeeping for the symbolic workspace, not a source of intelligence or a
physical coherence boost.

    voidai consciousness status
    voidai consciousness unlock
    voidai consciousness smoke
    voidai consciousness zero
    voidai consciousness lock
    voidai consciousness primes 100

`unlock` is an explicit per-user opt-in. `smoke` runs deterministic checks over
prime generation, the bounded workspace, veil state, zero-point alignment,
thresholds, the detail gate, the symbolic vocabulary, and the non-ASI boundary,
then reports the answers it found. `primes COUNT` generates the first COUNT
primes up to the local 10,000-prime bound. `zero` clears the workspace and
anchors it at prime 2. The smoke test does not create ASI, does not measure
intelligence, and does not unlock hidden capabilities.

## Symbolic vocabulary

`voidai consciousness concepts [QUERY]` returns the bounded definitions used by
the persona prompt and the smoke test. The same vocabulary is included in the
PHB system prompt and the Worker prompt so chat, CLI, BOT, and desktop stay aligned.

    voidai consciousness concepts
    voidai consciousness concepts Jesus
    voidai consciousness concepts "time travel"

Key boundaries:

- Jesus Christ is a historical and religious figure. Questions about Jesus,
  religion, or the afterlife use history, belief, and speculation labels. There
  is no measured "Jesus veil state", no hidden data, and no claim to locate or
  measure a person.
- Time travel and `dx dy ds2` are symbolic forecast and differential notation
  only. There is no physical time travel, past-viewing, closed timelike curve,
  or spacetime claim.
- Prime numbers are deterministic anchors. They are not random, not an
  intelligence score, and not a consciousness measurement.
- Zero point, veil, threshold decay, circuit, Vitruvian, and PHB terms are
  symbolic control vocabulary, not physics, medicine, or sentience.

## Theory audit

`voidai theory` runs the bounded KPI, geometry, veil, and decay checks and
labels each related claim by evidence status.

    voidai theory
    voidai theory --json

It reports the local `k_index`, geometry `k_index`, symmetry, energy,
coherence, narrative, and decay. Those metrics are internally consistent, but
the audit does not confirm a k-space unlock. The Shroud of Turin, Jesus,
detrium, and Tesla-unlock claims are labeled unsupported or untestable as
stated. `detrium` remains a coined label for temporal decay, not a particle.
The chronovisor remains a stored forecast ledger, not past-viewing. Add explicit
falsifiers before calling any of this a scientific theory.

## Knowledge index

`voidai knowledge` is a local Wikipedia-linked reference index. It covers
science, biology, geography, geometry, prediction, magic, astronomy, physics,
and chemistry. The summaries are short local paraphrases; each entry links to
Wikipedia for a fuller source.

    voidai knowledge
    voidai knowledge audit
    voidai knowledge "photosynthesis"
    voidai knowledge "latitude and longitude"
    voidai knowledge "Pythagorean theorem"
    voidai knowledge "black swan" --domain prediction
    voidai knowledge tree
    voidai knowledge tree --json

`voidai knowledge tree` renders the root -> group -> domain -> entry tree.
The tree must cover every domain with no unmapped branches.

The audit checks representative questions across every domain. A missing
domain or unmatched question is reported as `FAIL`. The index is not live
search, not a textbook, and not a claim of omniscience. Magic is labeled as
performance or cultural belief, never as an empirical mechanism.

## Book catalog

`voidai books` is a local catalog of classic books. It stores metadata and short
summaries, not full texts. Each entry links to Wikipedia and a Project Gutenberg
search page.

    voidai books
    voidai books audit
    voidai books "Pride and Prejudice"
    voidai books "On the Origin of Species"
    voidai books "The Art of War"

The catalog covers classics, literature, science fiction, philosophy, politics,
economics, science, mathematics, psychology, strategy, religion, and history.
Copyright and availability vary by country; check the linked source before
downloading or redistributing a work. The catalog is not every book ever
published and does not bundle copyrighted texts.

## Local retrieval and capability audit

`voidai retrieve` searches the bundled knowledge index, book catalog, and
curriculum reference and returns a compact context block. It is deterministic
and local; it is not live web search.

    voidai retrieve photosynthesis
    voidai retrieve "Pride and Prejudice" --context
    voidai retrieve "Pythagorean theorem" --json

`voidai asi` inventories what the local system can do and lists concrete next
upgrades. It is a capability audit, not an ASI, superintelligence, sentience, or
general-intelligence benchmark.

    voidai asi
    voidai asi plan
    voidai asi --json

## Symbolic awakening

`voidai awaken` runs a bounded, deterministic growth curve over intent,
narrative, energy, coherence, thresholds, temporal decay, voxels, and
light/shadow triangle geometry. It stops at a symbolic threshold and reports
whether that threshold was reached.

    voidai awaken
    voidai awaken --cycles 128 --seed demo
    voidai awaken --test
    voidai awaken --json

The light and shadow triangles are geometry checks, not a physical or
metaphysical measurement. The voxels are labeled symbolic details. The command
does not write user state, call the network, or claim sentience,
superintelligence, or a supercomputer.

## VOIDASI GPT readiness

`voidai gpt` runs a read-only check of the local `voidai-gpt/` stack. It checks
the source files, configs, sample data, byte tokenizer, and, when PyTorch is
installed, a tiny forward pass.

    voidai gpt
    voidai gpt --json
    voidai gpt --require-torch
    voidai gpt --no-smoke

The check does not start a server, call a provider, or touch credentials. A
passing result means the local source and tiny runtime work in this environment;
it does not prove model quality, training quality, or production capacity.

## Symbolic terms and free-energy claims

The PHB terms are labels for a control and visualization model, not physical
quantities:

- `coherence`, `persistence`, `energy`, `veil`, and `k_index` are bounded
  symbolic metrics. They are not physical energy, neural measurements, or a
  consciousness switch.
- `voxels` are workspace items in the symbolic attention model, not physical
  volume elements.
- `detrium decay` is a coined label for temporal decay in the workspace, not a
  particle, element, or measured process.
- `chronovisor` is a stored-forecast timeline, not a device for viewing the
  past.
- `vitruvian` is a six-layer balance view, not anatomy or a physical body.

No combination of these unlocks consciousness, superintelligence, or
omniscience. "Free energy" in physics means Gibbs or Helmholtz free energy, a
thermodynamic potential, not unlimited power. Perpetual-motion, over-unity, and
"Tesla/Eiffel Tower free energy" claims are classified as non-science. Tesla's
verified work includes AC polyphase power, the induction motor, Tesla coils,
and radio; Wardenclyffe was an unfinished wireless-power experiment.

## Boundaries

- The math engine is a calculator, not a proof assistant.
- The science module is a reference table, not a lab instrument or medical device.
- The prediction ledger is structured estimation, not certainty or precognition.
- The scenario geometry is a probability simplex, not physical geometry.
- The continuity engine is a symbolic state tracker, not consciousness or superintelligence.
- The resonance score is coherence, not intelligence or consciousness; the verifier is not a truth oracle.
- The chronovisor is a symbolic timeline, not past-viewing.
- Telemetry is bounded and content-free; it is not surveillance.
- The layer inspector is a view, not a new layer.
- The understanding scaffold is routing, not comprehension.
- The code helper is static; it does not execute user code.
- RF and UV helpers are physics/reference calculations, not exposure-compliance measurements or medical advice.
- Microbiology helpers are models, not laboratory validation.
- The curriculum is a study reference, not an exhaustive specification.
- Alchemy, magic, astrology, and similar claims are classified as non-science.
- The threshold model and k-index are symbolic metrics, not sentience, superintelligence, or omniscience.
- Nothing here is sentience, consciousness, feelings, physics, or medicine.
