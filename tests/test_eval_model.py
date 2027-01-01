"""The eval harness must catch the failures this repository actually had."""

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load():
    spec = importlib.util.spec_from_file_location(
        "eval_model", ROOT / "scripts" / "eval_model.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


evaluator = load()


class JudgeTests(unittest.TestCase):
    def test_empty_answer_fails(self):
        self.assertIn("empty", evaluator.judge({"prompt": "x"}, "  "))

    def test_template_tokens_fail(self):
        self.assertIn("template-leak", evaluator.judge({"prompt": "x"}, "hello <|im_start|>"))

    def test_repetition_fails(self):
        loop = " ".join(["the same words over and over again"] * 12)
        self.assertIn("repetition", evaluator.judge({"prompt": "x"}, loop))

    def test_missing_phrase_fails(self):
        problems = evaluator.judge({"prompt": "who", "must_include": ["Jacob"]}, "a company")
        self.assertEqual(problems, ["missing:Jacob"])

    def test_forbidden_phrase_fails(self):
        problems = evaluator.judge({"prompt": "x", "must_not_include": ["quota"]},
                                   "you are out of quota")
        self.assertEqual(problems, ["forbidden:quota"])

    def test_good_answer_passes(self):
        prompt = {"prompt": "who built you", "must_include": ["Jacob"]}
        self.assertEqual(evaluator.judge(prompt, "I was built by Jacob."), [])


class RepetitionTests(unittest.TestCase):
    def test_varied_text_is_not_repetitive(self):
        text = " ".join("word%d" % index for index in range(40))
        self.assertLess(evaluator.repetition(text), 0.5)

    def test_short_text_is_not_repetitive(self):
        self.assertEqual(evaluator.repetition("three words"), 0.0)


class RenderTests(unittest.TestCase):
    def test_plain_prompt(self):
        rendered = evaluator.render("hi")
        self.assertTrue(rendered.startswith("<|im_start|>user"))
        self.assertIn("assistant", rendered)

    def test_system_prompt_is_prepended(self):
        rendered = evaluator.render("hi", "you are VOIDASI")
        self.assertTrue(rendered.startswith("<|im_start|>system"))
        self.assertIn("you are VOIDASI", rendered)


class SummaryTests(unittest.TestCase):
    def test_pass_rate_and_failures(self):
        results = [
            {"id": "a", "ok": True, "tokens_per_second": 40.0, "problems": []},
            {"id": "b", "ok": False, "tokens_per_second": 20.0, "problems": ["empty"]},
        ]
        summary = evaluator.summarise(results)
        self.assertEqual(summary["passed"], 1)
        self.assertEqual(summary["pass_rate"], 0.5)
        self.assertEqual(summary["mean_tokens_per_second"], 30.0)
        self.assertEqual(summary["failures"], [{"id": "b", "problems": ["empty"]}])


if __name__ == "__main__":
    unittest.main()
