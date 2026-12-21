# Quantum Lab and post-quantum security

VOIDAI 1.8 adds a local Quantum Lab, a five-axis PHB mind state, and optional
post-quantum cryptography tooling. These features are deliberately split into
what is real, what is simulated, and what is still a platform limit.

## What is real

- A dependency-free **statevector simulator** for 1–8 qubits. It applies real
  quantum gate matrices and returns amplitudes, probabilities, measurement
  counts, purity, and entropy.
- A **BB84 intercept-resend simulation** for education. It models basis
  comparison, sifting, error-rate estimation, and key discard.
- A **QAOA Max-Cut simulation** for small graphs. It builds a real parameterised
  circuit and samples cuts. It does not claim quantum advantage.
- A **five-axis PHB mind state** with per-user persistence. It is a symbolic
  planning model, not neuroscience or a diagnosis.
- Optional **ML-DSA-65 signatures** and **ML-KEM-768 encapsulation** through the
  vetted `cryptography` package.
- Hybrid **X25519MLKEM768 TLS** verification through
  `scripts/check_tls_pq.py`.

## What is not claimed

- No quantum hardware is used.
- No quantum speedup or advantage is claimed.
- BB84 here is a simulator, not a deployed QKD link.
- The app does not carry a “quantum-proof” badge.
- Android APK and iOS IPA signatures remain platform-classical.
- The Worker gate key and Supabase JWT remain shared/provider-managed secrets.

## Quantum Lab UI

Open **QUANTUM** in the Astra toolbar, or use `/quantum`, `/qkd`, or `/mind`.

| Tab | What it does |
|---|---|
| CIRCUIT | Edit a gate program, run it locally, and inspect probability bars |
| QKD | Run BB84 with or without an intercept-resend eavesdropper |
| PHB MIND | Adjust five axes, set a goal, sync toward the target, and read recommendations |
| SECURITY | Show the honest transport, manifest, application, and package-signing posture |

BB84 defaults to 128 bits. Below 128 bits the result carries a small-sample
warning because intercept-resend detection is statistical. The key is discarded
when the sifted error rate exceeds 11%. The Python and shared UI paths both use
Eve's measured bit, not Alice's bit, when the eavesdropper is enabled.

The lab is local-only. It does not send circuits, keys, or mind state to the
Worker, Supabase, or any third party.

### Circuit language

```text
H 0
CX 0 1
RZ 1 0.25
```

Supported gates: `H`, `X`, `Y`, `Z`, `S`, `T`, `RX`, `RY`, `RZ`, `CX`/`CNOT`,
`CZ`, `SWAP`, and `RZZ`. A semicolon or newline separates instructions.
Measurement is performed by `run()`; `M` and `MEASURE` are accepted as no-ops
so copied teaching circuits still parse.

Limits: 8 qubits, 512 gates, 100,000 shots.

## Python SDK

```python
from voidai import quantum

bell = quantum.bell().run(shots=2048, seed="demo")
print(bell["counts"])

circuit = quantum.from_program("H 0; CX 0 1; RZ 1 0.5", qubits=2)
print(circuit.run(shots=1024)["states"])

qkd = quantum.bb84(bits=128, eavesdropper=True, seed="eve")
print(qkd["status"], qkd["error_rate"])

cut = quantum.maxcut([(0, 1), (1, 2), (2, 3), (3, 0)], layers=2)
print(cut["best_bits"], cut["best_cut"], cut["optimal_cut"])
```

## CLI

```sh
voidai quantum bell --shots 2048
voidai quantum ghz --qubits 4
voidai quantum run --qubits 2 "H 0; CX 0 1"
voidai quantum bb84 --bits 128 --eve
voidai quantum maxcut --layers 2
voidai quantum status --json
```

The BOT CLI and desktop app expose `/quantum`, `/qkd`, and `/mind`.

## QAOA benchmark and limits

`scripts/eval_quantum.py` runs QAOA Max-Cut on 10 fixed graphs (3 to 8 nodes)
for 1, 2, and 3 layers at 4,096 shots. Results on the local statevector
simulator:

