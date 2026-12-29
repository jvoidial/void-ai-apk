"""The GitHub Release publisher must plan, refuse, and verify without surprises."""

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
        "publish_release", ROOT / "scripts" / "publish_release.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


publisher = load()


def make_dir(tmp, manifest=None, weights=("Q4_K_M", "Q2_K")):
    directory = Path(tmp)
    (directory / "README.md").write_text("card")
    (directory / "SHA256SUMS").write_text("sums")
    (directory / "MANIFEST.json").write_text(json.dumps(manifest or {}))
    for quant in weights:
        (directory / ("voidasi-gpt-0.6b-%s.gguf" % quant)).write_bytes(b"GGUF" * 25)
    (directory / "notes.txt").write_text("ignore me")
    return directory


def args(directory, **overrides):
    base = dict(dir=str(directory), repo="jvoidial/void-ai-apk", tag="gguf-0.6b-v1",
                name=None, notes_file=None, draft=False, prerelease=False,
                no_weights=False, token_env="GITHUB_TOKEN", execute=False)
    base.update(overrides)
    return SimpleNamespace(**base)


class AssetTests(unittest.TestCase):
    def test_weights_and_small_files_are_chosen(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = make_dir(tmp)
            chosen, refused = publisher.assets_for(directory, True)
        names = sorted(item.name for item in chosen)
        self.assertEqual(names, ["MANIFEST.json", "README.md", "SHA256SUMS",
                                 "voidasi-gpt-0.6b-Q2_K.gguf",
                                 "voidasi-gpt-0.6b-Q4_K_M.gguf"])
        self.assertEqual(refused, [])

    def test_a_rejected_quant_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = make_dir(tmp, manifest={"rejected": [{"quant": "Q2_K"}]})
            chosen, refused = publisher.assets_for(directory, True, {"rejected": [{"quant": "Q2_K"}]})
        names = [item.name for item in chosen]
        self.assertIn("voidasi-gpt-0.6b-Q4_K_M.gguf", names)
        self.assertNotIn("voidasi-gpt-0.6b-Q2_K.gguf", names)
        self.assertEqual([item.name for item, _ in refused], ["voidasi-gpt-0.6b-Q2_K.gguf"])

    def test_no_weights_keeps_only_the_small_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = make_dir(tmp)
            chosen, _ = publisher.assets_for(directory, False)
        self.assertEqual(sorted(item.name for item in chosen),
                         ["MANIFEST.json", "README.md", "SHA256SUMS"])

    def test_an_oversized_asset_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = make_dir(tmp)
            original = publisher.MAX_ASSET_BYTES
            publisher.MAX_ASSET_BYTES = 10
            try:
                chosen, refused = publisher.assets_for(directory, True)
            finally:
                publisher.MAX_ASSET_BYTES = original
        self.assertFalse(any(item.suffix == ".gguf" for item in chosen))
        self.assertTrue(all("2 GB" in why for _, why in refused))

    def test_unrelated_files_are_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = make_dir(tmp)
            chosen, _ = publisher.assets_for(directory, True)
        self.assertNotIn("notes.txt", [item.name for item in chosen])


class PlanTests(unittest.TestCase):
    def test_plan_reports_bytes_and_refusals(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = make_dir(tmp, manifest={"rejected": [{"quant": "Q2_K"}]})
            report = publisher.plan(args(directory))
        self.assertEqual(report["tag"], "gguf-0.6b-v1")
        self.assertGreater(report["total_bytes"], 0)
        self.assertEqual([item["name"] for item in report["refused"]],
                         ["voidasi-gpt-0.6b-Q2_K.gguf"])

    def test_dry_run_prints_and_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = make_dir(tmp)
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = publisher.main(["--dir", str(directory), "--tag", "t"])
        self.assertEqual(code, 0)
        self.assertIn("dry run", buffer.getvalue())

    def test_a_missing_directory_is_an_error(self):
        with self.assertRaises(SystemExit):
            publisher.plan(args("/no/such/place"))


class Capture(BaseHTTPRequestHandler):
    seen = []

    def log_message(self, *args):
        pass

    def do_GET(self):
        Capture.seen.append(("GET", self.path, self.headers.get("Authorization")))
        body = b"{}"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_DELETE(self):
        Capture.seen.append(("DELETE", self.path, self.headers.get("Authorization")))
        self.send_response(204)
        self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        payload = self.rfile.read(length)
        Capture.seen.append(("POST", self.path, self.headers.get("Authorization")))
        body = json.dumps({"id": 1, "name": "asset", "bytes": len(payload)}).encode()
        self.send_response(201)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Capture)
        cls.base = "http://127.0.0.1:%d" % cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        Capture.seen = []
        self.original = (publisher.API, publisher.UPLOADS)
        publisher.API = self.base
        publisher.UPLOADS = self.base

    def tearDown(self):
        publisher.API, publisher.UPLOADS = self.original

    def test_get_sends_the_token_and_user_agent(self):
        status, _ = publisher.request(self.base + "/repos/x/y/releases", "secret")
        self.assertEqual(status, 200)
        method, path, auth = Capture.seen[0]
        self.assertEqual((method, path, auth), ("GET", "/repos/x/y/releases", "Bearer secret"))

    def test_upload_posts_the_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.gguf"
            path.write_bytes(b"payload")
            body = publisher.upload("x/y", {"id": 7, "assets": []}, path, "secret")
        self.assertEqual(body["bytes"], 7)
        method, path, _ = Capture.seen[0]
        self.assertEqual(method, "POST")
        self.assertIn("/releases/7/assets?name=a.gguf", path)

    def test_a_replaced_asset_is_deleted_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.gguf"
            path.write_bytes(b"payload")
            release = {"id": 7, "assets": [{"name": "a.gguf", "id": 99}]}
            publisher.upload("x/y", release, path, "secret")
        methods = [entry[0] for entry in Capture.seen]
        self.assertEqual(methods[0], "DELETE")
        self.assertEqual(methods[1], "POST")


if __name__ == "__main__":
    unittest.main()
