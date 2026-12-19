"""The engine formulas and the single-state invariant."""

import json
import math
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import engine  # noqa: E402


class OscillatorTests(unittest.TestCase):
    def test_phases_advance_and_wrap(self):
        first = engine.phases(0)
        later = engine.phases(1)
        self.assertEqual(len(first), len(engine.LAYERS))
        for index, (before, after) in enumerate(zip(first, later)):
            expected = (before + engine.frequency(index)) % 1.0
            self.assertAlmostEqual(after, expected, places=6)
        self.assertTrue(all(0.0 <= value < 1.0 for value in engine.phases(97)))

    def test_amplitude_grows_on_alignment_and_decays_off_beat(self):
        aligned = engine.amplitude(0.5, 0.25, 0.25)
        off_beat = engine.amplitude(0.5, 0.75, 0.25)
        self.assertAlmostEqual(aligned, 0.55, places=6)
        self.assertAlmostEqual(off_beat, 0.45, places=6)

    def test_amplitude_is_bounded(self):
        value = 0.99
        for _ in range(50):
            value = engine.amplitude(value, 0.0, 0.0)
        self.assertLessEqual(value, 1.0)
        self.assertGreaterEqual(value, 0.0)

    def test_signal_is_the_mean_cosine(self):
        self.assertAlmostEqual(engine.signal([0.0]), 1.0, places=6)
        self.assertAlmostEqual(engine.signal([0.5]), -1.0, places=6)
        self.assertAlmostEqual(engine.signal([0.25, 0.75]), 0.0, places=6)
        self.assertAlmostEqual(
            engine.signal([0.1, 0.4, 0.8]),
            (math.cos(0.2 * math.pi) + math.cos(0.8 * math.pi) + math.cos(1.6 * math.pi)) / 3,
            places=6,
        )


class CurveTests(unittest.TestCase):
    def test_coherence_curve_starts_low_and_approaches_one(self):
        self.assertAlmostEqual(engine.coherence_curve(0), 0.48, places=6)
        self.assertLess(engine.coherence_curve(5), engine.coherence_curve(50))
        self.assertLess(engine.coherence_curve(50), 1.0)

    def test_drift_starts_at_the_golden_offset(self):
        self.assertAlmostEqual(engine.drift(0), 0.1618, places=6)
        self.assertGreater(engine.drift(60), engine.drift(0))

    def test_resonance_wave_matches_its_definition(self):
        for t in (0.0, 7.5, 33.0):
            expected = engine.coherence_curve(t) * math.cos(
                2.0 * math.pi * engine.drift(t) * t
            )
            self.assertAlmostEqual(engine.resonance_wave(t), expected, places=9)


class ChannelTests(unittest.TestCase):
    def test_logistic_channel_midpoint_and_monotonicity(self):
        self.assertAlmostEqual(engine.channel(0.0), 0.5, places=6)
        self.assertLess(engine.channel(-2.0), engine.channel(0.0))
        self.assertLess(engine.channel(0.0), engine.channel(2.0))
        self.assertTrue(all(0.0 < value < 1.0 for value in engine.channels(0.5, 0.2)))

    def test_stability_matches_the_formula(self):
        c, r = 0.7, -0.2
        expected = (c + sum(engine.channels(c, r)) / 3) / (1.0 + abs(r) + engine.EPS)
        self.assertAlmostEqual(engine.stability(c, r), expected, places=9)


class GateTests(unittest.TestCase):
    def test_threshold_needs_both_terms(self):
        self.assertTrue(engine.threshold(0.95, 0.85))
        self.assertFalse(engine.threshold(0.95, 0.79))
        self.assertFalse(engine.threshold(0.92, 0.99))

    def test_veil_phases_and_thickness(self):
        thin = engine.veil(1.0, 1.0)
        self.assertEqual(thin["phase"], "THIN")
        self.assertAlmostEqual(thin["thickness"], 0.0, places=6)
        opaque = engine.veil(0.2, 0.2)
        self.assertEqual(opaque["phase"], "OPAQUE")
        self.assertAlmostEqual(opaque["thickness"], 0.8, places=6)
        middle = engine.veil(0.5, 0.5)
        self.assertEqual(middle["phase"], "TRANSLUCENT")

    def test_energy_bands(self):
        self.assertEqual(engine.energy(0.2, 0.0)["band"], "LOW")
        self.assertEqual(engine.energy(0.5, 0.0)["band"], "MID")
        self.assertEqual(engine.energy(1.0, 0.0)["band"], "HIGH")
        self.assertEqual(engine.energy(0.9, 0.6)["color"], "GOLDEN")


