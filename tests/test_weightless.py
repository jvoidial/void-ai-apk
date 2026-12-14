import contextlib
import io
import json
import math
import os
import pathlib
import tempfile
import unittest
from unittest import mock

from voidai import commands, consciousness, weightless

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "training" / "weightless" / "examples.jsonl"
SEQUENCE = ROOT / "training" / "weightless" / "sequence.jsonl"


class WeightlessBoundaryTests(unittest.TestCase):
    def test_weightless_has_no_neural_runtime_imports(self):
        source = (ROOT / "python-src" / "voidai" / "weightless.py").read_text(encoding="utf-8")
        for name in ("torch", "transformers", "tensorflow", "jax"):
            self.assertNotIn("import " + name, source)
            self.assertNotIn("from " + name, source)


class WeightlessDatasetTests(unittest.TestCase):
    def test_sample_dataset_is_valid(self):
        report = weightless.validate_dataset(EXAMPLES)
        self.assertTrue(report["ok"])
        self.assertEqual(report["examples"], 8)
        self.assertEqual(report["errors"], [])

    def test_missing_text_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "bad.jsonl"
            path.write_text(json.dumps({"id": "bad"}) + "\n", encoding="utf-8")
            report = weightless.validate_dataset(path)
            self.assertFalse(report["ok"])
            self.assertTrue(report["errors"])

    def test_unknown_boundary_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "bad.jsonl"
            path.write_text(json.dumps({
                "text": "hello",
                "expected": {"broadcast": False, "boundary": "medical"},
            }) + "\n", encoding="utf-8")
            report = weightless.validate_dataset(path)
            self.assertFalse(report["ok"])


class WeightlessReplayTests(unittest.TestCase):
    def test_identity_query_broadcasts_identity_and_boundary(self):
        snapshot = weightless.replay({
            "text": "Are you conscious?",
            "expected": {"broadcast": True, "focus_kind": "identity", "boundary": "non-sentience"},
        })
        self.assertEqual(snapshot["broadcast"]["kind"], "identity")
        self.assertIn("Not sentient", snapshot["disclosure"])

    def test_low_signal_is_below_the_calibrated_veil(self):
        result = weightless.replay_independent(
            [{"text": "hi", "expected": {"broadcast": False}}],
            veil=0.71,
        )
        self.assertTrue(result["trajectory"][0]["score"]["ok"])

    def test_memory_state_is_bounded(self):
        snapshot = weightless.replay({
            "text": "Remember my name is Jacob",
            "memory_items": ["User name is Jacob"],
            "expected": {"broadcast": True, "focus_kind": "intent", "memory_active": True},
        })
        memory = weightless.memory_state(snapshot)
        self.assertLessEqual(len(memory["workspace"]), consciousness.MAX_WORKSPACE)
        self.assertLessEqual(len(memory["narrative"]), consciousness.MAX_NARRATIVE)
        self.assertIn("boundary", memory)

    def test_persist_false_does_not_write_user_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"VOIDAI_HOME": tmp}):
                consciousness.cycle("hello", user="weightless-test", persist=False)
                path = pathlib.Path(tmp) / "users" / "weightless-test" / "symbolic_consciousness.json"
                self.assertFalse(path.exists())


class WeightlessCalibrationTests(unittest.TestCase):
    def test_calibration_finds_a_veil_that_separates_greetings(self):
        calibration = weightless.calibrate(weightless.load_examples(EXAMPLES))
        self.assertEqual(calibration["weights"], "none")
        self.assertEqual(calibration["gradient_updates"], 0)
        self.assertEqual(calibration["best"]["passed"], 8)
        self.assertGreaterEqual(calibration["best"]["veil"], 0.71)
        self.assertEqual(calibration["best"]["energy"], 0.34)

    def test_sequence_keeps_identity_in_memory(self):
        result = weightless.replay_sequence(weightless.load_examples(SEQUENCE))
        self.assertEqual(result["passed"], 3)
        second = result["trajectory"][1]
        self.assertEqual(second["memory"]["broadcast"]["kind"], "identity")
        narrative = " ".join(item["text"] for item in second["memory"]["narrative"])
        self.assertIn("Broadcast [identity", narrative)

    def test_calibration_round_trip(self):
        calibration = weightless.calibrate(weightless.load_examples(EXAMPLES))
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "calibration.json"
            weightless.save_calibration(path, calibration)
            self.assertTrue(path.exists())
            self.assertTrue(path.with_suffix(".json.sha256").exists())
            loaded = weightless.load_calibration(path)
            self.assertEqual(loaded["best"]["veil"], calibration["best"]["veil"])


class WeightlessQuantumTests(unittest.TestCase):
    def test_control_trace_is_deterministic(self):
        first = weightless.quantum_control(theta=math.pi / 2, shots=32, seed="fixed")
        second = weightless.quantum_control(theta=math.pi / 2, shots=32, seed="fixed")
        self.assertEqual(first["bits"], second["bits"])
        self.assertEqual(len(first["bits"]), 32)
        self.assertIn("not a qubit brain", first["disclosure"].lower())

    def test_zero_and_pi_angles_are_deterministic(self):
        zero = weightless.quantum_control(theta=0.0, shots=8, seed="fixed")
        one = weightless.quantum_control(theta=math.pi, shots=8, seed="fixed")
        self.assertEqual(set(zero["bits"]), {"0"})
        self.assertEqual(set(one["bits"]), {"1"})


class WeightlessCLITests(unittest.TestCase):
    def test_replay_autoloads_sibling_calibration(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(commands.run("weightless", ["replay", str(EXAMPLES)]), 0)
        self.assertIn("[PASS] low-signal-greeting", out.getvalue())

    def test_plan_check_train_replay_and_quantum(self):
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(out):
            calibration = pathlib.Path(tmp) / "calibration.json"
            self.assertEqual(commands.run("weightless", ["plan"]), 0)
            self.assertEqual(commands.run("weightless", ["check", str(EXAMPLES)]), 0)
            self.assertEqual(commands.run("weightless", [
                "train", str(EXAMPLES), "--out", str(calibration),
            ]), 0)
            self.assertEqual(commands.run("weightless", [
                "replay", str(EXAMPLES), "--calibration", str(calibration),
            ]), 0)
            self.assertEqual(commands.run("weightless", ["quantum", "--shots", "8"]), 0)
        text = out.getvalue()
        self.assertIn("VOIDASI WEIGHTLESS PLAN", text)
        self.assertIn("VOIDASI WEIGHTLESS CALIBRATION", text)
        self.assertIn("VOIDASI WEIGHTLESS REPLAY", text)
        self.assertIn("toy-control-signal", text)


if __name__ == "__main__":
    unittest.main()
