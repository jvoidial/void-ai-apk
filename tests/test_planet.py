"""The voxel shell model, reference modes, and veil threshold keys."""

import json
import math
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import consciousness, engine, planet  # noqa: E402

USER = "planet-test"


def at_cycle(cycle):
    state = consciousness.load(USER)
    state["cycle"] = cycle
    consciousness.save(state, USER)


class VoxelTests(unittest.TestCase):
    def test_counts_sum_to_the_total(self):
        data = planet.voxels(8)
        self.assertEqual(sum(data["counts"].values()), data["total"])
        self.assertEqual(len(data["cells"]), data["total"])

    def test_every_voxel_sits_in_its_labelled_shell(self):
        data = planet.voxels(10)
        span = 1.05
        step = 2.0 * span / data["resolution"]
        for ix, iy, iz, index in data["cells"]:
            coords = [-span + (value + 0.5) * step for value in (ix, iy, iz)]
            radius = math.sqrt(sum(value * value for value in coords))
            self.assertLessEqual(radius, planet.LAYERS[index]["outer"] + 1e-9)
            if index:
                self.assertGreater(radius, planet.LAYERS[index - 1]["outer"])

    def test_resolution_is_capped_and_deterministic(self):
        huge = planet.voxels(99)
        self.assertEqual(huge["resolution"], planet.MAX_RESOLUTION)
        self.assertEqual(planet.voxels(8)["cells"], planet.voxels(8)["cells"])

    def test_slice_is_square_and_uses_layer_letters(self):
        data = planet.voxels(8)
        rows = planet.slice_ascii(data, "xz").splitlines()
        self.assertEqual(len(rows), data["resolution"])
        self.assertTrue(all(len(row) == data["resolution"] for row in rows))
        letters = set("".join(rows)) - {" "}
        self.assertTrue(letters <= {layer["char"] for layer in planet.LAYERS})


class ShellTests(unittest.TestCase):
    def test_fractions_sum_to_one(self):
        data = planet.shells()
        total = sum(row["fraction"] for row in data["shells"])
        self.assertAlmostEqual(total, 1.0, places=3)

    def test_fractions_match_the_real_earth(self):
        rows = {row["name"]: row["fraction"] for row in planet.shells()["shells"]}
        core = rows["inner_core"] + rows["outer_core"]
        mantle = rows["lower_mantle"] + rows["upper_mantle"]
        self.assertGreater(core, 0.12)
        self.assertLess(core, 0.18)
        self.assertGreater(mantle, 0.72)
        self.assertLess(mantle, 0.85)
        self.assertLess(rows["crust"], 0.03)


class ResonanceTests(unittest.TestCase):
    def test_one_mode_per_layer(self):
        data = planet.resonance_states(engine.snapshot(USER, tick=3))
        self.assertEqual(len(data["modes"]), len(planet.LAYERS))
        for row in data["modes"]:
            self.assertTrue(row["reference"])
            self.assertIn(row["band"], ("quiet", "steady", "active"))
            self.assertGreaterEqual(row["drive"], 0.0)
            self.assertLessEqual(row["drive"], 1.0)

    def test_modes_are_deterministic(self):
        first = planet.resonance_states(engine.snapshot(USER, tick=5))
        second = planet.resonance_states(engine.snapshot(USER, tick=5))
        self.assertEqual(first["modes"], second["modes"])


class VeilKeyTests(unittest.TestCase):
    def setUp(self):
        at_cycle(10)

    def test_thresholds_are_the_formula_boundaries(self):
        data = planet.veil_thresholds()
        self.assertEqual(data["thin_below"], 0.3)
        self.assertEqual(data["opaque_above"], 0.7)

    def test_crossings_produce_stable_keys(self):
        first = planet.veil_crossings(USER, span=12)
        second = planet.veil_crossings(USER, span=12)
        self.assertGreaterEqual(len(first["crossings"]), 1)
        self.assertEqual(
            [entry["key"] for entry in first["crossings"]],
            [entry["key"] for entry in second["crossings"]],
        )
        for entry in first["crossings"]:
            self.assertTrue(re.fullmatch(r"[0-9a-f]{12}", entry["key"]))
            self.assertNotEqual(entry["from"], entry["to"])

    def test_unlock_rebuilds_the_state_and_a_figure(self):
        crossings = planet.veil_crossings(USER, span=12)["crossings"]
        entry = crossings[0]
        data = planet.unlock(USER, entry["key"])
        self.assertTrue(data["ok"])
        self.assertEqual(data["tick"], entry["tick"])
        self.assertEqual(data["family"], planet.VEIL_FAMILY[entry["to"]])
        self.assertTrue(re.fullmatch(r"[0-9a-f]{12}", data["figure_key"]))
        self.assertIsInstance(data["open"], bool)
        self.assertEqual(data["state"]["veil"], entry["to"])

    def test_unknown_key_is_rejected(self):
        data = planet.unlock(USER, "000000000000")
        self.assertFalse(data["ok"])
        self.assertIn("unknown key", data["error"])


class PlanetCliTests(unittest.TestCase):
    def test_cli_layers_json(self):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "python-src")
        result = subprocess.run(
            [sys.executable, "-m", "voidai", "planet", "layers", "--json"],
            cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(len(payload["shells"]), len(planet.LAYERS))

    def test_cli_unknown_key_exits_nonzero(self):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "python-src")
        result = subprocess.run(
            [sys.executable, "-m", "voidai", "planet", "unlock", "ffffffffffff", "-u", USER],
            cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
