"""The owned corpus builder and the split-directory resolution.

The bug these lock down: `own-model dataset` wrote splits to `training/data`
while `own-model status` read `astra/data`, so a built dataset still reported
0/0/0.
"""

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import ownmodel  # noqa: E402


class CorpusBuildTests(unittest.TestCase):
    def build(self, limit=400):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "corpus.jsonl"
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "build_owned_corpus.py"),
                 "--out", str(out), "--limit", str(limit)],
                capture_output=True, text=True, timeout=300,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            records = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
            return records

    def test_records_carry_provenance(self):
        records = self.build()
        self.assertGreater(len(records), 100)
        for record in records[:50]:
            self.assertIn("source", record)
            self.assertIn("license", record)
            self.assertIn("origin", record)
            self.assertEqual(record["messages"][0]["role"], "user")
            self.assertEqual(record["messages"][-1]["role"], "assistant")

    def test_answers_are_substantial(self):
        records = self.build()
        for record in records:
            self.assertGreaterEqual(len(record["messages"][-1]["content"]), 80)

    def test_build_is_deterministic(self):
        first = self.build(120)
        second = self.build(120)
        self.assertEqual(first, second)


class SplitResolutionTests(unittest.TestCase):
    def write(self, directory, split="train"):
        directory.mkdir(parents=True, exist_ok=True)
        (directory / ("%s.jsonl" % split)).write_text('{"messages": []}\n', encoding="utf-8")

    def test_root_splits_are_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            self.write(root / "training" / "data")
            self.assertEqual(ownmodel._dataset_dir(root, "astra"), root / "training" / "data")

    def test_per_base_splits_win_when_present(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            self.write(root / "training" / "data")
            self.write(root / "astra" / "data")
            self.assertEqual(ownmodel._dataset_dir(root, "astra"), root / "astra" / "data")

    def test_missing_splits_falls_back_to_the_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            self.assertEqual(ownmodel._dataset_dir(root, "astra"), root / "astra" / "data")

    def test_override_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            override = root / "elsewhere"
            ownmodel.os.environ["VOIDAI_DATASET_DIR"] = str(override)
            try:
                self.assertEqual(ownmodel._dataset_dir(root, "astra"), override)
            finally:
                ownmodel.os.environ.pop("VOIDAI_DATASET_DIR", None)

    def test_counts_come_from_the_resolved_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            directory = root / "training" / "data"
            self.write(directory, "train")
            self.write(directory, "val")
            self.write(directory, "test")
            counts = ownmodel._dataset_counts(root, "astra")
            self.assertEqual(counts, {"train": 1, "val": 1, "test": 1})


if __name__ == "__main__":
    unittest.main()
