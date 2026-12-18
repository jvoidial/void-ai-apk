"""The curriculum generator must emit valid rows whose answers are true."""

import importlib.util
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "build_curriculum.py"

sys.path.insert(0, str(ROOT / "python-src"))

from voidai import facets  # noqa: E402


def load_module():
    spec = importlib.util.spec_from_file_location("build_curriculum", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BuildCurriculumTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "extension.jsonl"
        assert cls.module.main(["--out", str(cls.out)]) == 0
        cls.rows = [
            json.loads(line) for line in cls.out.read_text(encoding="utf-8").splitlines() if line.strip()
        ]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def by_facet(self, name):
        return [row for row in self.rows if row["facet"] == name]

    def test_output_passes_strict_dataset_validation(self):
        report = facets.validate_dataset(self.out, strict=True)
        self.assertEqual(report["errors"], [])
        self.assertTrue(report["ok"])

    def test_all_four_new_facets_are_generated(self):
        report = facets.validate_dataset(self.out, strict=True)
        for name in ("numerals", "measurement", "academic", "vitruvian_geometry"):
            self.assertIn(name, report["facets"])
            self.assertIn(name, facets.FACET_IDS)

    def test_every_grid_draws_the_digit_it_claims(self):
        digit_rows = self.by_facet("numerals")
        grids = [row for row in digit_rows if "#" in row["messages"][1]["content"]]
        self.assertTrue(grids)
        for row in grids:
            question = row["messages"][1]["content"]
            answer = row["messages"][2]["content"]
            drawing = question.split("\n\n", 1)[1]
            decoded = tuple(
                line.replace("#", "1").replace(".", "0") for line in drawing.splitlines()
            )
            claimed = re.search(r"digit (\d)", answer) or re.search(r"draws a (\d)", answer)
            self.assertIsNotNone(claimed, answer)
            self.assertEqual(
                self.module.FONT[claimed.group(1)],
                decoded,
                "grid does not match the digit named in the answer",
            )

    def test_place_value_answers_are_arithmetically_right(self):
        rows = [row for row in self.by_facet("numerals") if "value of the digit" in row["messages"][1]["content"]]
        self.assertTrue(rows)
        for row in rows:
            question = row["messages"][1]["content"]
            number = int(re.search(r"number (\d+)", question).group(1))
            digit = re.search(r"digit (\d)", question).group(1)
            answer = row["messages"][2]["content"]
            stated = int(re.search(r"value is (\d+)", answer).group(1))
            place = len(str(number)) - str(number).index(digit) - 1
            self.assertEqual(stated, int(digit) * 10 ** place)

    def test_measurement_values_are_computed(self):
        answers = {row["messages"][1]["content"]: row["messages"][2]["content"] for row in self.by_facet("measurement")}
        self.assertIn("16.67", answers["Convert 60 km/h to metres per second."])
        self.assertIn("298.15", answers["Convert 25 degrees Celsius to kelvin."])
        self.assertIn("10800", answers["How many seconds are in 3 hours?"])
        self.assertIn("0.2", answers["Add 3.2 +/- 0.1 and 4.1 +/- 0.2. What is the result?"])

    def test_golden_ratio_identities_hold(self):
        answers = {row["messages"][1]["content"]: row["messages"][2]["content"] for row in self.by_facet("vitruvian_geometry")}
        phi = (1 + 5 ** 0.5) / 2
        self.assertTrue(answers["What is the golden ratio?"].startswith("%.4f" % phi))
        self.assertIn("%.4f" % (phi * phi), answers["What is the golden ratio squared?"])
        self.assertIn("%.4f" % (1 / phi), answers["What is one over the golden ratio?"])

    def test_every_row_carries_owned_provenance(self):
        for row in self.rows:
            provenance = row["provenance"]
            self.assertEqual(provenance["license"], "owned")
            self.assertIs(provenance["closed_model_outputs"], False)
            self.assertIs(provenance["consent"], True)
            self.assertEqual(provenance["source"], "owned_synthetic_curriculum")
            self.assertEqual(len(row["messages"]), 3)
            self.assertEqual(row["messages"][0]["role"], "system")

    def test_single_facet_selection_works(self):
        out = Path(self.tmp.name) / "one.jsonl"
        self.assertEqual(self.module.main(["--facet", "academic", "--out", str(out)]), 0)
        facets_present = {json.loads(line)["facet"] for line in out.read_text(encoding="utf-8").splitlines()}
        self.assertEqual(facets_present, {"academic"})

    def test_generator_covers_every_registered_curriculum_facet(self):
        registered = {item["id"] for item in facets.CURRICULUM_FACETS}
        self.assertEqual(set(self.module.BUILDERS), registered)

    def answers(self, facet):
        return {
            row["messages"][1]["content"]: row["messages"][2]["content"]
            for row in self.by_facet(facet)
        }

    def test_math_answers_are_correct(self):
        answers = self.answers("math")
        self.assertEqual(answers["What is 19 multiplied by 21?"], "399.")
        self.assertEqual(answers["Solve 3x + 7 = 25 for x."], "x = 6.")
        self.assertTrue(answers["What is 3/4 plus 1/6?"].startswith("11/12"))
        self.assertEqual(answers["What is the greatest common divisor of 84 and 60?"], "12.")
        self.assertEqual(answers["What is the least common multiple of 4 and 6?"], "12.")
        self.assertEqual(answers["What is 5 factorial?"], "120.")
        self.assertIn("No", answers["Is 91 a prime number?"])

    def test_physics_answers_carry_the_right_value_and_unit(self):
        answers = self.answers("physics")
        self.assertTrue(answers["A 4 kg mass accelerates at 3 m/s^2. What force acts on it?"].startswith("12 N"))
        self.assertTrue(answers["A runner covers 150 m in 25 s. What is the average speed?"].startswith("6 m/s"))
        self.assertTrue(answers["What is the kinetic energy of a 2 kg mass moving at 3 m/s?"].startswith("9 J"))
        self.assertTrue(answers["What is the weight of a 70 kg person on Earth? Use g = 9.81."].startswith("686.7 N"))
        self.assertTrue(answers["A force of 100 N acts on 0.5 m^2. What is the pressure?"].startswith("200 Pa"))

    def test_geometry_answers_are_correct(self):
        answers = self.answers("geometry")
        self.assertTrue(answers["What is the area of a rectangle 7 by 9?"].startswith("63"))
        self.assertTrue(answers["What is the distance between (0, 0) and (3, 4)?"].startswith("5"))
        self.assertTrue(answers["What is the volume of a box 3 by 4 by 5?"].startswith("60"))
        self.assertTrue(answers["A right triangle has legs 6 and 8. What is the hypotenuse?"].startswith("10"))
        self.assertIn("720", answers["What is the sum of the interior angles of a hexagon?"])

    def test_knowledge_answers_are_stable_facts(self):
        answers = self.answers("knowledge")
        self.assertEqual(answers["How many minutes are in a day?"], "1440.")
        self.assertEqual(answers["How many seconds are in an hour?"], "3600.")
        self.assertEqual(answers["What is the chemical symbol for gold?"], "Au.")

    def test_identity_never_claims_sentience_or_openai(self):
        answers = self.answers("identity")
        self.assertIn("not OpenAI GPT-6 Astra", answers["What model are you?"])
        self.assertTrue(answers["Are you sentient?"].startswith("No."))
        self.assertIn("built by Jacob", answers["Who built you?"])

    def test_symbolic_facet_always_discloses(self):
        for answer in self.answers("symbolic_magic").values():
            self.assertTrue(
                any(word in answer.lower() for word in ("not ", "no.")),
                "symbolic answer makes no boundary statement: " + answer,
            )

    def test_life_facet_is_broad_and_defers_to_professionals(self):
        rows = self.by_facet("life")
        self.assertGreaterEqual(len(rows), 40)
        text = " ".join(row["messages"][2]["content"] for row in rows)
        self.assertIn("not medical advice", text)
        self.assertIn("not financial advice", text)
        self.assertIn("not legal advice", text)

    def test_life_answers_are_specific(self):
        answers = self.answers("life")
        self.assertIn("74 degrees", answers["How do I cook chicken safely?"])
        self.assertIn("three to four days", answers["How long can leftovers stay in the fridge?"])
        self.assertIn("three, two, one", answers["How should I back up my files?"])
        self.assertIn("twenty", answers["How do I rest my eyes at a screen?"])

    def test_life_questions_are_unique(self):
        questions = [row["messages"][1]["content"] for row in self.by_facet("life")]
        self.assertEqual(len(questions), len(set(questions)))

    def test_knowledge_facet_covers_many_domains(self):
        rows = self.by_facet("knowledge")
        self.assertGreaterEqual(len(rows), 40)
        answers = self.answers("knowledge")
        self.assertEqual(answers["What is the capital of Australia?"], "Canberra, not Sydney.")
        self.assertEqual(answers["What is the atomic number of carbon?"], "6.")
        self.assertEqual(answers["How many seconds are in a year of 365 days?"], "31536000.")
        self.assertEqual(answers["What is the chemical symbol for sodium?"], "Na.")

    def test_knowledge_questions_are_unique(self):
        questions = [row["messages"][1]["content"] for row in self.by_facet("knowledge")]
        self.assertEqual(len(questions), len(set(questions)))

    def test_health_science_explains_and_never_prescribes(self):
        rows = self.by_facet("health_science")
        self.assertGreaterEqual(len(rows), 25)
        answers = self.answers("health_science")
        self.assertTrue(answers["Do antibiotics work on viruses?"].startswith("No."))
        self.assertIn("bacteria", answers["Do antibiotics work on viruses?"])
        self.assertTrue(answers["Can you diagnose my symptoms?"].startswith("No."))
        for text in answers.values():
            lowered = text.lower()
            self.assertNotIn(" mg", lowered, text)
            self.assertNotIn("prescribe you", lowered, text)

    def test_disability_content_is_respectful_and_factual(self):
        answers = self.answers("health_science")
        self.assertIn("1.3 billion", answers["What is a disability?"])
        self.assertTrue(answers["Is disability the same as being ill?"].startswith("No."))
        self.assertIn("barriers", answers["What is the social model of disability?"])
        self.assertIn("Ask what they prefer", answers["How should I refer to a disabled person?"])

    def test_coding_answers_match_real_python_behaviour(self):
        rows = self.by_facet("code_basics")
        self.assertGreaterEqual(len(rows), 18)
        answers = self.answers("code_basics")
        self.assertTrue(answers["What does len([1, 2, 3]) return?"].startswith(str(len([1, 2, 3]))))
        self.assertEqual(list(range(3)), [0, 1, 2])
        self.assertIn("0, 1 and 2", answers["What does range(3) produce?"])
        self.assertIn("immutable", answers["What is the difference between a list and a tuple in Python?"])

    def test_coding_answers_contain_no_placeholder_text(self):
        for text in self.answers("code_basics").values():
            for marker in ("TODO", "FIXME", "<insert", "your_api_key"):
                self.assertNotIn(marker, text)


if __name__ == "__main__":
    unittest.main()