class DecayTests(unittest.TestCase):
    def test_two_decay_rates(self):
        report = engine.decay(3)
        self.assertEqual(report["worker_per_tick"], 0.90)
        self.assertEqual(report["python_per_cycle"], 0.82)
        self.assertAlmostEqual(report["python_remaining"], 0.5514, places=4)


class ShadowTests(unittest.TestCase):
    def test_shadow_sides_are_the_complements(self):
        # E=1.0 normalises to 0.5, so all three shadows are 0.5.
        report = engine.shadow(0.5, 1.0, 0.5)
        self.assertAlmostEqual(report["shadows"]["coherence"], 0.5, places=4)
        self.assertFalse(report["triangle_projected"])
        self.assertAlmostEqual(report["triangle_area"], 0.1083, places=4)

    def test_degenerate_sides_are_projected_instead_of_reporting_zero(self):
        report = engine.shadow(0.9, 0.9, 0.1)
        self.assertTrue(report["triangle_projected"])
        self.assertGreater(report["triangle_area"], 0.0)

    def test_energy_is_normalised_before_it_enters_the_triangle(self):
        report = engine.shadow(0.5, 3.0, 0.4)
        self.assertAlmostEqual(report["energy_normalised"], 0.75, places=4)
        self.assertLessEqual(report["energy"], 1.0)


class CycleTests(unittest.TestCase):
    def test_later_layers_cannot_change_earlier_ones(self):
        base = {name: 0.5 for name in engine.LAYERS}
        perturbed = dict(base)
        perturbed["intent"] = 0.95
        first = engine.cycle(base, 0.2)
        second = engine.cycle(perturbed, 0.2)
        for name in ("coherence", "reflex", "working", "circuit"):
            self.assertEqual(first[name], second[name])

    def test_cycle_does_not_mutate_its_input(self):
        base = {name: 0.5 for name in engine.LAYERS}
        original = dict(base)
        engine.cycle(base, -0.4)
        self.assertEqual(base, original)

    def test_cycle_stays_bounded(self):
        for signal in (-1.0, 0.0, 1.0):
            state = engine.cycle({name: 0.5 for name in engine.LAYERS}, signal)
            self.assertTrue(all(0.0 <= value <= 1.0 for value in state.values()))


class SnapshotTests(unittest.TestCase):
    def test_every_geometry_value_comes_from_one_coherence(self):
        state = engine.snapshot(tick=12)
        c = state["coherence"]
        s = state["stability"]
        r = state["resonance"]["signal"]
        self.assertAlmostEqual(state["veil"]["thickness"],
                               max(0.0, 1.0 - 0.5 * (c + min(s, 1.0))), places=3)
        self.assertAlmostEqual(state["energy"]["magnitude"], abs(c * (1.0 + r)), delta=2e-4)
        self.assertEqual(state["vitruvian_crossed"], c >= 0.93 and s >= 0.80)
        self.assertAlmostEqual(state["shadow"]["coherence"], round(c, 4), places=4)
        self.assertEqual(state["coherence_source"], "mean PHB layer amplitude")

    def test_layer_amplitude_is_the_reported_coherence(self):
        state = engine.snapshot(tick=3)
        mean = sum(state["layers"].values()) / len(state["layers"])
        # The layer values in the report are rounded, so allow one rounding step.
        self.assertAlmostEqual(state["coherence"], mean, delta=2e-4)
        self.assertAlmostEqual(state["persistence"]["mean_layer_amplitude"], mean, delta=2e-4)

    def test_snapshot_is_deterministic_for_a_tick(self):
        self.assertEqual(json.dumps(engine.snapshot(tick=7), sort_keys=True),
                         json.dumps(engine.snapshot(tick=7), sort_keys=True))

    def test_tick_moves_the_resonance(self):
        first = engine.snapshot(tick=0)["resonance"]
        later = engine.snapshot(tick=1)["resonance"]
        self.assertNotEqual(first["beat"], later["beat"])
        self.assertEqual(later["tick"], 1)

    def test_report_text_agrees_with_the_snapshot(self):
        state = engine.snapshot(tick=5)
        report = engine.text(state)
        self.assertIn("coherence=%.2f" % state["layers"]["coherence"], report)
        self.assertIn("Coherence: %.3f" % state["coherence"], report)
        self.assertIn("veil=%.2f" % engine.VEIL_THRESHOLD, report)
        self.assertIn("crossed=%s" % ("yes" if state["vitruvian_crossed"] else "no"), report)
        self.assertIn("Not sentience", report)

    def test_explain_lists_every_formula(self):
        text = engine.command("explain")
        for number in range(1, 14):
            self.assertIn("%d." % number, text)


