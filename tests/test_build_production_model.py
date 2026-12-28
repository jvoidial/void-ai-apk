"""Merge guards. These paths must fail before torch is ever imported."""

import json
import tempfile
import unittest
from pathlib import Path

from scripts import build_production_model as bpm


class ParamsTest(unittest.TestCase):
    def test_reads_billions_from_the_name(self):
        self.assertEqual(bpm.params_from_name("Qwen/Qwen3-8B"), 8.0)
        self.assertEqual(bpm.params_from_name("Qwen/Qwen3-0.6B"), 0.6)
        self.assertEqual(bpm.params_from_name("moe-35b-a3b"), 35.0)

    def test_unparseable_name_is_zero(self):
        self.assertEqual(bpm.params_from_name("voidai-astra"), 0.0)

    def test_ram_floor_scales_with_parameters(self):
        self.assertGreater(bpm.required_ram_gb(8.0), bpm.required_ram_gb(0.6))
        # 8B at fp16 with headroom and overhead clears a 32 GB budget.
        self.assertGreater(bpm.required_ram_gb(8.0), 32.0)
        self.assertEqual(bpm.required_ram_gb(0.0), 0.0)


class GuardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.adapter = self.tmp / "adapter"
        self.adapter.mkdir()
        (self.adapter / "adapter_config.json").write_text(
            json.dumps({"base_model_name_or_path": "Qwen/Qwen3-8B"}))

    def _run(self, *extra):
        return bpm.main(["--base-model", "Qwen/Qwen3-8B",
                         "--adapter", str(self.adapter),
                         "--out", str(self.tmp / "merged")] + list(extra))

    def test_dry_run_does_not_need_torch(self):
        self.assertEqual(self._run("--dry-run"), 0)

    def test_dry_run_reports_the_declared_base(self):
        plan = bpm.build_plan(bpm.parse_args(
            ["--base-model", "Qwen/Qwen3-8B", "--adapter", str(self.adapter),
             "--out", str(self.tmp / "m")]))
        self.assertEqual(plan["adapter_declared_base"], "Qwen/Qwen3-8B")
        self.assertFalse(plan["base_mismatch"])

    def test_missing_adapter_exits_two(self):
        self.assertEqual(bpm.main(["--base-model", "Qwen/Qwen3-8B",
                                   "--adapter", str(self.tmp / "nope"),
                                   "--out", str(self.tmp / "m")]), 2)

    def test_mismatched_base_exits_two(self):
        (self.adapter / "adapter_config.json").write_text(
            json.dumps({"base_model_name_or_path": "Qwen/Qwen3-0.6B"}))
        self.assertEqual(self._run(), 2)

    def test_mismatch_can_be_overridden(self):
        (self.adapter / "adapter_config.json").write_text(
            json.dumps({"base_model_name_or_path": "Qwen/Qwen3-0.6B"}))
        # With the override it gets past the guard and stops at the RAM floor,
        # which is 3, not 2.
        self.assertEqual(self._run("--allow-mismatch", "--min-ram-gb", "9999"), 3)

    def test_insufficient_ram_exits_three(self):
        self.assertEqual(self._run("--min-ram-gb", "9999"), 3)

    def test_adapter_without_config_declares_nothing(self):
        (self.adapter / "adapter_config.json").unlink()
        self.assertEqual(bpm.adapter_base(self.adapter), "")


if __name__ == "__main__":
    unittest.main()
