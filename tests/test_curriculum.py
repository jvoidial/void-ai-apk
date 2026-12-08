import contextlib
import io
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import curriculum, pseudoscience


def capture_stdout():
    stream = io.StringIO()
    return contextlib.redirect_stdout(stream), stream


class CurriculumTests(unittest.TestCase):
    def test_topics_and_subjects(self):
        subjects = curriculum.subjects()["subjects"]
        for subject in ("maths", "physics", "chemistry", "biology"):
            self.assertIn(subject, subjects)
        physics = curriculum.topics("physics")
        self.assertGreaterEqual(physics["count"], 5)
        beyond = curriculum.topics(level="Beyond")
        self.assertGreaterEqual(beyond["count"], 3)
        self.assertGreaterEqual(curriculum.topics()["count"], 30)

    def test_show_and_search(self):
        topic = curriculum.show("physics-rf")["topic"]
        self.assertIn("5g", " ".join(topic["keywords"]))
        self.assertTrue(any("FSPL" in formula for formula in topic["formulas"]))
        results = curriculum.search("uv")
        self.assertGreaterEqual(results["count"], 1)
        with self.assertRaises(curriculum.CurriculumError):
            curriculum.show("missing")

    def test_pseudoscience(self):
        alchemy = pseudoscience.classify("Can I make a philosopher's stone?")
        self.assertEqual(alchemy["category"], "alchemy")
        self.assertEqual(alchemy["label"], "not science")
        magic = pseudoscience.classify("teach me a telepathy spell")
        self.assertEqual(magic["category"], "magic")
        tesla = pseudoscience.classify("Tesla free energy from the Eiffel Tower")
        self.assertEqual(tesla["category"], "tesla_legend")
        neutral = pseudoscience.classify("explain photosynthesis")
        self.assertEqual(neutral["category"], "unclassified")
        with self.assertRaises(pseudoscience.BoundaryError):
            pseudoscience.classify("")

    def test_cli_and_sdk(self):
        from voidai.commands import cmd_boundary, cmd_curriculum

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_curriculum(["show", "physics-rf"])
        self.assertEqual(code, 0)
        self.assertIn("FSPL", stream.getvalue())

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_boundary(["alchemy"])
        self.assertEqual(code, 0)
        self.assertIn("not science", stream.getvalue())

        from voidai.sdk import VoidAIClient

        client = VoidAIClient()
        self.assertIn("chemistry", client.curriculum.subjects()["subjects"])
        self.assertEqual(client.boundary.classify("astrology")["category"], "astrology")


if __name__ == "__main__":
    unittest.main()
