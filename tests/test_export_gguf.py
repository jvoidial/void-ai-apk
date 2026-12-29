"""The GGUF lane plans, estimates, and parses without a model or a GPU."""

import contextlib
import importlib.util
import io
import json
import struct
import sys
import tempfile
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


export = _load("export_gguf")

# Measured on Qwen3-0.6B, 596,049,920 parameters, with llama.cpp build 4ce0974.
MEASURED = {
    "Q2_K": 290306048,
    "Q4_K_M": 390753280,
    "Q8_0": 633339904,
}
PARAMS = 596049920


def _write_safetensors(path, tensors):
    header = {}
    offset = 0
    for name, (dtype, shape) in tensors.items():
        count = 1
        for dim in shape:
            count *= dim
        size = count * export.DTYPE_BYTES[dtype]
        header[name] = {"dtype": dtype, "shape": shape,
                        "data_offsets": [offset, offset + size]}
        offset += size
    blob = json.dumps(header).encode("utf-8")
    path.write_bytes(struct.pack("<Q", len(blob)) + blob + b"\0" * offset)


def _fake_model(tmp):
    model = Path(tmp) / "voidasi-gpt-0.6b"
    model.mkdir()
    (model / "config.json").write_text("{}", encoding="utf-8")
    _write_safetensors(model / "model.safetensors",
                       {"embed": ("F16", [10, 4]), "head": ("F32", [4, 2])})
    return model


class QuantTableTests(unittest.TestCase):
    def test_known_quants_are_present_and_ordered(self):
        names = export.QUANT_FORMATS
        for name in ("Q2_K", "Q4_K_M", "Q8_0", "F16", "IQ3_XXS"):
            self.assertIn(name, names)
        self.assertLess(names["Q2_K"]["bits"], names["Q4_K_M"]["bits"])
        self.assertLess(names["Q4_K_M"]["bits"], names["Q8_0"]["bits"])
        self.assertLess(names["Q8_0"]["bits"], names["BF16"]["bits"])

    def test_importance_quants_require_an_imatrix(self):
        for name, fmt in export.QUANT_FORMATS.items():
            self.assertEqual(fmt["imatrix"], name.startswith("IQ"), name)

    def test_unknown_quant_is_rejected(self):
        with self.assertRaises(ValueError):
            export.quant_format("Q9_K_SUPER")

    def test_lowercase_names_are_accepted(self):
        self.assertEqual(export.quant_format("q4_k_m")["name"], "Q4_K_M")


class EstimateTests(unittest.TestCase):
    def test_estimates_match_measured_artifacts(self):
        for quant, measured in MEASURED.items():
            estimate = export.estimate_bytes(PARAMS, quant)
            error = abs(estimate - measured) / measured
            self.assertLess(error, 0.02, "%s off by %.1f%%" % (quant, error * 100))

    def test_estimate_grows_with_precision(self):
        sizes = [export.estimate_bytes(PARAMS, q)
                 for q in ("Q2_K", "Q4_K_M", "Q8_0", "F16")]
        self.assertEqual(sizes, sorted(sizes))
        self.assertEqual(len(set(sizes)), len(sizes))


class CountParamsTests(unittest.TestCase):
    def test_counts_shards_without_loading_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = _fake_model(tmp)
            self.assertEqual(export.count_params(model), 10 * 4 + 4 * 2)

    def test_rejects_a_directory_without_shards(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit):
                export.count_params(Path(tmp))


