"""The production gate must fail loudly and pass for the right reasons."""

import contextlib
import importlib.util
import io
import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent


def load():
    spec = importlib.util.spec_from_file_location(
        "production_check", ROOT / "scripts" / "production_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gate = load()


def args(directory="", **overrides):
    base = dict(dir=directory, url="http://127.0.0.1:9", timeout=5, full=False,
                json=False, only=[], hardware="laptop-ddr5")
    base.update(overrides)
    return SimpleNamespace(**base)


def artifact_dir(tmp, corrupt=False):
    directory = Path(tmp)
    payload = b"GGUF" * 10
    path = directory / "voidasi-gpt-0.6b-Q4_K_M.gguf"
    path.write_bytes(payload if not corrupt else b"nope")
    manifest = {
        "artifacts": [{
            "quant": "Q4_K_M",
            "file": path.name,
            "bytes": len(payload),
            "sha256": gate.hashlib.sha256(payload).hexdigest(),
        }]
    }
    (directory / "MANIFEST.json").write_text(json.dumps(manifest))
    return directory


class ManifestTests(unittest.TestCase):
    def test_a_matching_directory_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            ok, detail = gate.check_manifest(args(str(artifact_dir(tmp))))
        self.assertTrue(ok, detail)
        self.assertIn("1 artifacts", detail)

    def test_a_corrupted_file_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            ok, detail = gate.check_manifest(args(str(artifact_dir(tmp, corrupt=True))))
        self.assertFalse(ok)
        self.assertIn("bytes", detail)

    def test_a_missing_manifest_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            ok, detail = gate.check_manifest(args(tmp))
        self.assertFalse(ok)
        self.assertIn("MANIFEST", detail)


class MirrorTests(unittest.TestCase):
    def test_a_matching_mirror_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = artifact_dir(tmp)
            digest = json.loads((directory / "MANIFEST.json").read_text())["artifacts"][0]["sha256"]
            original = gate.fetch
            gate.fetch = lambda url, token="", payload=None, timeout=300: (
                200, json.dumps({"siblings": [
                    {"rfilename": "voidasi-gpt-0.6b-Q4_K_M.gguf", "lfs": {"sha256": digest}}]}).encode())
            try:
                ok, detail = gate.check_mirror(args(str(directory)))
            finally:
                gate.fetch = original
        self.assertTrue(ok, detail)

    def test_a_diverged_mirror_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = artifact_dir(tmp)
            original = gate.fetch
            gate.fetch = lambda url, token="", payload=None, timeout=300: (
                200, json.dumps({"siblings": [
                    {"rfilename": "voidasi-gpt-0.6b-Q4_K_M.gguf", "lfs": {"sha256": "0" * 64}}]}).encode())
            try:
                ok, detail = gate.check_mirror(args(str(directory)))
            finally:
                gate.fetch = original
        self.assertFalse(ok)
        self.assertIn("mismatch", detail)


class Stub(BaseHTTPRequestHandler):
    template_leak = False

    def log_message(self, *args):
        pass

    def _send(self, payload, status=200):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._send({"ok": True, "loaded": True})

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        text = "<|im_start|>assistant hello" if Stub.template_leak else "Hello there."
        self._send({
            "choices": [{"message": {"role": "assistant", "content": text}}],
            "timings": {"tokens_per_second": 12.5},
        })


class ServeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
        cls.url = "http://127.0.0.1:%d" % cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_a_coherent_answer_passes(self):
        Stub.template_leak = False
        ok, detail = gate.check_serve(args(url=self.url))
        self.assertTrue(ok, detail)
        self.assertIn("12.5 tok/s", detail)

    def test_a_leaked_template_fails(self):
        Stub.template_leak = True
        try:
            ok, detail = gate.check_serve(args(url=self.url))
        finally:
            Stub.template_leak = False
        self.assertFalse(ok)
        self.assertIn("template", detail)

    def test_an_unreachable_server_fails(self):
        ok, detail = gate.check_serve(args(url="http://127.0.0.1:9"))
        self.assertFalse(ok)


class RunnerTests(unittest.TestCase):
    def test_the_report_is_json_and_fails_the_exit_code(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = gate.main(["--only", "manifest", "--dir", "/no/such/dir", "--json"])
        report = json.loads(buffer.getvalue())
        self.assertEqual(code, 1)
        self.assertFalse(report["ok"])
        self.assertEqual(report["checks"][0]["check"], "manifest")

    def test_only_selects_one_check(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            gate.main(["--only", "roofline", "--json"])
        report = json.loads(buffer.getvalue())
        self.assertEqual([item["check"] for item in report["checks"]], ["roofline"])

    def test_every_check_is_registered(self):
        names = [name for name, _ in gate.CHECKS]
        self.assertEqual(names, ["manifest", "mirror", "release", "serve",
                                 "roofline", "console", "tests"])


if __name__ == "__main__":
    unittest.main()
