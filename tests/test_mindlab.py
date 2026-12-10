import contextlib
import io
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import chronovisor, layers, predict, telemetry, understanding


def capture_stdout():
    stream = io.StringIO()
    return contextlib.redirect_stdout(stream), stream


class MindLabTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_home = os.environ.get("VOIDAI_HOME")
        os.environ["VOIDAI_HOME"] = self.tmp.name

    def tearDown(self):
        if self.old_home is None:
            os.environ.pop("VOIDAI_HOME", None)
        else:
            os.environ["VOIDAI_HOME"] = self.old_home
        self.tmp.cleanup()

    def test_predict_ledger(self):
        created = predict.new("Will the test pass?", confidence=0.7)
        forecast_id = created["forecast"]["id"]
        self.assertEqual(predict.list_forecasts()["count"], 1)
        resolved = predict.resolve(forecast_id, "yes")
        self.assertEqual(resolved["forecast"]["status"], "resolved")
        self.assertAlmostEqual(resolved["forecast"]["brier"], 0.09)
        score = predict.score()
        self.assertEqual(score["resolved"], 1)
        self.assertAlmostEqual(score["mean_brier"], 0.09)
        self.assertEqual(score["buckets"][0]["count"], 1)
        with self.assertRaises(predict.PredictError):
            predict.resolve("missing", "yes")
        with self.assertRaises(predict.PredictError):
            predict.new("bad confidence", confidence=2.0)

    def test_chronovisor(self):
        forecast_id = predict.new("Will the test pass?")["forecast"]["id"]
        predict.resolve(forecast_id, "no")
        timeline = chronovisor.timeline()
        self.assertEqual(timeline["count"], 2)
        self.assertIn("not actual past-viewing", timeline["disclosure"])
        scenarios = chronovisor.scenarios("Will the test pass?")
        self.assertEqual(len(scenarios["scenarios"]), 3)
        self.assertIn("what_would_have_to_be_true", scenarios["scenarios"][0])
        self.assertIn("forecasts", chronovisor.ledger())
        geometry = chronovisor.geometry("Will the test pass?")
        self.assertEqual(geometry["source"], "stored")
        self.assertEqual(geometry["geometry"]["kind"], "probability_simplex")
        self.assertEqual(geometry["geometry"]["dimensions"], 3)
        self.assertAlmostEqual(
            sum(v["probability"] for v in geometry["geometry"]["vertices"]), 1.0, places=4
        )
        self.assertGreater(geometry["geometry"]["entropy_bits"], 0.0)
        self.assertIn("not physical geometry", geometry["disclosure"])

        predict.new("Will custom branches pass?", scenarios=["alpha", "beta"])
        custom = chronovisor.scenarios("Will custom branches pass?")
        self.assertEqual([s["name"] for s in custom["scenarios"]], ["alpha", "beta"])
        custom_geo = chronovisor.geometry("Will custom branches pass?")
        self.assertEqual(custom_geo["geometry"]["dimensions"], 2)
        self.assertAlmostEqual(custom_geo["geometry"]["dominant_probability"], 0.5, places=4)
        self.assertEqual(
            sum(item["probability"] for item in custom_geo["tree"]["scenarios"]), 1.0
        )

    def test_telemetry(self):
        telemetry.record("math_eval", value=1)
        snapshot = telemetry.snapshot()
        self.assertEqual(snapshot["total"], 1)
        self.assertEqual(snapshot["counts"]["math_eval"], 1)
        self.assertIn("consciousness", snapshot)
        with self.assertRaises(telemetry.TelemetryError):
            telemetry.record("bad", message="secret")
        with self.assertRaises(telemetry.TelemetryError):
            telemetry.record("bad", value={"nested": 1})
        telemetry.reset()
        self.assertEqual(telemetry.snapshot()["total"], 0)

    def test_understanding(self):
        result = understanding.analyze("calculate force with mass 5 and acceleration 2")
        self.assertEqual(result["domain"], "physics")
        self.assertEqual(result["intent"], "calculate")
        self.assertIn("5", result["entities"])
        self.assertTrue(result["plan"])
        medical = understanding.analyze("chest pain and shortness of breath")
        self.assertEqual(medical["domain"], "medical")
        self.assertEqual(medical["intent"], "triage")
        self.assertIn("not medical advice", " ".join(medical["assumptions"]))
        forecast = understanding.analyze("predict the future of battery density")
        self.assertEqual(forecast["domain"], "prediction")
        self.assertEqual(forecast["intent"], "forecast")
        boundary = understanding.analyze("Are you super sentient?")
        self.assertEqual(boundary["domain"], "boundary")
        self.assertIn("no sentience", " ".join(boundary["assumptions"]))
        for question, domain in (
            ("What is latitude and longitude?", "geography"),
            ("What is the Pythagorean theorem?", "geometry"),
            ("Is stage magic real?", "magic"),
            ("What is a black hole?", "astronomy"),
            ("What is an atom?", "chemistry"),
        ):
            self.assertEqual(understanding.analyze(question)["domain"], domain, question)

    def test_layers(self):
        snapshot = layers.snapshot()
        self.assertEqual(set(snapshot["phb"]), {"coherence", "reflex", "working", "circuit", "intent", "narrative"})
        self.assertEqual(snapshot["tools"]["medical"], "triage_only")
        self.assertIn("not sentience", snapshot["boundary"])
        self.assertFalse(snapshot["sentience"]["claim"])

    def test_cli(self):
        from voidai.commands import cmd_chronovisor, cmd_layers, cmd_predict, cmd_telemetry, cmd_understand

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_predict(["new", "Will", "the", "test", "pass?"])
        self.assertEqual(code, 0)
        self.assertIn("[open]", stream.getvalue())

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_predict(["score"])
        self.assertEqual(code, 0)
        self.assertIn("total=1", stream.getvalue())

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_chronovisor(["timeline"])
        self.assertEqual(code, 0)
        self.assertIn("forecast_opened", stream.getvalue())

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_chronovisor(["geometry", "Will", "the", "test", "pass?"])
        self.assertEqual(code, 0)
        self.assertIn("Scenario geometry", stream.getvalue())

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_predict(["geometry", "Will", "the", "test", "pass?"])
        self.assertEqual(code, 0)
        self.assertIn("Scenario geometry", stream.getvalue())

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_telemetry([])
        self.assertEqual(code, 0)
        self.assertIn("events=", stream.getvalue())

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_layers([])
        self.assertEqual(code, 0)
        self.assertIn("PHB layers", stream.getvalue())

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_understand(["calculate", "force"])
        self.assertEqual(code, 0)
        self.assertIn("domain: physics", stream.getvalue())

    def test_sdk(self):
        from voidai.sdk import VoidAIClient

        client = VoidAIClient()
        self.assertEqual(client.math.evaluate("2+3*4"), 14.0)
        self.assertAlmostEqual(client.science.molar_mass("H2O")["molar_mass_g_mol"], 18.015)
        self.assertEqual(client.understanding.analyze("predict the future")["domain"], "prediction")
        self.assertIn("math", client.layers.snapshot()["tools"])
        self.assertEqual(client.predict.score()["total"], 0)
        self.assertEqual(client.chronovisor.timeline()["count"], 0)
        geometry = client.predict.geometry("Will the test pass?")
        self.assertEqual(geometry["geometry"]["kind"], "probability_simplex")
        self.assertEqual(geometry["source"], "template")
        self.assertEqual(client.chronovisor.geometry("Will the test pass?")["source"], "template")
        self.assertEqual(client.telemetry.snapshot()["total"], 0)


if __name__ == "__main__":
    unittest.main()
