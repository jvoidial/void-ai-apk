"""The SFT fetcher must page, keep provenance, and record what it wrote."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load():
    spec = importlib.util.spec_from_file_location(
        "fetch_sft_rows", ROOT / "scripts" / "fetch_sft_rows.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fetcher = load()

CONVERSATION = [
    {"role": "user", "content": "hi"},
    {"role": "assistant", "content": "Hello."},
]


class CollectTests(unittest.TestCase):
    def setUp(self):
        self.original = fetcher.fetch_page
        self.calls = []

    def tearDown(self):
        fetcher.fetch_page = self.original

    def stub(self, total, provenance=None):
        def fake(dataset, split, offset, length):
            self.calls.append(offset)
            rows = []
            for index in range(offset, min(offset + length, total)):
                rows.append({"row_idx": index, "row": {
                    "messages": CONVERSATION,
                    "provenance": provenance or {"license": "owned", "consent": True},
                }})
            return {"rows": rows}
        fetcher.fetch_page = fake

    def test_pages_until_the_limit(self):
        self.stub(250)
        records = fetcher.collect("VOIDASI/example", "train", 250)
        self.assertEqual(len(records), 250)
        self.assertEqual(self.calls, [0, 100, 200])

    def test_stops_when_the_dataset_ends(self):
        self.stub(30)
        records = fetcher.collect("VOIDASI/example", "train", 500)
        self.assertEqual(len(records), 30)
        self.assertEqual(self.calls, [0])

    def test_rows_without_messages_are_skipped(self):
        def fake(dataset, split, offset, length):
            return {"rows": [{"row": {"messages": CONVERSATION}},
                             {"row": {"prompt": "no messages here"}}]}
        fetcher.fetch_page = fake
        records = fetcher.collect("VOIDASI/example", "train", 10)
        self.assertEqual(len(records), 1)

    def test_provenance_is_kept(self):
        self.stub(1, {"license": "GPL-3.0-or-later", "consent": True,
                      "closed_model_outputs": False})
        records = fetcher.collect("VOIDASI/example", "train", 1)
        self.assertEqual(records[0]["provenance"]["license"], "GPL-3.0-or-later")


class OutputTests(unittest.TestCase):
    def setUp(self):
        self.original = fetcher.fetch_page

    def tearDown(self):
        fetcher.fetch_page = self.original

    def test_writes_jsonl_and_a_manifest(self):
        def fake(dataset, split, offset, length):
            return {"rows": [{"row": {"messages": CONVERSATION,
                                      "provenance": {"license": "owned", "consent": True}}}]}
        fetcher.fetch_page = fake
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "nested" / "train.jsonl"
            code = fetcher.main(["--dataset", "VOIDASI/example", "--split", "train",
                                 "--out", str(out), "--limit", "5"])
            self.assertEqual(code, 0)
            lines = [line for line in out.read_text().splitlines() if line.strip()]
            self.assertEqual(len(lines), 1)
            self.assertEqual(json.loads(lines[0])["messages"], CONVERSATION)
            manifest = json.loads(Path(str(out) + ".manifest.json").read_text())
        self.assertEqual(manifest["rows"], 1)
        self.assertEqual(manifest["dataset"], "VOIDASI/example")
        self.assertEqual(len(manifest["sha256"]), 64)

    def test_no_rows_is_an_error(self):
        fetcher.fetch_page = lambda *a, **k: {"rows": []}
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit):
                fetcher.main(["--dataset", "VOIDASI/example", "--out",
                              str(Path(tmp) / "x.jsonl")])


if __name__ == "__main__":
    unittest.main()
