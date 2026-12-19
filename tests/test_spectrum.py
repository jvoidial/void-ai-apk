"""State to wavelength, the spectrum strip, and recurrence detection."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import consciousness, engine, spectrum  # noqa: E402

USER = "spectrum-test"


def advance(cycle=30):
    state = consciousness.load(USER)
    state["cycle"] = cycle
    consciousness.save(state, USER)


class WavelengthTests(unittest.TestCase):
    def test_wavelength_is_bounded_and_deterministic(self):
        state = engine.snapshot(USER, tick=5)
        first = spectrum.wavelength(state)
        self.assertEqual(first, spectrum.wavelength(engine.snapshot(USER, tick=5)))
        self.assertGreaterEqual(first, spectrum.WAVELENGTH_MIN)
        self.assertLessEqual(first, spectrum.WAVELENGTH_MAX)

    def test_colour_anchors(self):
        violet = spectrum.colour(450)
        green = spectrum.colour(530)
        red = spectrum.colour(650)
        self.assertEqual(len(violet), 7)
        r, g, b = (int(violet[index:index + 2], 16) for index in (1, 3, 5))
        self.assertGreater(b, r)
        r, g, b = (int(green[index:index + 2], 16) for index in (1, 3, 5))
        self.assertGreater(g, r)
        self.assertGreater(g, b)
        self.assertEqual(red, "#ff0000")

    def test_colour_is_clamped(self):
        self.assertEqual(spectrum.colour(-50), spectrum.colour(spectrum.WAVELENGTH_MIN))
        self.assertEqual(spectrum.colour(900), spectrum.colour(spectrum.WAVELENGTH_MAX))


class VectorTests(unittest.TestCase):
    def test_vector_keeps_distinct_states_distinct(self):
        advance()
        vectors = {
            tuple(round(value, 6) for value in spectrum.vector(engine.snapshot(USER, tick=tick)))
            for tick in range(0, 24)
        }
        self.assertGreaterEqual(len(vectors), 20)

    def test_vector_is_bounded(self):
        advance()
        for tick in range(0, 12):
            for value in spectrum.vector(engine.snapshot(USER, tick=tick)):
                self.assertGreaterEqual(value, 0.0)
                self.assertLessEqual(value, 1.0)


class StripTests(unittest.TestCase):
    def setUp(self):
        advance()

    def test_strip_is_ordered_and_matches_its_colours(self):
        data = spectrum.strip(USER, span=6)
        ticks = [frame["tick"] for frame in data["frames"]]
        self.assertEqual(ticks, sorted(ticks))
        self.assertEqual(len(ticks), 6)
        for frame in data["frames"]:
            self.assertEqual(frame["colour"], spectrum.colour(frame["nm"]))

    def test_svg_is_declarative_and_bounded(self):
        data = spectrum.strip(USER, span=12)
        svg = spectrum.render_svg(data)
        self.assertNotIn("<script", svg.lower())
        self.assertEqual(svg.count("<rect"), len(data["frames"]))
        self.assertLess(len(svg), 20000)


class RecurrenceTests(unittest.TestCase):
    def setUp(self):
        advance()

    def test_recurrence_is_deterministic_and_bounded(self):
        first = spectrum.recurrence(USER, span=40, tolerance=0.01)
        second = spectrum.recurrence(USER, span=40, tolerance=0.01)
        self.assertEqual(first["matches"], second["matches"])
        self.assertLessEqual(len(first["pairs"]), spectrum.MAX_PAIRS)
        distances = [pair["distance"] for pair in first["pairs"]]
        self.assertEqual(distances, sorted(distances))

    def test_exact_matches_are_explained_as_zero_crossings(self):
        data = spectrum.recurrence(USER, span=40, tolerance=0.01)
        exact = [pair for pair in data["pairs"] if pair["distance"] == 0.0]
        self.assertTrue(exact)
        text = spectrum.recurrence_text(data)
        self.assertIn("zero-crossings", text)

    def test_stationary_window_is_reported(self):
        state = consciousness.load(USER)
        state["cycle"] = 3
        consciousness.save(state, USER)
        data = spectrum.recurrence(USER, span=4, tolerance=0.5)
        self.assertTrue(data["stationary"])
        self.assertIn("nearly stationary", spectrum.recurrence_text(data))

    def test_period_finds_a_synthetic_cycle(self):
        vectors = {tick: (0.0, 0.0, 0.0, float(tick % 3) / 3.0) for tick in range(0, 12)}
        self.assertEqual(spectrum.period(vectors, tolerance=1e-6), 3)


class SpectrumCliTests(unittest.TestCase):
    def test_cli_recurrence_json(self):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "python-src")
        result = subprocess.run(
            [sys.executable, "-m", "voidai", "spectrum", "recur", "12", "--json", "-u", USER],
            cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["ok"])
        self.assertIn("period", payload)


if __name__ == "__main__":
    unittest.main()