| Layers | Best sampled ratio | Expected ratio | Most likely ratio |
|---:|---:|---:|---:|
| 1 | 1.000 | 0.815 | 0.967 |
| 2 | 1.000 | 0.659 | 0.742 |
| 3 | 1.000 | 0.661 | 0.675 |

The best-sampled ratio is 1.000 because 4,096 shots cover every small
statevector. That is sampling coverage, not quantum advantage. The expected cut
is the honest quality measure, and it does not improve with more layers because
the angle schedule is fixed, not tuned per graph.

The benchmark also caught a reporting bug. `maxcut()` used to label the most
frequent bitstring as the best cut, even when another sampled bitstring had a
higher cut. It now reports both `best_cut` and `most_likely_cut`, plus
`expected_ratio`. The triangle at layer 2 is the regression case: most likely
cut 0, best sampled cut 2.

This is statevector simulation on a CPU. It is not quantum hardware, and it
does not demonstrate a speedup.

## PHB mind state

The five axes are curiosity, focus, openness, rigor, and creativity. The target
state is a planning target, not a clinical norm. The engine stores one JSON file
per user under `VOIDAI_HOME/users/<user>/phb_mind.json`.

```python
from voidai import phb_mind

phb_mind.observe("I need to verify this design with a test", "alice")
phb_mind.command("goal ship the upgrade", "alice")
print(phb_mind.command("sync", "alice"))
```

## Post-quantum cryptography

Install the optional extra:

```sh
python -m pip install "voidai[pqc]"
voidai pqc status
```

### ML-DSA-65 signatures

```sh
voidai pqc keygen --out .keys
voidai pqc sign release-manifest.json --key .keys/ml-dsa-65-private.pem
voidai pqc verify release-manifest.json \
  --sig release-manifest.json.mldsa65.sig \
  --pub .keys/ml-dsa-65-public.pem
```

### ML-KEM-768 encapsulation

```sh
voidai pqc kem-keygen --out .keys
voidai pqc encapsulate --pub .keys/ml-kem-768-public.pem
voidai pqc decapsulate --key .keys/ml-kem-768-private.pem --ciphertext BASE64
```

The CLI withholds the shared secret by default and prints its SHA-256. Add
`--show-secret` only when you need to pipe the key into another process. The
private key is written with owner-only permissions. Do not commit `.keys`.
The release process may publish the public key and signature; the private key
stays in the signing environment.

### Release manifest

```sh
voidai pqc manifest dist/* \
  --root dist \
  --version 1.8.55 \
  --out release-manifest.json \
  --sign \
  --key .keys/ml-dsa-65-private.pem
```

The manifest records SHA-256 for every release asset. The signature covers the
manifest, so one ML-DSA verification protects the whole set. This does not
replace APK or IPA signing; it adds an independent post-quantum integrity layer.

## Transport verification

```sh
python3 scripts/check_tls_pq.py
```

The script fails unless the managed endpoints negotiate a hybrid group and the
certificate verifies. It checks transport only. It does not test application
cryptography.

## Security boundaries

- The Quantum Lab runs in the WebView and in the Python process. It has no
  network path.
- The lab does not store provider keys, the Worker gate key, or Supabase tokens.
- The mind-state file contains only axis values, a goal, and recent local text.
- The PQC extra is optional. A base install still works offline and online.
- The Worker and Supabase configuration are unchanged.
- No medical, immortality, detox, or physical-healing claim is part of these
  features.

## Falsification criteria

- If a gate fails a known-answer test, do not ship the simulator.
- If BB84 with an eavesdropper does not raise the sifted error rate, do not
  describe it as an intercept-resend model.
- If QAOA returns a cut above the brute-force optimum, stop and fix the test.
- If ML-DSA or ML-KEM known-answer tests fail, do not sign a release.
- If hybrid TLS is not negotiated, do not claim post-quantum transport.
- If the release manifest cannot be verified with the published public key, do
  not publish the release.