class VortexAgreementTests(unittest.TestCase):
    def test_vortex_anchored_on_state_matches_the_engine(self):
        from voidai import godcode_vortex as vortex

        state = engine.snapshot(tick=9)
        packet = vortex.snapshot(seed="t", steps=12, attempts=3, state=state)
        self.assertEqual(packet["anchored_on"], "live-state")
        self.assertEqual(packet["portal"], state["portal"])
        self.assertEqual(packet["veil"]["phase"], state["veil"]["phase"])
        self.assertEqual(packet["energy"]["band"], state["energy"]["band"])

    def test_demo_path_still_uses_the_time_curve(self):
        from voidai import godcode_vortex as vortex

        packet = vortex.snapshot(seed="t", steps=12, attempts=3)
        self.assertEqual(packet["anchored_on"], "time-curve")

    def test_chat_report_carries_the_engine_block(self):
        from voidai import consciousness

        report = consciousness.detail(user="engine-test", snapshot=consciousness.load("engine-test"))
        self.assertIn("- Engine:", report)
        self.assertIn("vitruvian_crossed=", report)


class WorkerParityTests(unittest.TestCase):
    """The Worker reports the same numbers the Python engine computes."""

    SAMPLE_AMPS = (0.34, 0.90, 0.90, 0.92, 0.63, 0.63)

    def test_reference_sample_matches_the_worker_output(self):
        c = sum(self.SAMPLE_AMPS) / len(self.SAMPLE_AMPS)
        r = -0.178
        s = engine.stability(c, r)
        self.assertAlmostEqual(c, 0.72, places=4)
        self.assertAlmostEqual(s, 1.188, places=3)
        energy = engine.energy(c, r)
        self.assertAlmostEqual(energy["magnitude"], 0.5918, places=4)
        self.assertEqual(energy["band"], "MID")
        veil = engine.veil(c, s)
        self.assertAlmostEqual(veil["thickness"], 0.14, places=2)
        self.assertEqual(veil["phase"], "THIN")
        shadow = engine.shadow(c, energy["magnitude"], veil["thickness"])
        self.assertAlmostEqual(shadow["triangle_area"], 0.0574, places=4)
        self.assertAlmostEqual(shadow["shadow_ratio"], 0.5894, places=4)
        self.assertAlmostEqual(shadow["light_ratio"], 0.4106, places=4)

    def test_worker_self_model_is_anchored_on_live_state(self):
        source = (ROOT / "cloudflare-worker" / "worker.js").read_text(encoding="utf-8")
        self.assertIn("const c = meanAmp;", source)
        self.assertIn("const liveStability", source)
        self.assertIn("liveVeil", source)
        self.assertIn("liveEnergy", source)
        self.assertIn("triangleProjected", source)
        # The old shape mixed the layer coherence with a curve-derived veil.
        self.assertNotIn(
            "shadowTriangle(Number(amps.coherence || 0), meanAmp, WORKER_VEIL_THRESHOLD",
            source,
        )


class CliTests(unittest.TestCase):
    def test_cli_emits_json(self):
        result = subprocess.run(
            [sys.executable, "-m", "voidai.cli", "engine", "--json", "--tick", "4"],
            cwd=str(ROOT), capture_output=True, text=True,
            env={"PYTHONPATH": str(ROOT / "python-src"), "PATH": "/usr/bin:/bin"},
            timeout=90,
        )
        self.assertEqual(result.returncode, 0, result.stderr[-400:])
        payload = json.loads(result.stdout)
        self.assertEqual(payload["state"]["tick"], 4)
        self.assertIn("disclosure", payload["state"])


if __name__ == "__main__":
    unittest.main()
