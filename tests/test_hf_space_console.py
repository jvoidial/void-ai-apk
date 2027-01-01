"""The Space console must plan, deploy, and verify without a browser."""

import contextlib
import importlib.util
import io
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


console = load("hf_space", ROOT / "scripts" / "hf_space.py")


def args(**overrides):
    base = dict(
        command="plan", bundle=str(ROOT / "deploy" / "hf-space-gguf"),
        repo_id="VOIDASI/voidasi-gguf", set_var=[], private=False,
        message="test", dry_run=True, wait=0, url=None, timeout=20,
        max_tokens=16, model="VOIDASI/voidasi-gpt-0.6b", quant="Q4_K_M",
        state=".notebook", out="gguf", bench=False, skip_build=True, yes=False,
        token_env="HF_TOKEN", set=[],
    )
    base.update(overrides)
    return SimpleNamespace(**base)


class BundleTests(unittest.TestCase):
    def test_sdk_comes_from_the_card(self):
        self.assertEqual(console.sdk_of(ROOT / "deploy" / "hf-space-gguf"), "docker")
        self.assertEqual(console.sdk_of(ROOT / "deploy" / "hf-space-0.6b"), "docker")

    def test_a_missing_card_falls_back_to_docker(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(console.sdk_of(Path(tmp)), "docker")

    def test_files_skip_bytecode(self):
        names = [item.name for item in console.bundle_files(ROOT / "deploy" / "hf-space-gguf")]
        self.assertIn("Dockerfile", names)
        self.assertIn("app.py", names)
        self.assertFalse(any(name.endswith(".pyc") for name in names))

    def test_variables_parse_and_reject_junk(self):
        self.assertEqual(console.parse_vars(["A=1", "B=x=y"]), {"A": "1", "B": "x=y"})
        with self.assertRaises(SystemExit):
            console.parse_vars(["nonsense"])


class PlanTests(unittest.TestCase):
    def test_plan_prints_the_upload(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(console.plan(args()), 0)
        plan = json.loads(buffer.getvalue())
        self.assertEqual(plan["sdk"], "docker")
        self.assertIn("app.py", plan["files"])
        self.assertGreater(plan["bytes"], 0)

    def test_missing_bundle_is_an_error(self):
        with self.assertRaises(SystemExit):
            console.plan(args(bundle="/nope/nowhere"))


class DeployTests(unittest.TestCase):
    def test_dry_run_never_calls_the_api(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(console.deploy(args(set_var=["GGUF_FILE=x.gguf"])), 0)
        self.assertIn("dry run", buffer.getvalue())
        self.assertIn("GGUF_FILE=x.gguf", buffer.getvalue())

    def test_payment_required_is_a_sentence_and_exit_three(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = console.payment_required("VOIDASI/voidasi-gguf")
        text = buffer.getvalue()
        self.assertEqual(code, console.EXIT_PAYMENT_REQUIRED)
        self.assertIn("402", text)
        self.assertIn("PRO", text)
        self.assertIn("docker run", text)

    def test_a_402_error_takes_the_payment_path(self):
        error = Exception("boom")
        error.response = SimpleNamespace(status_code=402)
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = console.handle_hf_error(error, "VOIDASI/voidasi-gguf")
        self.assertEqual(code, 3)

    def test_other_errors_stay_plain(self):
        error = Exception("boom")
        error.response = SimpleNamespace(status_code=500)
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = console.handle_hf_error(error, "VOIDASI/voidasi-gguf")
        self.assertEqual(code, 1)
        self.assertIn("refused", buffer.getvalue())


class Stub(BaseHTTPRequestHandler):
    fail = False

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
        if self.path == "/health":
            self._send({"ok": True, "loaded": True})
        else:
            self._send({"detail": "not found"}, 404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        self.rfile.read(length)
        if Stub.fail:
            self._send({"detail": "boom"}, 500)
            return
        self._send({
            "choices": [{"message": {"role": "assistant", "content": "Hello there, friend."}}],
            "timings": {"seconds": 0.5, "tokens": 8, "tokens_per_second": 16.0},
        })


class VerifyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
        cls.url = "http://127.0.0.1:%d" % cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_a_working_server_passes(self):
        Stub.fail = False
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = console.verify(args(url=self.url))
        text = buffer.getvalue()
        self.assertEqual(code, 0)
        self.assertIn("Hello there", text)
        self.assertIn("16.0 tok/s", text)

    def test_a_broken_server_fails(self):
        Stub.fail = True
        try:
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = console.verify(args(url=self.url))
        finally:
            Stub.fail = False
        self.assertEqual(code, 1)
        self.assertIn("500", buffer.getvalue())

    def test_an_unreachable_server_fails(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = console.verify(args(url="http://127.0.0.1:9", timeout=2))
        self.assertEqual(code, 1)


class CliTests(unittest.TestCase):
    def test_every_subcommand_is_wired(self):
        for command in ("plan", "deploy", "status", "verify", "all",
                        "vars", "secrets", "pause", "restart", "delete"):
            parsed = console.build_parser().parse_args([command])
            self.assertEqual(parsed.command, command)

    def test_delete_needs_confirmation(self):
        with self.assertRaises(SystemExit):
            console.main(["delete", "--repo-id", "VOIDASI/voidasi-gguf"])


if __name__ == "__main__":
    unittest.main()
