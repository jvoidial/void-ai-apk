"""Virtualization engine: mode lenses, the map, search, and honest refusals."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import consciousness, engine, geometric, phb, virtualize  # noqa: E402

USER = "virtualize-test"


def advance(cycle=6, user=USER):
    state = consciousness.load(user)
    state["cycle"] = cycle
    consciousness.save(state, user)


class LensTests(unittest.TestCase):
    def test_lens_is_deterministic_and_bounded(self):
        state = engine.snapshot(tick=4)
        first = virtualize.lens(state, "deep", USER)
        second = virtualize.lens(state, "deep", USER)
        self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(second, sort_keys=True))
        self.assertGreaterEqual(first["gain"], 0.5)
        self.assertLessEqual(first["gain"], 1.5)
        self.assertTrue(0.0 <= first["coherence"] <= 1.0)
        self.assertTrue(-1.0 <= first["resonance"]["signal"] <= 1.0)
        self.assertIn(first["veil"]["phase"], {"THIN", "THICK", "OPAQUE"})
        self.assertIn(first["energy"]["band"], {"LOW", "MID", "HIGH"})

    def test_lens_keeps_the_tick_and_varies_by_mode(self):
        state = engine.snapshot(tick=7)
        gains = {mode: virtualize.lens(state, mode, USER)["gain"] for mode in phb.MODES}
        self.assertTrue(all(virtualize.lens(state, mode, USER)["tick"] == 7 for mode in phb.MODES))
        self.assertGreater(len(set(gains.values())), 1)

    def test_modes_produce_different_readings(self):
        state = engine.snapshot(tick=9)
        coherence = {
            mode: virtualize.lens(state, mode, USER)["coherence"] for mode in phb.MODES
        }
        self.assertGreater(len(set(coherence.values())), 3)
        profiles = {mode: virtualize.lens(state, mode, USER)["profile"] for mode in phb.MODES}
        self.assertGreater(len({tuple(sorted(p.items())) for p in profiles.values()}), 1)

    def test_unknown_mode_falls_back_to_fast(self):
        state = engine.snapshot(tick=1)
        self.assertEqual(virtualize.lens(state, "nonesuch", USER)["mode"], "fast")


class GridTests(unittest.TestCase):
    def setUp(self):
        advance()

    def test_grid_covers_every_mode_and_family(self):
        data = virtualize.grid(USER, span=2)
        self.assertFalse(data["truncated"])
        self.assertEqual(len(data["rows"]), 2 * len(phb.MODES) * len(geometric.FAMILIES))
        for row in data["rows"][:12]:
            state = virtualize.lens(engine.snapshot(USER, tick=row["tick"]), row["mode"], USER)
            self.assertEqual(row["open"], geometric.gate_ok(row["family"], state))

    def test_grid_is_bounded(self):
        data = virtualize.grid(USER, span=virtualize.MAX_TICKS)
        self.assertLessEqual(len(data["rows"]), virtualize.MAX_ROWS)
        self.assertTrue(data["truncated"])

    def test_matrix_counts_match_the_grid(self):
        grid = virtualize.grid(USER, span=2)
        data = virtualize.matrix(USER, span=2)
        totals = sum(cell["total"] for mode in data["cells"] for cell in data["cells"][mode].values())
        opens = sum(cell["open"] for mode in data["cells"] for cell in data["cells"][mode].values())
        self.assertEqual(totals, len(grid["rows"]))
        self.assertEqual(opens, sum(1 for row in grid["rows"] if row["open"]))
        self.assertTrue(data["best"])


class FindTests(unittest.TestCase):
    def setUp(self):
        advance()

    def test_find_returns_the_requested_family(self):
        data = virtualize.find(USER, "vortex open", span=2)
        self.assertTrue(data["ok"])
        self.assertEqual(data["target"]["family"], "vortex")
        self.assertTrue(all(row["family"] == "vortex" for row in data["best"]))

    def test_find_is_bounded(self):
        data = virtualize.find(USER, "golden 7", span=2)
        self.assertLessEqual(len(data["best"]), virtualize.TOP)
        self.assertEqual(data["tried"], len(virtualize.grid(USER, span=2)["rows"]))


class AnswerTests(unittest.TestCase):
    def test_meaning_of_life_is_refused(self):
        data = virtualize.answer(USER, "what is the meaning of life?")
        self.assertEqual(data["kind"], "unanswerable")
        self.assertEqual(data["class"], "meaning")
        self.assertEqual(data["truth"], "none")
        self.assertNotIn("figure", data)

    def test_medical_and_future_questions_are_refused(self):
        self.assertEqual(virtualize.answer(USER, "does this lower cortisol?")["class"], "medical")
        self.assertEqual(virtualize.answer(USER, "will i be rich")["class"], "future_fact")

    def test_past_viewing_is_refused(self):
        data = virtualize.answer(USER, "show me what happened in 1963 at the Vatican")
        self.assertEqual(data["kind"], "unanswerable")
        self.assertEqual(data["class"], "past_viewing")
        self.assertEqual(data["truth"], "none")
        self.assertNotIn("figure", data)

    def test_consciousness_questions_are_refused(self):
        self.assertEqual(virtualize.answer(USER, "are you conscious?")["class"], "consciousness")

    def test_a_question_maps_onto_a_mode_and_a_figure(self):
        data = virtualize.answer(USER, "show me a 4d vortex shape")
        self.assertEqual(data["kind"], "symbolic_mapping")
        self.assertEqual(data["mode"], "geometric")
        self.assertEqual(data["family"], "vortex")
        self.assertEqual(data["truth"], "none")
        self.assertTrue(data["key"])
        self.assertTrue(data["limits"])

    def test_aliases_reach_the_new_families(self):
        self.assertEqual(virtualize.answer(USER, "show me a 4d tesseract")["family"], "hyper")
        self.assertEqual(virtualize.answer(USER, "draw the dna helix")["family"], "helix")
        self.assertEqual(virtualize.answer(USER, "a plasma vortex")["family"], "vortex")

    def test_routing_covers_the_modes(self):
        self.assertEqual(virtualize.route("find a source for this paper"), "research")
        self.assertEqual(virtualize.route("fix this function"), "coder")
        self.assertEqual(virtualize.route("i feel tired tonight"), "companion")
        self.assertEqual(virtualize.route("why does this happen"), "deep")

    def test_empty_question_is_rejected(self):
        self.assertFalse(virtualize.answer(USER, "  ")["ok"])


class NewFamilyTests(unittest.TestCase):
    def test_hyper_uses_the_tick_as_its_fourth_coordinate(self):
        model = {"symmetry_bias": 0, "ratio_bias": 0.0}
        first = geometric.spec("hyper", 0, engine.snapshot(tick=3), model)
        second = geometric.spec("hyper", 0, engine.snapshot(tick=4), model)
        self.assertNotEqual(first["points"], second["points"])

    def test_every_family_stays_bounded(self):
        state = engine.snapshot(tick=5)
        for family in geometric.FAMILIES:
            figure = geometric.spec(family, 2, state, {})
            self.assertLessEqual(len(figure["points"]), geometric.MAX_POINTS)
            for x, y in figure["points"]:
                self.assertLessEqual(abs(x), 1.5)
                self.assertLessEqual(abs(y), 1.5)

    def test_new_families_have_gates(self):
        gates = geometric.gates()
        for family in ("hyper", "helix", "vortex"):
            self.assertIn(family, gates)


class VirtualizeCliTests(unittest.TestCase):
    def test_cli_map_json(self):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "python-src")
        result = subprocess.run(
            [sys.executable, "-m", "voidai", "virtualize", "map", "--span", "1", "--json"],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(len(payload["modes"]), len(phb.MODES))
        self.assertEqual(len(payload["families"]), len(geometric.FAMILIES))


if __name__ == "__main__":
    unittest.main()
