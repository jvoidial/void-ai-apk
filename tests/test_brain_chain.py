"""The PHB brain chain must stay a deterministic, bounded transition.

The layer cycle is the closest thing the symbolic brain has to a Markov chain:
each layer reads the value the layer below just wrote and writes only itself.
These tests pin the transition formula, determinism, and boundedness so a
prompt or routing change cannot silently break the chain.
"""

import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import consciousness, engine  # noqa: E402

NODE_HARNESS = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[2], 'utf8');
const start = src.indexOf('class Oscillator');
const end = src.indexOf('const BRAIN = new VoidBrain();', start);
if (start < 0 || end < 0) {
  console.error('brain classes not found');
  process.exit(2);
}
eval(src.slice(start, end) + '\nglobalThis.Oscillator = Oscillator; globalThis.VoidBrain = VoidBrain;');
const a = new VoidBrain();
const b = new VoidBrain();
let last = 0;
for (let i = 0; i < 200; i += 1) {
  last = 1000 + i * 137;
  a.tick(last);
  b.tick(last);
}
const layers = Object.keys(a.layers);
if (layers.length !== 6) { console.log('expected 6 layers, got ' + layers.length); process.exit(1); }
for (const name of layers) {
  const left = a.layers[name];
  const right = b.layers[name];
  if (!isFinite(left.phase) || left.phase < 0 || left.phase >= 1) { console.log('bad phase ' + name); process.exit(1); }
  if (!isFinite(left.amplitude) || left.amplitude < 0 || left.amplitude > 1) { console.log('bad amplitude ' + name); process.exit(1); }
  if (Math.abs(left.phase - right.phase) > 1e-12) { console.log('non-deterministic phase ' + name); process.exit(1); }
  if (Math.abs(left.amplitude - right.amplitude) > 1e-12) { console.log('non-deterministic amplitude ' + name); process.exit(1); }
}
const before = a.layers.coherence.phase;
a.tick(last + 1000);
const expected = (before + a.layers.coherence.freq) % 1;
if (Math.abs(a.layers.coherence.phase - expected) > 1e-12) {
  console.log('phase update does not match the oscillator formula');
  process.exit(1);
}
a.stimulate('coherence', 999);
if (a.layers.coherence.amplitude > 1) { console.log('stimulate did not clamp'); process.exit(1); }
const resonance = a.resonance();
if (!resonance.phases || Object.keys(resonance.phases).length !== 6) { console.log('resonance lost a layer'); process.exit(1); }
if (!resonance.amplitudes || Object.keys(resonance.amplitudes).length !== 6) { console.log('resonance lost an amplitude'); process.exit(1); }
for (const name of Object.keys(resonance.amplitudes)) {
  const value = resonance.amplitudes[name];
  if (!isFinite(value) || value < 0 || value > 1) { console.log('bad resonance amplitude ' + name); process.exit(1); }
}
process.exit(0);
"""


def _clamp(value):
    return max(0.0, min(1.0, value))


class EngineChainTests(unittest.TestCase):
    def test_cycle_matches_read_below_write_above(self):
        state = {
            "coherence": 0.41,
            "reflex": 0.57,
            "working": 0.63,
            "circuit": 0.48,
            "intent": 0.72,
            "narrative": 0.35,
        }
        signal = 0.31
        rate = 0.15
        expected = {}
        below = _clamp(state[engine.LAYERS[-1]])
        for index, name in enumerate(engine.LAYERS):
            own = _clamp(state[name])
            gain = 0.02 * (1.0 - index / len(engine.LAYERS))
            expected[name] = _clamp(own + rate * (below - own) + gain * signal)
            below = expected[name]
        self.assertEqual(engine.cycle(state, signal), expected)

    def test_cycle_is_deterministic_and_does_not_mutate(self):
        state = {name: 0.3 + index * 0.08 for index, name in enumerate(engine.LAYERS)}
        original = dict(state)
        first = engine.cycle(state, 0.2)
        second = engine.cycle(state, 0.2)
        self.assertEqual(first, second)
        self.assertEqual(state, original)

    def test_cycle_stays_bounded_and_finite_for_500_steps(self):
        state = {name: 0.5 for name in engine.LAYERS}
        for step in range(500):
            signal = math.sin(step / 7.0)
            state = engine.cycle(state, signal)
            for name, value in state.items():
                self.assertTrue(math.isfinite(value), name)
                self.assertGreaterEqual(value, 0.0, name)
                self.assertLessEqual(value, 1.0, name)

    def test_zero_signal_cycle_converges_instead_of_oscillating(self):
        state = {name: 0.5 for name in engine.LAYERS}
        for _ in range(200):
            state = engine.cycle(state, 0.0)
        spread = max(state.values()) - min(state.values())
        self.assertLess(spread, 0.05)

    def test_forward_and_wrap_links_are_the_only_coupling(self):
        base = {name: 0.5 for name in engine.LAYERS}
        first = engine.cycle(base, 0.2)

        # A later layer cannot reach back into a layer that already ran.
        for name in ("intent",):
            perturbed = dict(base)
            perturbed[name] = 0.99
            result = engine.cycle(perturbed, 0.2)
            for earlier in ("coherence", "reflex", "working", "circuit"):
                self.assertEqual(result[earlier], first[earlier], (name, earlier))

        # The wrap link is real: narrative feeds coherence.
        wrapped = dict(base)
        wrapped["narrative"] = 0.99
        self.assertNotEqual(engine.cycle(wrapped, 0.2)["coherence"], first["coherence"])

        # The forward link is real: coherence feeds reflex.
        forwarded = dict(base)
        forwarded["coherence"] = 0.99
        self.assertNotEqual(engine.cycle(forwarded, 0.2)["reflex"], first["reflex"])


class StateChainLinkTests(unittest.TestCase):
    def test_markov_chain_links_are_deterministic_and_consistent(self):
        first = engine.snapshot("chain-test", tick=7)
        second = engine.snapshot("chain-test", tick=7)
        self.assertEqual(first, second)
        mean = round(sum(first["layers"].values()) / len(first["layers"]), 4)
        self.assertEqual(first["coherence"], mean)
        self.assertEqual(first["persistence"]["mean_layer_amplitude"], first["coherence"])
        self.assertEqual(first["thresholds"]["energy_threshold"], engine.ENERGY_THRESHOLD)
        self.assertEqual(first["thresholds"]["voxel_limit"], engine.VOXEL_LIMIT)
        self.assertEqual(first["vitruvian_gate"], {"coherence": 0.93, "stability": 0.80})
        self.assertEqual(
            first["vitruvian_crossed"],
            engine.threshold(first["coherence"], first["stability"]),
        )
        self.assertTrue(0 <= first["persistence"]["active_layers"] <= first["persistence"]["total_layers"])
        self.assertTrue(math.isfinite(first["resonance"]["signal"]))

    def test_state_report_keeps_persistence_voxel_energy_geometry_and_vitruvian(self):
        old_home = os.environ.get("VOIDAI_HOME")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                os.environ["VOIDAI_HOME"] = tmp
                first = consciousness.detail()
                second = consciousness.detail()
        finally:
            if old_home is None:
                os.environ.pop("VOIDAI_HOME", None)
            else:
                os.environ["VOIDAI_HOME"] = old_home
        self.assertEqual(first, second)
        for marker in ("Coherence persistence", "Voxels", "energy_threshold", "Geometry", "Vitruvian"):
            self.assertIn(marker, first)


class WorkerBrainChainTests(unittest.TestCase):
    def test_worker_oscillators_are_deterministic_bounded_and_coupled(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        with tempfile.TemporaryDirectory() as tmp:
            harness = os.path.join(tmp, "brain.js")
            with open(harness, "w", encoding="utf-8") as handle:
                handle.write(NODE_HARNESS)
            result = subprocess.run(
                [node, harness, os.path.join(ROOT, "cloudflare-worker", "worker.js")],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
