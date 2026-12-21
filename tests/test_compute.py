import contextlib
import http.server
import io
import json
import os
import pathlib
import socketserver
import subprocess
import sys
import tempfile
import threading
import unittest

from voidai import commands, compute

ROOT = pathlib.Path(__file__).resolve().parents[1]


class ComputeEstimateTests(unittest.TestCase):
    def test_double_tokens_doubles_gpu_hours(self):
        one = compute.estimate(1.0, 20.0, "pretrain", "h100")
        two = compute.estimate(1.0, 40.0, "pretrain", "h100")
        self.assertAlmostEqual(two["gpu_hours"] / one["gpu_hours"], 2.0, places=6)

    def test_qlora_is_cheaper_than_pretrain(self):
        pretrain = compute.estimate(8.0, 0.01, "pretrain", "a100")
        qlora = compute.estimate(8.0, 0.01, "qlora", "a100")
        self.assertLess(qlora["gpu_hours"], pretrain["gpu_hours"])

    def test_consumer_gpu_has_a_lower_hourly_rate(self):
        h100 = compute.estimate(1.0, 20.0, "pretrain", "h100")
        rtx = compute.estimate(1.0, 20.0, "pretrain", "rtx4090")
        self.assertLess(rtx["gpu"]["price_low"], h100["gpu"]["price_low"])

    def test_recommended_tiers_grow(self):
        tiers = compute.recommended_tiers()
        self.assertEqual([item["params_b"] for item in tiers], [0.1, 1.0, 7.0, 70.0])
        self.assertLess(tiers[0]["gpu_hours"], tiers[-1]["gpu_hours"])

    def test_unknown_gpu_is_rejected(self):
        with self.assertRaises(ValueError):
            compute.estimate(1.0, 20.0, gpu_id="not-a-gpu")

    def test_t4_is_available_for_the_free_route(self):
        card = compute.gpu("t4")
        self.assertEqual(card["vram_gb"], 16)
        self.assertEqual(card["price_low"], 0.0)

    def test_corpus_for_returns_large_enough_options(self):
        options = compute.corpus_for(1.0)
        self.assertTrue(any(item["id"] == "fineweb" for item in options))
        self.assertTrue(all(item["tokens"] >= 1_000_000_000 for item in options))


class ComputeCLITests(unittest.TestCase):
    def test_cli_plan_corpora_and_grants(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(commands.run("compute", ["plan"]), 0)
            self.assertEqual(commands.run("compute", ["corpora"]), 0)
            self.assertEqual(commands.run("compute", ["grants"]), 0)
        text = out.getvalue()
        self.assertIn("VOIDASI COMPUTE PLAN", text)
        self.assertIn("VOIDASI CORPUS OPTIONS", text)
        self.assertIn("VOIDASI COMPUTE GRANTS", text)
        self.assertIn("fineweb", text)
        self.assertIn("EuroHPC", text)

    def test_cli_estimate_json(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = commands.run("compute", [
                "estimate", "--params-b", "1", "--tokens-b", "20",
                "--mode", "pretrain", "--gpu", "h100", "--json",
            ])
        self.assertEqual(code, 0)
        data = json.loads(out.getvalue())
        self.assertEqual(data["params_b"], 1.0)
        self.assertGreater(data["gpu_hours"], 0)
        self.assertLess(data["cost_low"], data["cost_high"])


class CorpusSampleTests(unittest.TestCase):
    def test_dry_run_does_not_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "sample.jsonl")
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "fetch_corpus_sample.py"),
                 "--dry-run", "--rows", "3", "--out", out],
                check=True, capture_output=True, text=True,
            )
            self.assertIn("dataset: HuggingFaceFW/fineweb-edu", result.stdout)
            self.assertFalse(os.path.exists(out))

    def test_local_rows_api_writes_provenance(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                payload = json.dumps({
                    "rows": [
                        {"row_idx": 0, "row": {"text": "first document"}},
                        {"row_idx": 1, "row": {"text": "second document"}},
                    ]
                }).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args):
                pass

        server = socketserver.TCPServer(("127.0.0.1", 0), Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                out = os.path.join(tmp, "sample.jsonl")
                subprocess.run(
                    [sys.executable, str(ROOT / "scripts" / "fetch_corpus_sample.py"),
                     "--api", "http://127.0.0.1:%d/rows" % port,
                     "--rows", "2", "--delay", "0", "--out", out],
                    check=True, capture_output=True, text=True,
                )
                with open(out, encoding="utf-8") as handle:
                    rows = [json.loads(line) for line in handle if line.strip()]
                with open(out + ".manifest.json", encoding="utf-8") as handle:
                    manifest = json.load(handle)
        finally:
            server.shutdown()
            server.server_close()

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["text"], "first document")
        self.assertEqual(rows[0]["license"], "ODC-By 1.0")
        self.assertEqual(rows[0]["attribution"], "HuggingFaceFW/fineweb-edu")
        self.assertEqual(manifest["rows_written"], 2)
        self.assertEqual(manifest["api"], "http://127.0.0.1:%d/rows" % port)
        self.assertIn("sha256", manifest)


if __name__ == "__main__":
    unittest.main()
