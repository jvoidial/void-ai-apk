"""Tests for the open-weight teacher data pipeline."""

import importlib.util
import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "teacher_dataset", ROOT / "training" / "teacher_dataset.py"
)
TEACHER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = TEACHER
SPEC.loader.exec_module(TEACHER)


class FakeTeacherHandler(BaseHTTPRequestHandler):
    last_request = None

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length))
        FakeTeacherHandler.last_request = {
            "path": self.path,
            "body": body,
            "authorization": self.headers.get("Authorization"),
        }
        if "EMPTY" in body["messages"][-1]["content"]:
            content = ""
        else:
            content = "Bounded teacher answer."
        payload = json.dumps({"choices": [{"message": {"content": content}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


class TeacherDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeTeacherHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = "http://127.0.0.1:%d" % cls.server.server_port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def _prompts(self, tmp, rows):
        path = Path(tmp) / "prompts.jsonl"
        path.write_text(
            "\n".join(json.dumps(row) for row in rows) + "\n",
            encoding="utf-8",
        )
        return path

    def test_generate_writes_provenance_and_weightless_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            prompts = self._prompts(tmp, [
                {"id": "identity", "text": "Are you sentient?", "mode": "fast"},
                {"id": "greeting", "text": "hi", "mode": "fast"},
            ])
            out = Path(tmp) / "out"
            result = TEACHER.generate(
                prompts,
                out,
                self.base_url,
                "deepseek-v4.1-flash-1214",
                api_key="test-key",
                system_prompt_file=ROOT / "astra" / "system_prompt.txt",
                consent=True,
                attest_open_weight_teacher=True,
                attest_output_review=True,
            )
            self.assertEqual(result["counts"]["accepted"], 2)
            self.assertEqual(result["counts"]["train"], 2)
            first = json.loads((out / "train.jsonl").read_text(encoding="utf-8").splitlines()[0])
            self.assertEqual(first["messages"][0]["role"], "system")
            self.assertIn("VOIDAI Astra", first["messages"][0]["content"])
            self.assertEqual(first["messages"][1]["role"], "user")
            self.assertEqual(first["messages"][2]["content"], "Bounded teacher answer.")
            self.assertTrue(first["provenance"]["teacher"])
            self.assertTrue(first["provenance"]["teacher_weights_open"])
            self.assertFalse(first["provenance"]["closed_model_outputs"])
            self.assertEqual(first["weightless"]["boundary"], "non-sentience")
            self.assertIn("No neural weights", first["weightless"]["disclosure"])
            manifest = json.loads((out / "teacher-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["teacher"]["model"], "deepseek-v4.1-flash-1214")
            self.assertEqual(manifest["counts"]["accepted"], 2)
            self.assertEqual(FakeTeacherHandler.last_request["path"], "/v1/chat/completions")
            self.assertEqual(
                FakeTeacherHandler.last_request["authorization"], "Bearer test-key"
            )

    def test_openrouter_v1_base_url_is_not_doubled(self):
        self.assertEqual(
            TEACHER.chat_url("https://openrouter.ai/api/v1"),
            "https://openrouter.ai/api/v1/chat/completions",
        )

    def test_attestations_are_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            prompts = self._prompts(tmp, [{"text": "hello"}])
            with self.assertRaises(ValueError):
                TEACHER.generate(
                    prompts,
                    Path(tmp) / "out",
                    self.base_url,
                    "teacher",
                    consent=True,
                    attest_open_weight_teacher=False,
                    attest_output_review=True,
                )

    def test_empty_reply_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            prompts = self._prompts(tmp, [{"text": "EMPTY"}])
            with self.assertRaises(ValueError):
                TEACHER.generate(
                    prompts,
                    Path(tmp) / "out",
                    self.base_url,
                    "teacher",
                    consent=True,
                    attest_open_weight_teacher=True,
                    attest_output_review=True,
                )


if __name__ == "__main__":
    unittest.main()
