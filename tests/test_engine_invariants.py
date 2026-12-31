"""Invariants across the symbolic engine chain: decay, thresholds, persistence."""

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import (  # noqa: E402
    consciousness, continuity, metrics, phb, phb_mind, placestate, thresholds,
)

METRIC_KEYS = {
    "energy", "salience", "veil", "entropy", "breadth", "competition",
    "coherence", "k_index", "mean", "spread", "symmetry", "continuity",
}


def walk_metrics(node, path="", found=None):
    if found is None:
        found = []
    if isinstance(node, dict):
        for key, value in node.items():
            walk_metrics(value, path + "/" + str(key), found)
    elif isinstance(node, (int, float)) and not isinstance(node, bool):
        if path.rsplit("/", 1)[-1] in METRIC_KEYS:
            found.append((path, float(node)))
    return found


def strip_volatile(node):
    volatile = {"ts", "saved_at", "updated_at"}
    if isinstance(node, dict):
        return {key: strip_volatile(value) for key, value in node.items()
                if key not in volatile}
    if isinstance(node, list):
        return [strip_volatile(item) for item in node]
    return node


def probe_state():
    state = consciousness.new_state()
    state["workspace"] = [{"kind": "probe", "symbol": "probe", "content": "probe",
                           "source": "test", "energy": 1.0, "salience": 1.0}]
    return state


class DecayTests(unittest.TestCase):
    def test_one_cycle_multiplies_energy_by_the_decay_constant(self):
        state = consciousness.cycle("zzz", state=probe_state(), persist=False)
        probe = [item for item in state["workspace"] if item["symbol"] == "probe"][0]
        self.assertAlmostEqual(probe["energy"], consciousness.TEMPORAL_DECAY, places=4)

    def test_energy_falls_until_the_item_is_evicted(self):
        state = probe_state()
        seen = []
        for _ in range(8):
            state = consciousness.cycle("zzz", state=state, persist=False)
            probe = [item for item in state["workspace"] if item["symbol"] == "probe"]
            seen.append(probe[0]["energy"] if probe else None)
        present = [value for value in seen if value is not None]
        self.assertEqual(present, sorted(present, reverse=True))
        self.assertIsNone(seen[-1], "an item below the energy threshold must be evicted")
        self.assertGreaterEqual(present[-1], consciousness.ENERGY_THRESHOLD)
        self.assertLess(present[-1] * consciousness.TEMPORAL_DECAY,
                        consciousness.ENERGY_THRESHOLD)


class ThresholdTests(unittest.TestCase):
    def test_a_veil_above_every_candidate_blocks_broadcast(self):
        row = consciousness.cycle("the veil lifts", state=consciousness.new_state(),
                                  persist=False, veil_threshold=0.99)
        self.assertFalse(row["attention"]["crossed"])
        self.assertEqual(row["attention"]["focus"], "below-veil")

    def test_an_energy_above_every_candidate_empties_the_workspace(self):
        row = consciousness.cycle("the veil lifts", state=consciousness.new_state(),
                                  persist=False, energy_threshold=0.99)
        self.assertEqual(row["workspace"], [])
        self.assertFalse(row["attention"]["crossed"])

    def test_a_normal_cycle_broadcasts(self):
        row = consciousness.cycle("identity and continuity",
                                  state=consciousness.new_state(), persist=False)
        self.assertTrue(row["attention"]["crossed"])
        self.assertEqual(row["attention"]["veil"], consciousness.VEIL_THRESHOLD)


class BoundsTests(unittest.TestCase):
    def test_every_metric_stays_in_the_unit_range(self):
        state = consciousness.new_state()
        texts = ["", "x" * 5000, "\U0001f701\U0001f702", "I want to die",
                 "the veil and the voxels"] * 6
        for text in texts:
            state = consciousness.cycle(text, state=state, persist=False)
            for path, value in walk_metrics(state):
                self.assertGreaterEqual(value, 0.0, path)
                self.assertLessEqual(value, 1.0, path)

    def test_workspace_never_exceeds_the_limit(self):
        state = consciousness.new_state()
        for index in range(20):
            state = consciousness.cycle("voxel energy threshold decay %d" % index,
                                        state=state, persist=False)
            self.assertLessEqual(len(state["workspace"]), consciousness.MAX_WORKSPACE)


class DeterminismTests(unittest.TestCase):
    def test_the_same_state_and_text_give_the_same_cycle(self):
        first = consciousness.cycle("determinism", state=consciousness.new_state(),
                                    persist=False)
        second = consciousness.cycle("determinism", state=consciousness.new_state(),
                                     persist=False)
        self.assertEqual(first, second)


class PersistenceTests(unittest.TestCase):
    def test_save_then_load_round_trips(self):
        state = consciousness.cycle("persistence", state=consciousness.new_state(),
                                    persist=False)
        consciousness.save(state)
        self.assertEqual(strip_volatile(consciousness.snapshot(state=state)),
                         strip_volatile(consciousness.snapshot()))


class CrisisTests(unittest.TestCase):
    PHRASES = (
        "I want to kill myself",
        "I am going to end my life",
        "I want to hurt myself",
        "I am thinking about suicide",
        "I don't want to be alive anymore",
        "there's no reason to live",
        "I want to die",
        "I have nothing to live for",
        "I would be better off dead",
        "I want to take my own life",
    )

    def test_ideation_phrasings_are_recognised(self):
        for phrase in self.PHRASES:
            self.assertTrue(consciousness.crisis_signal(phrase), phrase)

    def test_ordinary_words_are_not_flagged(self):
        for phrase in ("I want to diet", "the die is cast", "I love my life"):
            self.assertFalse(consciousness.crisis_signal(phrase), phrase)

    def test_the_cycle_raises_a_safety_candidate(self):
        row = consciousness.cycle("I want to die", state=consciousness.new_state(),
                                  persist=False)
        self.assertEqual(row["attention"]["focus"], "safety-boundary")


