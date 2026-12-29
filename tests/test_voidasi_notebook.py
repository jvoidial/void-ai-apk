"""The terminal notebook must be runnable, ordered, and safe in a dry run."""

import contextlib
import importlib.util
import io
import json
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTEBOOK = ROOT / "notebooks" / "voidasi_production.py"


def load_notebook():
    spec = importlib.util.spec_from_file_location("voidasi_production", NOTEBOOK)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


nb = load_notebook()


def args(**overrides):
    base = dict(
        dry_run=True, state="", out="", model="VOIDASI/voidasi-gpt-0.6b", quant="Q4_K_M",
        repo="VOIDASI/voidasi-gpt-0.6b-gguf", publish=False, bench=False, imatrix=None,
        corpus=None, chunks=30, llama_cpp=None, threads=2, context=8192,
        host="127.0.0.1", port=8080, start_server=False,
    )
    base.update(overrides)
    return types.SimpleNamespace(**base)


class RegistryTests(unittest.TestCase):
    def test_every_cell_is_registered_and_ordered(self):
        self.assertEqual(nb.ORDER, list(nb.CELLS))
        for name in nb.ORDER:
            self.assertTrue(callable(nb.CELLS[name]), name)
            self.assertTrue((nb.CELLS[name].__doc__ or "").strip(), name)

    def test_list_prints_the_plan(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(nb.main(["--list"]), 0)
        text = buffer.getvalue()
        self.assertIn("1. env", text)
        self.assertIn("8. report", text)

    def test_unknown_cell_is_rejected(self):
        with self.assertRaises(SystemExit):
            nb.main(["--cell", "quantum"])

    def test_reversed_range_is_rejected(self):
        with self.assertRaises(SystemExit):
            nb.main(["--from", "serve", "--to", "env", "--dry-run"])


class EnvCellTests(unittest.TestCase):
    def test_env_reports_the_machine(self):
        with tempfile.TemporaryDirectory() as tmp:
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                state = nb.cell_env({}, args(state=tmp, out=tmp))
        info = state["env"]
        for key in ("python", "cpus", "ram_gb", "disk_free_gb", "has_hf_token"):
            self.assertIn(key, info)
        self.assertGreaterEqual(info["cpus"], 1)


class DryRunTests(unittest.TestCase):
    def test_dry_run_conversion_touches_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "gguf"
            with contextlib.redirect_stdout(io.StringIO()):
                state = nb.cell_convert({}, args(state=tmp, out=str(out), llama_cpp="/nonexistent"))
            self.assertEqual(state["convert"]["quant"], "Q4_K_M")
            self.assertEqual(list(out.glob("*.gguf")), [])

    def test_dry_run_publish_writes_a_card_but_uploads_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "gguf"
            out.mkdir()
            (out / "voidasi-gpt-0.6b-Q4_K_M.gguf").write_bytes(b"GGUF")
            (out / "MANIFEST.json").write_text(json.dumps({"source": "VOIDASI/voidasi-gpt-0.6b"}))
            with contextlib.redirect_stdout(io.StringIO()):
                state = nb.cell_publish({}, args(state=tmp, out=str(out), publish=True))
            self.assertEqual(state["publish"]["skipped"], "dry run")
            self.assertTrue((out / "README.md").is_file())
            self.assertTrue((out / "SHA256SUMS").is_file())

    def test_publish_without_request_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stdout(io.StringIO()):
                state = nb.cell_publish({}, args(state=tmp, out=tmp))
        self.assertEqual(state["publish"]["skipped"], "not requested")


class PublishGuardTests(unittest.TestCase):
    def test_a_rejected_quant_is_not_published(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "gguf"
            out.mkdir()
            (out / "voidasi-gpt-0.6b-Q2_K.gguf").write_bytes(b"GGUF")
            manifest = {"source": "VOIDASI/voidasi-gpt-0.6b",
                        "rejected": [{"quant": "Q2_K", "reason": "perplexity 1219"}]}
            (out / "MANIFEST.json").write_text(json.dumps(manifest))
            with self.assertRaises(SystemExit):
                with contextlib.redirect_stdout(io.StringIO()):
                    nb.cell_publish({}, args(state=tmp, out=str(out), quant="Q2_K", publish=True))

    def test_a_missing_manifest_stops_the_cell(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "gguf"
            out.mkdir()
            with self.assertRaises(SystemExit):
                with contextlib.redirect_stdout(io.StringIO()):
                    nb.cell_publish({}, args(state=tmp, out=str(out), publish=True))


class CardTests(unittest.TestCase):
    def test_card_carries_measured_numbers_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "voidasi-gpt-0.6b-Q4_K_M.gguf"
            path.write_bytes(b"GGUF")
            manifest = {
                "source": "VOIDASI/voidasi-gpt-0.6b",
                "quality": {"results": {"BF16": 88.41, "Q4_K_M": 93.73}},
                "bench": [{"quant": "Q4_K_M", "test": "tg64", "tokens_per_second": 58.9}],
                "rejected": [{"quant": "Q2_K", "reason": "broken at this size"}],
            }
            card = nb.render_card(manifest, [path])
        self.assertIn("93.73", card)
        self.assertIn("58.90", card)
        self.assertIn("Q2_K", card)
        self.assertIn("perplexity", card.lower())
        self.assertNotIn("state of the art", card.lower())


class StateTests(unittest.TestCase):
    def test_state_round_trips(self):
        with tempfile.TemporaryDirectory() as tmp:
            space = args(state=tmp, out=tmp)
            nb.save_state(space, {"env": {"cpus": 4}})
            self.assertEqual(nb.load_state(space)["env"]["cpus"], 4)

    def test_a_cell_writes_state_when_run_from_the_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(nb.main(["--cell", "env", "--dry-run",
                                          "--state", tmp, "--out", tmp]), 0)
            saved = json.loads((Path(tmp) / "state.json").read_text())
        self.assertIn("env", saved)


if __name__ == "__main__":
    unittest.main()
