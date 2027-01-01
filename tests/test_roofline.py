"""The roofline numbers are arithmetic, so they can be checked without hardware."""

import contextlib
import importlib.util
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))


def _load(name):
    path = ROOT / "scripts" / ("%s.py" % name)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


roofline = _load("roofline")


class SizeTests(unittest.TestCase):
    def test_weight_bytes_is_params_times_bits(self):
        self.assertEqual(roofline.weight_bytes(1.0, 8.0), 1_000_000_000)
        self.assertEqual(roofline.weight_bytes(0.596, 16.0), 1_192_000_000)

    def test_a_moe_reads_only_its_active_parameters(self):
        moe = roofline.bytes_per_token(3.3, 5.25)
        dense = roofline.bytes_per_token(30.5, 5.25)
        self.assertLess(moe, dense / 5)


class CeilingTests(unittest.TestCase):
    def test_the_container_measurement_is_near_the_model(self):
        # 89.6 GB/s, 0.596B at Q4_K_M, 84 per cent efficiency.
        self.assertAlmostEqual(
            roofline.decode_ceiling(89.6, 0.596, 5.25), 192.4, delta=1.0)

    def test_a_smaller_model_goes_faster_on_the_same_bandwidth(self):
        small = roofline.decode_ceiling(360.0, 0.596, 5.25)
        big = roofline.decode_ceiling(360.0, 8.2, 5.25)
        self.assertGreater(small, big)

    def test_required_bandwidth_inverts_the_ceiling(self):
        for bandwidth in (3.2, 19.2, 360.0):
            speed = roofline.decode_ceiling(bandwidth, 3.3, 5.25)
            self.assertAlmostEqual(
                roofline.required_bandwidth(speed, 3.3, 5.25), bandwidth, delta=0.001)

    def test_efficiency_scales_the_ceiling(self):
        high = roofline.decode_ceiling(19.2, 0.596, 5.25, 0.84)
        low = roofline.decode_ceiling(19.2, 0.596, 5.25, 0.60)
        self.assertAlmostEqual(high - low, high * (0.24 / 0.84), delta=0.2)


class AssessTests(unittest.TestCase):
    def test_a_fifty_dollar_board_cannot_hold_a_30b_model(self):
        result = roofline.assess("qwen3-30b-a3b", "fpga-50-class", 5.25)
        self.assertFalse(result["fits"])
        self.assertIn("does not fit", result["verdict"])
        self.assertLess(result["decode_ceiling_tok_s"], 2.0)

    def test_our_preview_stays_interactive_on_a_pi(self):
        result = roofline.assess("qwen3-0.6b", "pi5", 5.25)
        self.assertTrue(result["fits"])
        self.assertGreater(result["decode_ceiling_tok_s"], 30.0)
        self.assertEqual(result["verdict"], "usable interactively")

    def test_unknown_keys_are_rejected(self):
        with self.assertRaises(ValueError):
            roofline.assess("gpt-9", "pi5", 5.25)
        with self.assertRaises(ValueError):
            roofline.assess("qwen3-8b", "abacus", 5.25)


class ClaimAuditTests(unittest.TestCase):
    def test_the_fpga_claim_needs_thirty_plus_gigabytes_per_second(self):
        needed = roofline.required_bandwidth(18.5, 3.3, 4.0)
        self.assertGreater(needed, 30.0)
        self.assertLess(needed, 40.0)

    def test_the_cheap_board_is_not_in_the_audit_result(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = roofline.main(["--model", "qwen3-30b-a3b", "--claim-tok-s", "18.5",
                                  "--bits", "4.0", "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(buffer.getvalue())
        self.assertAlmostEqual(payload["required_bandwidth_gbs"], 36.3, delta=0.5)
        self.assertNotIn("fpga-50-class", payload["boards_that_reach_it"])
        self.assertNotIn("phone-flagship", payload["boards_that_also_hold_the_weights"])
        self.assertIn("rtx4090", payload["boards_that_also_hold_the_weights"])

    def test_claim_audit_needs_a_model(self):
        with self.assertRaises(SystemExit):
            roofline.main(["--claim-tok-s", "18.5"])


class CliTests(unittest.TestCase):
    def test_list_is_runnable(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(roofline.main(["--list"]), 0)
        text = buffer.getvalue()
        self.assertIn("qwen3-30b-a3b", text)
        self.assertIn("fpga-50-class", text)

    def test_table_reports_the_missing_memory(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(roofline.main(["--model", "qwen3-30b-a3b", "--table"]), 0)
        rows = [line for line in buffer.getvalue().splitlines() if line.startswith("fpga-50-class")]
        self.assertEqual(len(rows), 1)
        self.assertIn(" no ", rows[0])

    def test_measured_bandwidth_override_needs_capacity_too(self):
        with self.assertRaises(SystemExit):
            roofline.main(["--model", "qwen3-0.6b", "--bandwidth", "12.8"])

    def test_measured_bandwidth_override_answers_without_a_table_entry(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = roofline.main(["--model", "qwen3-0.6b", "--bandwidth", "12.8",
                                  "--capacity", "4", "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(buffer.getvalue())
        self.assertAlmostEqual(payload["decode_ceiling_tok_s"], 27.49, delta=0.5)


class ArbitrarySizeTests(unittest.TestCase):
    """--params lets any size be audited, up to the datacenter models."""

    def run_json(self, *argv):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            roofline.main(list(argv) + ["--json"])
        return json.loads(buffer.getvalue())

    def test_a_trillion_parameters_at_two_bits_needs_250_gb(self):
        result = self.run_json("--params", "1000", "--bits", "2", "--hardware", "h100-sxm")
        self.assertAlmostEqual(result["weight_bytes"] / 1e9, 250.0, delta=1.0)
        self.assertFalse(result["fits"])
        self.assertIn("does not fit", result["verdict"])

    def test_a_trillion_parameter_moe_reads_only_its_active_experts(self):
        dense = self.run_json("--params", "1000", "--bits", "4",
                              "--bandwidth", "8000", "--capacity", "1024")
        sparse = self.run_json("--params", "1000", "--active", "40", "--bits", "4",
                               "--bandwidth", "8000", "--capacity", "1024")
        self.assertAlmostEqual(dense["bytes_per_token"] / 1e9, 500.0, delta=1.0)
        self.assertAlmostEqual(sparse["bytes_per_token"] / 1e9, 20.0, delta=1.0)
        self.assertGreater(sparse["decode_ceiling_tok_s"], dense["decode_ceiling_tok_s"] * 10)

    def test_the_custom_size_is_printed_in_the_header(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            roofline.main(["--params", "1000", "--bits", "2", "--hardware", "h100-sxm"])
        self.assertIn("custom-1000B", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
