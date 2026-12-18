"""Dataset assembly helpers must dedupe by meaning and split deterministically."""

import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "build_v2_dataset.py"


def load():
    spec = importlib.util.spec_from_file_location("build_v2_dataset", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def row(question, answer="an answer"):
    return {"messages": [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": question},
        {"role": "assistant", "content": answer},
    ]}


class BuildV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load()

    def test_normalize_ignores_case_and_punctuation(self):
        self.assertEqual(self.module.normalize("What IS phi?!"), "what is phi")
        self.assertEqual(self.module.normalize("what  is   phi"), "what is phi")

    def test_question_of_finds_the_user_turn(self):
        self.assertEqual(self.module.question_of(row("hello")), "hello")

    def test_dedupe_keeps_one_copy_of_the_same_question(self):
        rows = [row("What is phi?"), row("what is phi"), row("What is pi?")]
        kept, removed = self.module.dedupe(rows)
        self.assertEqual(len(kept), 2)
        self.assertEqual(removed, 1)

    def test_dedupe_drops_rows_without_a_question(self):
        kept, removed = self.module.dedupe([{"messages": []}, row("real question")])
        self.assertEqual(len(kept), 1)
        self.assertEqual(removed, 1)

    def test_split_is_deterministic_for_a_seed(self):
        rows = [row("question %d" % i) for i in range(200)]
        first = self.module.split(rows, seed=7)
        second = self.module.split(rows, seed=7)
        self.assertEqual([r["messages"][1]["content"] for r in first[1]],
                         [r["messages"][1]["content"] for r in second[1]])

    def test_split_respects_the_minimum_validation_size(self):
        rows = [row("question %d" % i) for i in range(100)]
        _, val = self.module.split(rows, seed=1, min_val=20)
        self.assertEqual(len(val), 20)

    def test_split_covers_every_row_exactly_once(self):
        rows = [row("question %d" % i) for i in range(50)]
        train, val = self.module.split(rows, seed=3)
        self.assertEqual(len(train) + len(val), 50)
        seen = {r["messages"][1]["content"] for r in train} & {
            r["messages"][1]["content"] for r in val}
        self.assertEqual(seen, set())


if __name__ == "__main__":
    unittest.main()
