"""Compression arithmetic: percentages must add up, and the limits stay stated."""

import contextlib
import io
import unittest

from voidai import commands, compress


class QuantTableTest(unittest.TestCase):
    def test_baseline_is_one_hundred_percent(self):
        rows = {row["quant"]: row for row in compress.quant_table(8.0)}
        self.assertEqual(rows["fp16"]["pct_of_baseline"], 100.0)
        self.assertEqual(rows["fp16"]["saved_pct"], 0.0)

    def test_smaller_quant_saves_more(self):
        rows = {row["quant"]: row for row in compress.quant_table(8.0)}
        self.assertGreater(rows["q4_k_m"]["saved_pct"], rows["q8_0"]["saved_pct"])
        self.assertGreater(rows["iq3_xxs"]["saved_pct"], rows["q4_k_m"]["saved_pct"])

    def test_q4_k_m_is_about_thirty_percent(self):
        rows = {row["quant"]: row for row in compress.quant_table(8.0)}
        self.assertAlmostEqual(rows["q4_k_m"]["pct_of_baseline"], 30.3, places=1)

    def test_saved_plus_kept_is_one_hundred(self):
        for row in compress.quant_table(3.0):
            self.assertAlmostEqual(
                row["pct_of_baseline"] + row["saved_pct"], 100.0, places=1)


class LowRankTest(unittest.TestCase):
    def test_ratio_is_two_r_over_d(self):
        result = compress.low_rank(4096, 256)
        self.assertAlmostEqual(result["pct_of_original"], 12.5, places=1)

    def test_half_dim_is_the_break_even(self):
        self.assertFalse(compress.low_rank(4096, 2048)["worthwhile"])

    def test_small_rank_is_worthwhile(self):
        self.assertTrue(compress.low_rank(4096, 64)["worthwhile"])

    def test_bad_input_raises(self):
        with self.assertRaises(ValueError):
            compress.low_rank(0, 8)


class PruneTest(unittest.TestCase):
    def test_half_sparsity_halves_storage(self):
        result = compress.prune(8.0, 0.5)
        self.assertAlmostEqual(result["dense_gb"], 16.0)
        self.assertAlmostEqual(result["sparse_gb"], 8.0)

    def test_note_says_dense_kernels_do_not_speed_up(self):
        self.assertIn("dense kernels do not speed up", compress.prune(1.0, 0.5)["note"])

    def test_out_of_range_raises(self):
        with self.assertRaises(ValueError):
            compress.prune(1.0, 1.5)


class SpectralBoundaryTest(unittest.TestCase):
    def test_states_there_is_no_decompiler(self):
        self.assertIn("no compressed stream inside it to decompile", compress.SPECTRAL_NOTE)

    def test_plan_carries_the_boundary(self):
        result = compress.plan(8.0)
        self.assertIn("decompile", result["spectral"])
        self.assertIn("not predicted", result["disclosure"])


class CommandTest(unittest.TestCase):
    """The argument-less forms used to raise AttributeError instead of printing."""

    def test_compress_without_a_size_prints_usage(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(commands.run("compress", []), 2)
        self.assertIn("usage: voidai compress", out.getvalue())

    def test_compress_takes_the_plan_size_at_top_level(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(commands.run("compress", ["--params-b", "7"]), 0)
        self.assertIn("7.00B", out.getvalue())

    def test_accelerate_without_arguments_prints_the_lanes(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(commands.run("accelerate", []), 0)
        self.assertTrue(out.getvalue().strip())

    def test_accelerate_json_at_top_level(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(commands.run("accelerate", ["--json"]), 0)
        self.assertTrue(out.getvalue().lstrip().startswith(("[", "{")))


if __name__ == "__main__":
    unittest.main()
