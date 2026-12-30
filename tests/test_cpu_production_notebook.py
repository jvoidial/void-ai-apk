"""The CPU production notebook must measure, not assume, and stay in sync with the record."""

import json
import re
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "VOIDASI-CPU-PRODUCTION.ipynb"
RECORD = ROOT / "docs" / "CPU_BENCHMARK.json"


class CpuProductionNotebookTests(TestCase):
    def setUp(self):
        self.notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
        self.cells = ["".join(cell["source"]) for cell in self.notebook["cells"]]
        self.code = [cell for cell, raw in zip(self.cells, self.notebook["cells"]) if raw["cell_type"] == "code"]
        self.text = "\n".join(self.cells)

    def test_code_cells_compile(self):
        for index, source in enumerate(self.code):
            compile(source, "cell-%d" % index, "exec")

    def test_it_measures_through_the_server(self):
        self.assertIn("llama-server", self.text)
        self.assertIn('"/completion"', self.text)
        for key in ("prompt_per_second", "predicted_per_second"):
            self.assertIn(key, self.text)

    def test_it_does_not_scrape_the_cli(self):
        self.assertIn("writes to the terminal", self.text)

    def test_speculation_is_measured_and_its_cost_reported(self):
        self.assertIn("--spec-type", self.text)
        self.assertIn("speedup", self.text)

    def test_it_pins_the_engine_build(self):
        build = re.search(r'LLAMA_COMMIT = "([0-9a-f]+)"', self.text).group(1)
        record = json.loads(RECORD.read_text(encoding="utf-8"))
        self.assertEqual(record["engine"]["build"], build)

    def test_it_writes_a_record_with_a_boundary(self):
        self.assertIn("voidasi.cpu-benchmark/1", self.text)
        record = json.loads(RECORD.read_text(encoding="utf-8"))
        self.assertEqual("voidasi.cpu-benchmark/1", record["schema"])
        self.assertIn("Not a quality measure", record["boundary"])

    def test_headline_numbers_match_the_record(self):
        record = json.loads(RECORD.read_text(encoding="utf-8"))
        for run in record["runs"]:
            self.assertIn("%.1f t/s" % run["gen_t_s"], self.text)
        self.assertIn("%.2fx" % record["speculative_speedup"], self.text)

    def test_speculation_is_not_advertised_as_a_win(self):
        self.assertLess(json.loads(RECORD.read_text())["speculative_speedup"], 1.0)
        self.assertIn("do not use on CPU", self.text)

    def test_it_serves_the_small_model_and_states_the_ceiling(self):
        self.assertIn("slots=2", self.text)
        self.assertIn("/v1/chat/completions", self.text)
        self.assertIn("cannot host an 8B at conversational speed", self.text)

    def test_it_needs_no_token(self):
        self.assertIsNone(re.search(r"hf_[A-Za-z0-9]{20,}", self.text))
        self.assertNotIn("getpass", self.text)
