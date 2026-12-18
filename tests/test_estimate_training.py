"""Training estimates must follow the 6ND and Chinchilla relationships."""

import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "estimate_training.py"


def load():
    spec = importlib.util.spec_from_file_location("estimate_training", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class EstimateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load()

    def test_training_flops_is_six_nd(self):
        self.assertEqual(self.module.training_flops(1e9, 1e9), 6e18)

    def test_chinchilla_ratio_is_twenty_tokens_per_parameter(self):
        self.assertEqual(self.module.chinchilla_tokens(1e9), 20e9)

    def test_more_gpus_means_fewer_wall_clock_hours(self):
        one = self.module.estimate(0.6e9, 12e9, "a100", 1)
        eight = self.module.estimate(0.6e9, 12e9, "a100", 8)
        self.assertAlmostEqual(one["gpu_hours"], eight["gpu_hours"], places=1)
        self.assertLess(eight["wall_clock_hours"], one["wall_clock_hours"])

    def test_bigger_model_costs_more(self):
        small = self.module.estimate(0.6e9, 12e9, "h100", 8)
        large = self.module.estimate(8e9, 160e9, "h100", 8)
        self.assertGreater(large["cost_usd"], small["cost_usd"])

    def test_cost_scales_with_devices_and_rate(self):
        base = self.module.cost_usd(10.0, "a100")
        self.assertAlmostEqual(base, 10.0 * self.module.PRICES["a100"])
        self.assertAlmostEqual(self.module.cost_usd(10.0, "a100", price=2.0), 20.0)

    def test_estimate_reports_every_field(self):
        row = self.module.estimate(0.6e9, 12e9, "a100", 8)
        for key in ("flops", "gpu_hours", "wall_clock_hours", "wall_clock_days", "cost_usd"):
            self.assertIn(key, row)
            self.assertGreater(row[key], 0)


if __name__ == "__main__":
    unittest.main()
