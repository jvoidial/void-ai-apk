"""Roofline planner checks. Arithmetic only; no network, no device."""

import unittest

from voidai import accelerate


class QuantisationTest(unittest.TestCase):
    def test_q4_k_m_weights(self):
        self.assertAlmostEqual(accelerate.quant_bytes(8.0, "q4_k_m") / 1e9, 4.85)

    def test_half_precision_is_double_q8(self):
        self.assertAlmostEqual(
            accelerate.quant_bytes(1.0, "fp16") / accelerate.quant_bytes(1.0, "q8_0"),
            16.0 / 8.5,
        )

    def test_unknown_quant_raises(self):
        with self.assertRaises(ValueError):
            accelerate.quant_bytes(1.0, "q9_nope")


class CeilingTest(unittest.TestCase):
    def test_decode_is_bandwidth_over_bytes(self):
        self.assertAlmostEqual(accelerate.decode_ceiling(360.0, 4.85e9), 74.23, places=1)

    def test_zero_bytes_does_not_divide(self):
        self.assertEqual(accelerate.decode_ceiling(360.0, 0.0), 0.0)

    def test_prefill_is_compute_bound(self):
        self.assertAlmostEqual(accelerate.prefill_ceiling(25.6, 8.0), 1600.0, places=1)


class StreamingTest(unittest.TestCase):
    def test_resident_model_uses_device_bandwidth(self):
        r = accelerate.roofline("voidasi-8b", "q4_k_m", "rtx3060")
        self.assertTrue(r["resident"])
        self.assertEqual(r["effective_bandwidth_gbs"], 360.0)

    def test_streamed_model_uses_host_bandwidth(self):
        r = accelerate.roofline("moe-35b-a3b", "iq3_xxs", "rtx3060")
        self.assertFalse(r["resident"])
        self.assertEqual(r["effective_bandwidth_gbs"], 51.2)

    def test_streaming_is_much_slower_than_vram(self):
        streamed = accelerate.roofline("moe-35b-a3b", "iq3_xxs", "rtx3060")
        naive = accelerate.decode_ceiling(
            360.0, accelerate.quant_bytes(3.0, "iq3_xxs"))
        self.assertLess(streamed["decode_tps"], naive / 4)

    def test_cpu_hardware_has_no_device_memory(self):
        r = accelerate.roofline("voidasi-0.6b", "q4_k_m", "ddr4-dual")
        self.assertFalse(r["resident"])
        self.assertTrue(r["streamed"])


class SpeculativeTest(unittest.TestCase):
    def test_geometric_series(self):
        self.assertAlmostEqual(accelerate.speculative_tokens(0.7, 4), 2.77, places=2)

    def test_zero_acceptance_yields_one_token(self):
        self.assertEqual(accelerate.speculative_tokens(0.0, 4), 1.0)

    def test_more_draft_tokens_help_until_saturation(self):
        small = accelerate.speculative_tokens(0.5, 2)
        large = accelerate.speculative_tokens(0.5, 8)
        self.assertGreater(large, small)
        self.assertLess(large, 1.0 / (1.0 - 0.5) + 0.01)

    def test_ceiling_multiplies(self):
        base = accelerate.decode_ceiling(360.0, 4.85e9)
        r = accelerate.roofline("voidasi-8b", "q4_k_m", "rtx3060",
                                acceptance=0.7, draft_len=4)
        self.assertAlmostEqual(r["speculative_tps"], base * 2.77, delta=1.0)


class CacheTest(unittest.TestCase):
    def test_kv_scales_with_sequence_and_batch(self):
        one = accelerate.kv_bytes(28, 8, 128, 4096)
        two = accelerate.kv_bytes(28, 8, 128, 8192)
        self.assertAlmostEqual(two, one * 2)
        self.assertAlmostEqual(accelerate.kv_bytes(28, 8, 128, 4096, batch=2), one * 2)

    def test_kv_is_positive_and_grows_total(self):
        short = accelerate.roofline("voidasi-8b", "q4_k_m", "rtx3060", seq=1024)
        long = accelerate.roofline("voidasi-8b", "q4_k_m", "rtx3060", seq=32768)
        self.assertGreater(long["kv_gb"], short["kv_gb"])
        self.assertGreater(long["total_gb"], short["total_gb"])


class FitTest(unittest.TestCase):
    def test_8b_q4_fits_a_3060(self):
        self.assertTrue(accelerate.fit("voidasi-8b", "q4_k_m", "rtx3060")["fits"])

    def test_35b_iq3_does_not_fit_a_3060(self):
        result = accelerate.fit("moe-35b-a3b", "iq3_xxs", "rtx3060")
        self.assertFalse(result["fits"])
        self.assertGreater(result["overflow_gb"], 0.0)

    def test_long_context_can_push_a_model_out(self):
        self.assertTrue(accelerate.fit("voidasi-8b", "q4_k_m", "rtx3060", seq=2048)["fits"])
        self.assertFalse(accelerate.fit("voidasi-8b", "q4_k_m", "rtx3060", seq=262144)["fits"])


class BoundaryTest(unittest.TestCase):
    def test_disclosure_on_every_result(self):
        for r in accelerate.plan():
            self.assertIn("not a benchmark", r["disclosure"])
        self.assertIn("not a benchmark", accelerate.fit(
            "voidasi-8b", "q4_k_m", "rtx3060")["disclosure"])

    def test_deterministic(self):
        self.assertEqual(
            accelerate.roofline("voidasi-8b", "q4_k_m", "rtx3060"),
            accelerate.roofline("voidasi-8b", "q4_k_m", "rtx3060"),
        )

    def test_unknown_ids_raise(self):
        with self.assertRaises(ValueError):
            accelerate.roofline("nope", "q4_k_m", "rtx3060")
        with self.assertRaises(ValueError):
            accelerate.roofline("voidasi-8b", "q4_k_m", "nope")


if __name__ == "__main__":
    unittest.main()
