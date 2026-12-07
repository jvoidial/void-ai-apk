"""Tests for the deterministic physics calculator."""

import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import physics


class PhysicsTests(unittest.TestCase):
    def test_force(self):
        result = physics.solve("force", mass=5, acceleration=2)
        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["result"], 10.0)
        self.assertEqual(result["unit"], "N")

    def test_alias_and_metadata(self):
        result = physics.solve("ke", mass=2, velocity=3)
        self.assertAlmostEqual(result["result"], 9.0)
        names = {item["name"] for item in physics.formulas()}
        self.assertIn("kinetic_energy", names)
        self.assertIn("force", names)
        self.assertNotIn("ke", names)

    def test_ohm_and_wave(self):
        self.assertAlmostEqual(physics.solve("ohm_voltage", current=2, resistance=5)["result"], 10.0)
        self.assertAlmostEqual(physics.solve("wave_speed", frequency=50, wavelength=2)["result"], 100.0)
        self.assertAlmostEqual(physics.solve("period", frequency=2)["result"], 0.5)

    def test_ideal_gas(self):
        result = physics.solve("ideal_gas_pressure", moles=1, temperature=273.15, volume=0.022414)
        self.assertAlmostEqual(result["result"], 101325.0, delta=50.0)

    def test_defaults(self):
        result = physics.solve("work", force=10, distance=2)
        self.assertAlmostEqual(result["result"], 20.0)
        self.assertEqual(result["inputs"]["theta"], 0.0)

    def test_errors(self):
        with self.assertRaises(physics.PhysicsError):
            physics.solve("force", mass=1)
        with self.assertRaises(physics.PhysicsError):
            physics.solve("ohm_current", voltage=1, resistance=0)
        with self.assertRaises(physics.PhysicsError):
            physics.solve("force", mass="x", acceleration=2)
        with self.assertRaises(physics.PhysicsError):
            physics.solve("nope", x=1)
        with self.assertRaises(physics.PhysicsError):
            physics.solve("velocity_squared", initial_velocity=0, acceleration=-1, displacement=1)

    def test_disclosure(self):
        result = physics.solve("force", mass=1, acceleration=1)
        self.assertIn("not a physical simulation", result["disclosure"])
        self.assertIn("not a physical simulation", physics.text())


class PhysicsCliTests(unittest.TestCase):
    def _run(self, *args):
        env = dict(os.environ)
        env["PYTHONPATH"] = os.path.join(ROOT, "python-src")
        return subprocess.run(
            [sys.executable, "-m", "voidai", *args],
            cwd=ROOT, env=env, text=True, capture_output=True,
        )

    def test_cli_solve(self):
        proc = self._run("physics", "solve", "force", "mass=5", "acceleration=2")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("force = 10.0 N", proc.stdout)

    def test_sdk_solve(self):
        from voidai.sdk import VoidAIClient
        client = VoidAIClient(base_url="http://127.0.0.1:9", api_key="test", protocol="openai")
        self.assertAlmostEqual(client.physics.solve("force", mass=5, acceleration=2)["result"], 10.0)
        self.assertAlmostEqual(client.physics.solve("ke", mass=2, velocity=3)["result"], 9.0)


if __name__ == "__main__":
    unittest.main()
