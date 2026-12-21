"""Dependency-free quantum circuit simulation and BB84 education tools.

This is a statevector simulator for small circuits. It is useful for learning,
visualisation, and deterministic tests. It is not a quantum computer and makes
no speedup or hardware claims.

The BB84 routine is an educational simulation of the protocol, not a deployed
quantum key distribution link. Real QKD needs a physical quantum channel and
authenticated classical post-processing.
"""

from __future__ import annotations

import bisect
import cmath
import hashlib
import math
import random

MAX_QUBITS = 8
MAX_GATES = 512
MAX_SHOTS = 100000

DISCLOSURE = (
    "Statevector simulation only. Not a quantum computer, not hardware, and "
    "not a security guarantee."
)

BB84_DISCLOSURE = (
    "BB84 simulation for education. A real QKD link needs a physical quantum "
    "channel and authenticated classical post-processing."
)


class QuantumError(ValueError):
    """Raised for an invalid circuit, gate, or parameter."""


def _seed(value):
    raw = str(value if value is not None else "voidai-quantum").encode("utf-8")[:256]
    return int.from_bytes(hashlib.sha256(raw).digest()[:8], "big")


def _clamp_int(value, low, high, fallback):
    try:
        value = int(value)
    except (TypeError, ValueError):
        return fallback
    return max(low, min(high, value))


def _qubit(value, qubits):
    try:
        value = int(value)
    except (TypeError, ValueError):
        raise QuantumError("qubit index must be an integer")
    if value < 0 or value >= qubits:
        raise QuantumError("qubit index %d is outside 0..%d" % (value, qubits - 1))
    return value