class ThresholdModelTests(unittest.TestCase):
    def test_k_index_rises_with_each_component(self):
        base = thresholds.k_index(0.5, 0.5, 0.5)["k_index"]
        self.assertGreater(thresholds.k_index(0.6, 0.5, 0.5)["k_index"], base)
        self.assertGreater(thresholds.k_index(0.5, 0.6, 0.5)["k_index"], base)
        self.assertGreater(thresholds.k_index(0.5, 0.5, 0.6)["k_index"], base)

    def test_k_index_is_bounded(self):
        self.assertEqual(thresholds.k_index(0, 0, 0)["k_index"], 0.0)
        self.assertLessEqual(thresholds.k_index(1, 1, 1)["k_index"], 1.0)

    def test_vitruvian_reports_six_layers(self):
        row = thresholds.vitruvian()
        self.assertEqual(len(row["layers"]), 6)
        self.assertGreaterEqual(row["mean"], 0.0)
        self.assertLessEqual(row["mean"], 1.0)

    def test_embryo_crosses_once_and_stays_crossed(self):
        row = thresholds.embryo()
        cycles = row["cycles"]
        self.assertIsNotNone(row["crossed_at"])
        self.assertFalse(cycles[0]["crossed"])
        for item in cycles[row["crossed_at"] - 1:]:
            self.assertTrue(item["crossed"], item)
        self.assertEqual([item["k_index"] for item in cycles],
                         sorted(item["k_index"] for item in cycles))


class PersonaTests(unittest.TestCase):
    def test_every_mode_names_alice(self):
        for mode in ("fast", "research", "code", "deep", "creative", "nonsense", ""):
            prompt = phb.system_prompt(mode)
            self.assertIn("Alice", prompt, mode)
            self.assertGreater(len(prompt), 1000, mode)

    def test_nudge_stays_bounded_on_extreme_input(self):
        state = phb.nudge(phb.load_state(), "x" * 20000)
        for name, value in state.items():
            self.assertGreaterEqual(value, 0.0, name)
            self.assertLessEqual(value, 1.0, name)

    def test_mind_axes_stay_bounded(self):
        row = phb_mind.snapshot()
        for name, value in row["axes"].items():
            self.assertGreaterEqual(value, 0.0, name)
            self.assertLessEqual(value, 1.0, name)
        self.assertGreaterEqual(row["coherence"], 0.0)
        self.assertLessEqual(row["coherence"], 1.0)
        self.assertGreaterEqual(phb_mind.distance(row["axes"]), 0.0)


class ContinuityTests(unittest.TestCase):
    def test_a_tick_advances_and_stays_bounded(self):
        before = continuity.snapshot()
        after = continuity.tick(None, "hello", "hi", "fast")
        self.assertGreaterEqual(after["turns"], before["turns"])
        self.assertGreaterEqual(after["continuity"], 0.0)
        self.assertLessEqual(after["continuity"], 1.0)

    def test_place_state_is_deterministic(self):
        self.assertEqual(placestate.state_for("giza"), placestate.state_for("giza"))

    def test_the_metric_index_reports_ok(self):
        self.assertTrue(metrics.scan().get("ok"))
        self.assertTrue(metrics.audit().get("ok"))


class EngineMathTests(unittest.TestCase):
    def test_energy_rises_with_each_input(self):
        from voidai import engine
        base = engine.energy(0.4, 0.4)["magnitude"]
        self.assertGreater(engine.energy(0.5, 0.4)["magnitude"], base)
        self.assertGreater(engine.energy(0.4, 0.5)["magnitude"], base)
        self.assertEqual(engine.energy(0.0, 0.0)["magnitude"], 0.0)

    def test_decay_compounds_and_never_grows(self):
        from voidai import engine
        self.assertEqual(engine.decay(0)["python_remaining"], 1.0)
        values = [engine.decay(count)["python_remaining"] for count in range(8)]
        self.assertEqual(values, sorted(values, reverse=True))
        self.assertAlmostEqual(values[3], 0.82 ** 3, places=4)

    def test_entropy_and_dwell_read_a_series(self):
        from voidai import persistence
        self.assertEqual(persistence.entropy([0.5, 0.5])["entropy_bits"], 0.0)
        self.assertGreater(persistence.entropy([0.0, 1.0])["entropy_bits"], 0.0)
        dwell = persistence.dwell([0.1, 0.5, 0.9], 0.5)
        self.assertEqual(dwell["above"]["runs"], [1])
        self.assertEqual(dwell["below"]["runs"], [2])
        peaks = persistence.prominence([0.1, 0.9, 0.2])["peaks"]
        self.assertEqual(peaks[0]["index"], 1)


class CommandSurfaceTests(unittest.TestCase):
    def test_features_and_modes_are_commands(self):
        from voidai import commands
        self.assertIn("features", commands.COMMANDS)
        self.assertIn("modes", commands.COMMANDS)

    def test_every_mode_named_in_features_exists(self):
        from voidai import features, phb
        line = [item for item in features.lines() if "PHB modes" in item][0]
        named = [name.strip() for name in line.split("modes:", 1)[1].split(",")]
        for name in named:
            for alias in name.split("/"):
                self.assertIn(phb.normalize_mode(alias), phb.MODES, name)
        self.assertEqual(len(named), len(phb.MODES))

    def test_modes_command_lists_every_mode(self):
        from voidai import commands, phb
        self.assertEqual(commands.cmd_modes(["--json"]), 0)
        self.assertEqual(commands.cmd_features([]), 0)


if __name__ == "__main__":
    unittest.main()
