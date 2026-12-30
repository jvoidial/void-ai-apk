"""The Hub publishers describe what is actually there, and say so when asked."""

import importlib.util
import json
import tempfile
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


status = load("publish_model_status")
curriculum = load("publish_curriculum")

LANE = {"kind": "voidasi-gpt-quantized", "stage": "quantized-preview",
        "production_weights": False, "requires": ()}


class ModelStatusTests(TestCase):
    def files(self):
        return {
            "README.md": {"size": 5387, "sha256": None},
            "MODEL_STATUS.json": {"size": 10, "sha256": None},
            "voidasi-gpt-0.6b-Q4_K_M.gguf": {"size": 396706304, "sha256": "c867"},
            "v3/adapter_model.safetensors": {"size": 20236472, "sha256": "ab12"},
        }

    def test_only_weight_files_are_listed_as_weights(self):
        doc = status.compose("VOIDASI/x", self.files(), LANE, generated_at="")
        self.assertEqual({"voidasi-gpt-0.6b-Q4_K_M.gguf", "v3/adapter_model.safetensors"},
                         set(doc["weights"]))

    def test_sizes_come_from_the_listing(self):
        doc = status.compose("VOIDASI/x", self.files(), LANE, generated_at="")
        self.assertEqual(396706304, doc["weights"]["voidasi-gpt-0.6b-Q4_K_M.gguf"]["bytes"])
        self.assertEqual(5387, doc["files"]["README.md"])

    def test_the_status_file_does_not_describe_itself(self):
        doc = status.compose("VOIDASI/x", self.files(), LANE, generated_at="")
        self.assertNotIn("MODEL_STATUS.json", doc["files"])

    def test_the_boundary_travels_with_every_status(self):
        doc = status.compose("VOIDASI/x", self.files(), LANE, generated_at="")
        self.assertIn("Not sentient", doc["boundary"])
        self.assertFalse(doc["production_weights"])
        self.assertEqual(status.SCHEMA, doc["schema"])


class CurriculumPublishTests(TestCase):
    def rows(self, count, facet="physics", system=None):
        out = []
        for index in range(count):
            messages = ([{"role": "system", "content": system}] if system else []) + [
                {"role": "user", "content": "question %d" % index},
                {"role": "assistant", "content": "answer %d, long enough to matter" % index},
            ]
            out.append({"messages": messages, "facet": facet})
        return out

    def test_normalise_leaves_one_system_prompt(self):
        rows = curriculum.normalise(self.rows(3, system="old prompt"), "canonical")
        for row in rows:
            systems = [m for m in row["messages"] if m["role"] == "system"]
            self.assertEqual(1, len(systems))
            self.assertEqual("canonical", systems[0]["content"])
            self.assertEqual("user", row["messages"][1]["role"])

    def test_normalise_adds_a_prompt_where_there_was_none(self):
        rows = curriculum.normalise(self.rows(2), "canonical")
        self.assertEqual(["system", "user", "assistant"], [m["role"] for m in rows[0]["messages"]])

    def test_the_manifest_describes_the_bytes_it_is_given(self):
        blobs = {
            "curriculum.jsonl": curriculum.to_jsonl(self.rows(4) + self.rows(2, facet="math")),
            "train.jsonl": curriculum.to_jsonl(self.rows(3)),
            "val.jsonl": curriculum.to_jsonl(self.rows(1)),
            "test.jsonl": curriculum.to_jsonl(self.rows(2, facet="math")),
        }
        manifest = curriculum.compose(blobs)
        self.assertEqual(6, manifest["examples"])
        self.assertEqual({"physics": 4, "math": 2}, manifest["facets"])
        self.assertEqual({"train": 3, "val": 1, "test": 2}, manifest["splits"])
        self.assertEqual(len(blobs["train.jsonl"]), manifest["files"]["train.jsonl"]["bytes"])
        self.assertEqual(curriculum.digest(blobs["val.jsonl"]),
                         manifest["files"]["val.jsonl"]["sha256"])

    def test_build_blobs_reads_all_three_splits(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, count in (("train.jsonl", 3), ("val.jsonl", 1), ("test.jsonl", 2)):
                (root / name).write_text("".join(json.dumps(r) + "\n" for r in self.rows(count)))
            blobs = curriculum.build_blobs(root, "canonical")
        self.assertEqual({"curriculum.jsonl", "train.jsonl", "val.jsonl", "test.jsonl"}, set(blobs))
        manifest = curriculum.compose(blobs)
        self.assertEqual({"train": 3, "val": 1, "test": 2}, manifest["splits"])
        self.assertEqual(6, manifest["examples"])
        self.assertEqual(sum(manifest["splits"].values()), manifest["examples"])
        self.assertIn(b'"canonical"', blobs["test.jsonl"])

    def test_an_incomplete_combined_file_is_rejected(self):
        blobs = {
            "curriculum.jsonl": curriculum.to_jsonl(self.rows(4)),
            "train.jsonl": curriculum.to_jsonl(self.rows(3)),
            "val.jsonl": curriculum.to_jsonl(self.rows(1)),
            "test.jsonl": curriculum.to_jsonl(self.rows(2, facet="math")),
        }
        with self.assertRaises(SystemExit):
            curriculum.compose(blobs)

    def test_the_combined_file_holds_the_test_rows_too(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "train.jsonl").write_text(json.dumps({"messages": [{"role": "user", "content": "t"}]}) + "\n")
            (root / "val.jsonl").write_text(json.dumps({"messages": [{"role": "user", "content": "v"}]}) + "\n")
            (root / "test.jsonl").write_text(json.dumps({"messages": [{"role": "user", "content": "held-out"}]}) + "\n")
            blobs = curriculum.build_blobs(root, "canonical")
        self.assertIn(b"held-out", blobs["curriculum.jsonl"])


class SplitTests(TestCase):
    def test_three_way_split_is_disjoint_and_complete(self):
        builder = load("build_v2_dataset")
        rows = [{"messages": [{"role": "user", "content": "q%d" % i}]} for i in range(600)]
        train, val, test = builder.split_three(rows, seed=7)
        self.assertEqual(600, len(train) + len(val) + len(test))
        seen = [id(r) for r in train + val + test]
        self.assertEqual(600, len(set(seen)))
        self.assertTrue(val and test)

    def test_the_split_is_repeatable(self):
        builder = load("build_v2_dataset")
        rows = [{"messages": [{"role": "user", "content": "q%d" % i}]} for i in range(200)]
        first = [r["messages"][0]["content"] for r in builder.split_three(rows, seed=7)[0]]
        second = [r["messages"][0]["content"] for r in builder.split_three(rows, seed=7)[0]]
        self.assertEqual(first, second)