def _angle(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise QuantumError("angle must be a number")
    if not math.isfinite(value) or abs(value) > 1000:
        raise QuantumError("angle must be finite and bounded")
    return value


def _gate_matrix(name, theta=0.0):
    if name == "H":
        s = 1.0 / math.sqrt(2.0)
        return ((s, s), (s, -s))
    if name == "X":
        return ((0, 1), (1, 0))
    if name == "Y":
        return ((0, -1j), (1j, 0))
    if name == "Z":
        return ((1, 0), (0, -1))
    if name == "S":
        return ((1, 0), (0, 1j))
    if name == "T":
        return ((1, 0), (0, cmath.exp(1j * math.pi / 4.0)))
    half = theta / 2.0
    c = math.cos(half)
    s = math.sin(half)
    if name == "RX":
        return ((c, -1j * s), (-1j * s, c))
    if name == "RY":
        return ((c, -s), (s, c))
    if name == "RZ":
        return ((cmath.exp(-1j * half), 0), (0, cmath.exp(1j * half)))
    raise QuantumError("unknown single-qubit gate: %s" % name)


class Circuit:
    """A bounded statevector circuit with a small, explicit gate set."""

    def __init__(self, qubits=2):
        self.qubits = _clamp_int(qubits, 1, MAX_QUBITS, 2)
        self.gates = []
        self._state = None

    def _ensure(self):
        if self._state is None:
            self._state = [0j] * (1 << self.qubits)
            self._state[0] = 1 + 0j
        return self._state

    def _record(self, name, targets, params=()):
        if len(self.gates) >= MAX_GATES:
            raise QuantumError("gate limit is %d" % MAX_GATES)
        self.gates.append({
            "gate": name,
            "targets": list(targets),
            "params": [round(float(p), 8) for p in params],
        })

    def h(self, q):
        q = _qubit(q, self.qubits)
        self._single("H", q)
        self._record("H", (q,))
        return self

    def x(self, q):
        q = _qubit(q, self.qubits)
        self._single("X", q)
        self._record("X", (q,))
        return self

    def y(self, q):
        q = _qubit(q, self.qubits)
        self._single("Y", q)
        self._record("Y", (q,))
        return self

    def z(self, q):
        q = _qubit(q, self.qubits)
        self._single("Z", q)
        self._record("Z", (q,))
        return self

    def s(self, q):
        q = _qubit(q, self.qubits)
        self._single("S", q)
        self._record("S", (q,))
        return self

    def t(self, q):
        q = _qubit(q, self.qubits)
        self._single("T", q)
        self._record("T", (q,))
        return self

    def rx(self, q, theta):
        q = _qubit(q, self.qubits)
        theta = _angle(theta)
        self._single("RX", q, theta)
        self._record("RX", (q,), (theta,))
        return self

    def ry(self, q, theta):
        q = _qubit(q, self.qubits)
        theta = _angle(theta)
        self._single("RY", q, theta)
        self._record("RY", (q,), (theta,))
        return self

    def rz(self, q, theta):
        q = _qubit(q, self.qubits)
        theta = _angle(theta)
        self._single("RZ", q, theta)
        self._record("RZ", (q,), (theta,))
        return self

    def cx(self, control, target):
        control = _qubit(control, self.qubits)
        target = _qubit(target, self.qubits)
        if control == target:
            raise QuantumError("control and target must differ")
        self._cnot(control, target)
        self._record("CX", (control, target))
        return self

    def cnot(self, control, target):
        return self.cx(control, target)

    def cz(self, control, target):
        control = _qubit(control, self.qubits)
        target = _qubit(target, self.qubits)
        if control == target:
            raise QuantumError("control and target must differ")
        state = self._ensure()
        for index in range(len(state)):
            if (index >> control) & 1 and (index >> target) & 1:
                state[index] = -state[index]
        self._record("CZ", (control, target))
        return self

    def swap(self, left, right):
        left = _qubit(left, self.qubits)
        right = _qubit(right, self.qubits)
        if left == right:
            raise QuantumError("swap qubits must differ")
        state = self._ensure()
        for index in range(len(state)):
            lb = (index >> left) & 1
            rb = (index >> right) & 1
            if lb == 0 and rb == 1:
                other = index ^ (1 << left) ^ (1 << right)
                state[index], state[other] = state[other], state[index]
        self._record("SWAP", (left, right))
        return self

    def rzz(self, left, right, theta):
        left = _qubit(left, self.qubits)
        right = _qubit(right, self.qubits)
        if left == right:
            raise QuantumError("RZZ qubits must differ")
        theta = _angle(theta)
        self._cnot(left, right)
        self._single("RZ", right, theta)
        self._cnot(left, right)
        self._record("RZZ", (left, right), (theta,))
        return self

    def _single(self, name, q, theta=0.0):
        state = self._ensure()
        matrix = _gate_matrix(name, theta)
        step = 1 << q
        for base in range(0, len(state), step << 1):
            for offset in range(step):
                i = base + offset
                j = i + step
                a = state[i]
                b = state[j]
                state[i] = matrix[0][0] * a + matrix[0][1] * b
                state[j] = matrix[1][0] * a + matrix[1][1] * b

    def _cnot(self, control, target):
        state = self._ensure()
        bit = 1 << target
        for index in range(len(state)):
            if (index >> control) & 1 and not (index & bit):
                other = index | bit
                state[index], state[other] = state[other], state[index]

    def reset(self):
        self.gates = []
        self._state = None
        return self

    def statevector(self):
        return list(self._ensure())

    def probabilities(self):
        state = self._ensure()
        return [abs(amplitude) ** 2 for amplitude in state]

    def sample(self, shots=1024, seed=None):
        shots = _clamp_int(shots, 1, MAX_SHOTS, 1024)
        probs = self.probabilities()
        total = sum(probs)
        if total <= 0:
            raise QuantumError("statevector has no probability mass")
        cumulative = []
        running = 0.0
        for probability in probs:
            running += probability / total
            cumulative.append(running)
        rng = random.Random(_seed(seed) if seed is not None else None)
        counts = {}
        for _ in range(shots):
            index = bisect.bisect_left(cumulative, rng.random())
            index = min(index, len(probs) - 1)
            counts[index] = counts.get(index, 0) + 1
        return counts

    def run(self, shots=1024, seed=None):
        probs = self.probabilities()
        counts = self.sample(shots=shots, seed=seed)
        width = self.qubits
        states = []
        for index, probability in enumerate(probs):
            if probability <= 1e-12:
                continue
            states.append({
                "index": index,
                "bits": format(index, "0%db" % width),
                "probability": round(probability, 10),
            })
        entropy = 0.0
        for probability in probs:
            if probability > 0:
                entropy -= probability * math.log(probability, 2)
        purity = sum(probability * probability for probability in probs)
        return {
            "qubits": self.qubits,
            "gates": list(self.gates),
            "gate_count": len(self.gates),
            "shots": _clamp_int(shots, 1, MAX_SHOTS, 1024),
            "states": states,
            "counts": [
                {"bits": format(index, "0%db" % width), "count": count}
                for index, count in sorted(counts.items())
            ],
            "most_likely": max(states, key=lambda item: item["probability"])["bits"] if states else None,
            "entropy_bits": round(entropy, 8),
            "purity": round(purity, 8),
            "disclosure": DISCLOSURE,
        }


def bell():
    circuit = Circuit(2)
    circuit.h(0)
    circuit.cx(0, 1)
    return circuit


def ghz(qubits=3):
    circuit = Circuit(qubits)
    circuit.h(0)
    for index in range(1, circuit.qubits):
        circuit.cx(0, index)
    return circuit


def superposition(qubits=2):
    circuit = Circuit(qubits)
    for index in range(circuit.qubits):
        circuit.h(index)
    return circuit


def from_program(program, qubits=None):
    """Build a circuit from ``H 0; CX 0 1; RZ 1 0.5`` style lines."""
    text = str(program or "").strip()
    if not text:
        raise QuantumError("program is empty")
    lines = []
    for chunk in text.replace(";", "\n").splitlines():
        line = chunk.split("#", 1)[0].strip()
        if line:
            lines.append(line)
    if qubits is None:
        qubits = 2
        for line in lines:
            parts = line.split()
            if parts and parts[0].upper() in ("QUBITS", "QUBIT"):
                if len(parts) < 2:
                    raise QuantumError("QUBITS needs a count")
                qubits = int(parts[1])
                lines.remove(line)
                break
    circuit = Circuit(qubits)
    for line in lines:
        parts = line.split()
        name = parts[0].upper()
        args = parts[1:]
        try:
            if name in ("H", "X", "Y", "Z", "S", "T"):
                if len(args) != 1:
                    raise QuantumError("%s needs one qubit" % name)
                getattr(circuit, name.lower())(args[0])
            elif name in ("RX", "RY", "RZ"):
                if len(args) != 2:
                    raise QuantumError("%s needs a qubit and an angle" % name)
                getattr(circuit, name.lower())(args[0], args[1])
            elif name in ("CX", "CNOT", "CZ", "SWAP", "RZZ"):
                if len(args) != 2 and not (name == "RZZ" and len(args) == 3):
                    raise QuantumError("%s needs two qubits%s" % (
                        name, " and an angle" if name == "RZZ" else ""))
                getattr(circuit, name.lower())(*args)
            elif name in ("M", "MEASURE"):
                continue
            else:
                raise QuantumError("unknown gate: %s" % name)
        except (TypeError, ValueError) as exc:
            if isinstance(exc, QuantumError):
                raise
            raise QuantumError(str(exc))
    return circuit


def bb84(bits=128, eavesdropper=False, seed=None):
    """Simulate one BB84 key exchange and report the sifted error rate."""
    bits = _clamp_int(bits, 8, 256, 128)
    rng = random.Random(_seed(seed) if seed is not None else None)
    alice_bits = [rng.getrandbits(1) for _ in range(bits)]
    alice_bases = [rng.getrandbits(1) for _ in range(bits)]
    bob_bases = [rng.getrandbits(1) for _ in range(bits)]
    eve_bases = [rng.getrandbits(1) for _ in range(bits)] if eavesdropper else []
    eve_bits = [
        alice_bits[index] if eve_bases[index] == alice_bases[index] else rng.getrandbits(1)
        for index in range(bits)
    ] if eavesdropper else []
    bob_bits = []
    for index in range(bits):
        source_bits = eve_bits if eavesdropper else alice_bits
        source_bases = eve_bases if eavesdropper else alice_bases
        if bob_bases[index] == source_bases[index]:
            bob_bits.append(source_bits[index])
        else:
            bob_bits.append(rng.getrandbits(1))
    sifted = [index for index in range(bits) if alice_bases[index] == bob_bases[index]]
    alice_key = [alice_bits[index] for index in sifted]
    bob_key = [bob_bits[index] for index in sifted]
    errors = sum(1 for left, right in zip(alice_key, bob_key) if left != right)
    error_rate = (errors / len(sifted)) if sifted else 0.0
    status = "insufficient sifted bits" if len(sifted) < 4 else (
        "compromised" if error_rate > 0.11 else "secure"
    )
    warning = ""
    if eavesdropper and bits < 128:
        warning = (
            "fewer than 128 bits; eavesdropper detection is statistical "
            "and may miss Eve."
        )
    return {
        "bits": bits,
        "eavesdropper": bool(eavesdropper),
        "alice_bits": alice_bits,
        "alice_bases": alice_bases,
        "bob_bases": bob_bases,
        "bob_bits": bob_bits,
        "eve_bases": eve_bases,
        "sifted_indices": sifted,
        "alice_key": alice_key,
        "bob_key": bob_key,
        "key": alice_key if status == "secure" else [],
        "error_rate": round(error_rate, 6),
        "status": status,
        "threshold": 0.11,
        "warning": warning,
        "disclosure": BB84_DISCLOSURE,
    }


def _cut_size(bits, edges):
    return sum(1 for left, right in edges if ((bits >> left) & 1) != ((bits >> right) & 1))


def _expected_cut(probs, edges):
    total = 0.0
    for index, probability in enumerate(probs):
        total += probability * _cut_size(index, edges)
    return total


def maxcut(edges, qubits=None, layers=1, shots=2048, seed=None):
    """Run a small QAOA circuit for Max-Cut and return the best sampled cut."""
    clean = []
    for edge in edges or []:
        if not isinstance(edge, (list, tuple)) or len(edge) != 2:
            raise QuantumError("each edge must be [left, right]")
        clean.append((int(edge[0]), int(edge[1])))
    if not clean:
        clean = [(0, 1), (1, 2), (2, 3), (3, 0)]
    qubits = qubits or (max(max(edge) for edge in clean) + 1)
    qubits = _clamp_int(qubits, 2, MAX_QUBITS, 4)
    for left, right in clean:
        if left == right or left < 0 or right < 0 or left >= qubits or right >= qubits:
            raise QuantumError("edge is outside the circuit")
    layers = _clamp_int(layers, 1, 4, 1)
    shots = _clamp_int(shots, 32, MAX_SHOTS, 2048)
    circuit = Circuit(qubits)
    for index in range(qubits):
        circuit.h(index)
    # A small deterministic QAOA angle schedule. It is not tuned per graph.
    for layer in range(layers):
        gamma = 0.7 - 0.1 * layer
        beta = 0.4 + 0.1 * layer
        for left, right in clean:
            circuit.rzz(left, right, -gamma)
        for index in range(qubits):
            circuit.rx(index, 2.0 * beta)
    result = circuit.run(shots=shots, seed=seed)
    counts = result["counts"]
    most_likely = max(counts, key=lambda item: (item["count"], item["bits"]))
    sampled = [(int(item["bits"], 2), item["count"]) for item in counts]
    best_index, best_count = max(
        sampled,
        key=lambda pair: (_cut_size(pair[0], clean), pair[1], -pair[0]),
    )
    best_bits = format(best_index, "0%db" % qubits)
    best_cut = _cut_size(best_index, clean)
    optimal = max(_cut_size(index, clean) for index in range(1 << qubits))
    expected_cut = _expected_cut(circuit.probabilities(), clean)
    return {
        "qubits": qubits,
        "edges": [list(edge) for edge in clean],
        "layers": layers,
        "shots": shots,
        "counts": counts,
        "best_bits": best_bits,
        "best_count": best_count,
        "best_cut": best_cut,
        "most_likely_bits": most_likely["bits"],
        "most_likely_count": most_likely["count"],
        "most_likely_cut": _cut_size(int(most_likely["bits"], 2), clean),
        "optimal_cut": optimal,
        "approximation_ratio": round((best_cut / optimal) if optimal else 0.0, 6),
        "expected_cut": round(expected_cut, 6),
        "expected_ratio": round((expected_cut / optimal) if optimal else 0.0, 6),
        "disclosure": (
            "QAOA simulation for small graphs. best_cut is the highest cut among "
            "sampled bitstrings, not evidence of quantum advantage."
        ),
    }


def _circuit_text(result):
    lines = [
        "PHB QUANTUM CIRCUIT",
        "- qubits: %d" % result["qubits"],
        "- gates: %d" % result["gate_count"],
        "- entropy: %.4f bits" % result["entropy_bits"],
        "- most likely: %s" % result["most_likely"],
        "",
        "Probabilities:",
    ]
    for state in sorted(result["states"], key=lambda item: -item["probability"])[:12]:
        lines.append("  %s  %.4f" % (state["bits"], state["probability"]))
    lines.append("")
    lines.append(result["disclosure"])
    return "\n".join(lines)


def _bb84_text(result):
    lines = [
        "PHB QUANTUM // BB84 KEY EXCHANGE",
        "- bits sent: %d" % result["bits"],
        "- sifted bits: %d" % len(result["sifted_indices"]),
        "- error rate: %.2f%%" % (result["error_rate"] * 100),
        "- status: %s" % result["status"].upper(),
        "- key: %s" % ("".join(str(bit) for bit in result["key"][:32]) or "(discarded)"),
        "",
        result["disclosure"],
    ]
    if result.get("warning"):
        lines.insert(-2, "- warning: " + result["warning"])
    return "\n".join(lines)


def _maxcut_text(result):
    lines = [
        "PHB QUANTUM // QAOA MAX-CUT",
        "- qubits: %d" % result["qubits"],
        "- edges: %s" % result["edges"],
        "- layers: %d" % result["layers"],
        "- best sampled cut: %d / optimal %d" % (result["best_cut"], result["optimal_cut"]),
        "- best sampled ratio: %.3f" % result["approximation_ratio"],
        "- best sampled bits: %s" % result["best_bits"],
        "- expected cut: %.3f (ratio %.3f)" % (
            result["expected_cut"], result["expected_ratio"],
        ),
        "- most likely cut: %d at %s" % (
            result["most_likely_cut"], result["most_likely_bits"],
        ),
        "",
        result["disclosure"],
    ]
    return "\n".join(lines)


def command(arg="", user=None):
    """Handle ``@quantum`` style text for the CLI and chat pipeline."""
    text = str(arg or "").strip()
    parts = text.split()
    action = parts[0].lower() if parts else "status"
    seed = "%s:%s" % (user or "voidai", text or "status")
    try:
        if action in ("status", "help"):
            return "\n".join([
                "PHB QUANTUM LAB",
                "- @quantum bell: Bell pair probabilities",
                "- @quantum ghz N: GHZ state",
                "- @quantum maxcut: QAOA Max-Cut demo",
                "- @qkd BITS [eve]: BB84 key exchange simulation",
                "- @quantum run QUBITS | H 0; CX 0 1",
                "",
                "Statevector simulation for small circuits. No hardware or speedup claims.",
            ])
        if action == "bell":
            return _circuit_text(bell().run(shots=1024, seed=seed))
        if action == "ghz":
            count = _clamp_int(parts[1] if len(parts) > 1 else 3, 2, MAX_QUBITS, 3)
            return _circuit_text(ghz(count).run(shots=1024, seed=seed))
        if action in ("superposition", "plus"):
            count = _clamp_int(parts[1] if len(parts) > 1 else 2, 1, MAX_QUBITS, 2)
            return _circuit_text(superposition(count).run(shots=1024, seed=seed))
        if action == "bb84":
            bits = _clamp_int(parts[1] if len(parts) > 1 else 128, 8, 256, 128)
            eve = len(parts) > 2 and parts[2].lower() in ("eve", "eavesdropper", "on")
            return _bb84_text(bb84(bits=bits, eavesdropper=eve, seed=seed))
        if action == "maxcut":
            return _maxcut_text(maxcut([(0, 1), (1, 2), (2, 3), (3, 0)], layers=2, seed=seed))
        if action == "run":
            if len(parts) < 2:
                raise QuantumError("usage: @quantum run QUBITS | H 0; CX 0 1")
            qubits = _clamp_int(parts[1], 1, MAX_QUBITS, 2)
            program = text.split(None, 2)[2] if len(parts) > 2 else ""
            return _circuit_text(from_program(program, qubits=qubits).run(shots=1024, seed=seed))
        raise QuantumError("unknown quantum command: %s" % action)
    except QuantumError as exc:
        return "Quantum error: " + str(exc)