class StepPlanTests(unittest.TestCase):
    def test_convert_runs_once_and_quantize_runs_per_quant(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = _fake_model(tmp)
            steps = export.build_steps(model, Path(tmp) / "out",
                                       ["Q4_K_M", "Q8_0"], Path("/llama.cpp"),
                                       bench=True, threads=4, strict=False)
        kinds = [step["step"] for step in steps]
        self.assertEqual(kinds.count("convert"), 1)
        self.assertEqual(kinds.count("quantize"), 2)
        self.assertEqual(kinds.count("bench"), 2)
        self.assertEqual(kinds[0], "convert")
        convert = steps[0]["command"]
        self.assertIn("convert_hf_to_gguf.py", " ".join(convert))
        self.assertIn("bf16", convert)

    def test_quantize_commands_carry_the_quant_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = _fake_model(tmp)
            steps = export.build_steps(model, Path(tmp) / "out", ["Q4_K_M"],
                                       Path("/llama.cpp"), strict=False)
        quantize = [step for step in steps if step["step"] == "quantize"][0]
        self.assertEqual(quantize["command"][-1], "Q4_K_M")
        self.assertTrue(quantize["command"][1].endswith("-bf16.gguf"))

    def test_bf16_needs_no_requantize(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = _fake_model(tmp)
            steps = export.build_steps(model, Path(tmp) / "out", ["BF16"],
                                       Path("/llama.cpp"), strict=False)
        self.assertEqual([s["step"] for s in steps], ["convert"])

    def test_importance_quant_without_imatrix_fails_loudly(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = _fake_model(tmp)
            with self.assertRaises(SystemExit):
                export.build_steps(model, Path(tmp) / "out", ["IQ3_XXS"],
                                   Path("/llama.cpp"), strict=False)

    def test_importance_quant_passes_the_imatrix_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = _fake_model(tmp)
            steps = export.build_steps(
                model, Path(tmp) / "out", ["IQ3_XXS"], Path("/llama.cpp"),
                imatrix=Path("/tmp/text.imatrix"), strict=False)
        quantize = [step for step in steps if step["step"] == "quantize"][0]
        self.assertIn("--imatrix", quantize["command"])


class ServeTests(unittest.TestCase):
    def test_serve_command_is_openai_compatible_and_configurable(self):
        command = export.serve_command(Path("/models/m.gguf"), host="0.0.0.0",
                                      port=9000, context=4096, threads=8,
                                      kv_cache="q8_0", gpu_layers=99,
                                      draft=Path("/models/draft.gguf"))
        text = " ".join(command)
        self.assertIn("llama-server", text)
        self.assertEqual(command[1:3], ["-m", "/models/m.gguf"])
        self.assertIn("4096", command)
        self.assertIn("9000", command)
        self.assertIn("--cache-type-k q8_0 --cache-type-v q8_0", text)
        self.assertIn("-ngl 99", text)
        self.assertIn("--draft-max 8", text)

    def test_kv_cache_flag_is_absent_by_default(self):
        text = " ".join(export.serve_command(Path("/models/m.gguf")))
        self.assertNotIn("--cache-type-k", text)


class ParseBenchTests(unittest.TestCase):
    def test_real_llama_bench_rows_become_readable_results(self):
        payload = json.dumps([
            {"n_prompt": 128, "n_gen": 0, "n_threads": 4, "type_k": "f16",
             "type_v": "f16", "avg_ts": 292.44, "stddev_ts": 8.40},
            {"n_prompt": 0, "n_gen": 64, "n_threads": 4, "type_k": "q8_0",
             "type_v": "q8_0", "avg_ts": 58.90, "stddev_ts": 4.72},
        ])
        rows = export.parse_bench(payload)
        self.assertEqual([row["test"] for row in rows], ["pp128", "tg64"])
        self.assertEqual(rows[1]["tokens_per_second"], 58.9)
        self.assertEqual(rows[1]["kv_cache"], "q8_0/q8_0")

    def test_non_json_output_is_an_error_not_a_zero(self):
        with self.assertRaises(ValueError):
            export.parse_bench("| model | t/s |")


class PlanModeTests(unittest.TestCase):
    def test_plan_writes_nothing_and_reports_valid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = _fake_model(tmp)
            out = Path(tmp) / "out"
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = export.main(["--model", str(model), "--out", str(out),
                                    "--quant", "Q4_K_M", "--plan", "--json"])
            self.assertEqual(code, 0)
            self.assertFalse(out.exists())
            payload = json.loads(buffer.getvalue())
            self.assertEqual(payload["params"], 48)
            self.assertEqual(payload["estimates"][0]["quant"], "Q4_K_M")
            self.assertEqual(payload["steps"][0]["step"], "convert")

    def test_plan_needs_no_binaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = _fake_model(tmp)
            with contextlib.redirect_stdout(io.StringIO()):
                code = export.main(["--model", str(model), "--out",
                                    str(Path(tmp) / "out"),
                                    "--llama-cpp", str(Path(tmp) / "missing"),
                                    "--plan"])
            self.assertEqual(code, 0)

    def test_missing_model_directory_fails(self):
        with self.assertRaises(SystemExit):
            export.main(["--model", "/no/such/model", "--plan"])

    def test_unknown_quant_exits_with_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = _fake_model(tmp)
            with self.assertRaises(SystemExit):
                export.main(["--model", str(model), "--quant", "Q9", "--plan"])


if __name__ == "__main__":
    unittest.main()
