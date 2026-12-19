import contextlib
import io
import json
import os
import pathlib
import threading
import unittest
import urllib.error
import urllib.request

from voidai import commands, node, node_server

ROOT = pathlib.Path(__file__).resolve().parents[1]
TOKEN = "test-token"


class NodeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = node_server.make_server("127.0.0.1", 0, TOKEN, ROOT)
        cls.endpoint = "http://127.0.0.1:%d" % cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def post(self, payload, token=TOKEN):
        request = urllib.request.Request(
            self.endpoint + "/jobs",
            data=json.dumps(payload).encode(),
            method="POST",
        )
        request.add_header("Content-Type", "application/json")
        if token:
            request.add_header("Authorization", "Bearer " + token)
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.load(response)

    def test_probe_reports_device_and_kinds(self):
        report = node.probe(self.endpoint, TOKEN)
        self.assertTrue(report["ok"])
        self.assertEqual(report["node"], "voidai")
        self.assertIn("train-cpu", report["kinds"])
        self.assertGreaterEqual(report["cores"], 1)

    def test_probe_without_token_is_refused(self):
        with self.assertRaises(node.NodeError) as caught:
            node.probe(self.endpoint)
        self.assertIn("401", str(caught.exception))

    def test_wrong_token_is_refused(self):
        with self.assertRaises(node.NodeError):
            node.probe(self.endpoint, "not-the-token")

    def test_selftest_job_runs_and_reports_log(self):
        job = node.submit(self.endpoint, "selftest", token=TOKEN)
        self.assertEqual(job["state"], "running")
        final = node.wait(self.endpoint, job["id"], TOKEN, interval=0.2, timeout=120)
        self.assertEqual(final["state"], "done", final.get("log_tail"))
        self.assertIn("recommended", final["log_tail"])
        self.assertEqual(node.log(self.endpoint, job["id"], TOKEN), final["log_tail"])

    def test_unknown_kind_is_rejected_by_the_server(self):
        with self.assertRaises(urllib.error.HTTPError) as caught:
            self.post({"kind": "shell", "params": {"cmd": "rm -rf /"}})
        self.assertEqual(caught.exception.code, 400)

    def test_path_outside_the_workdir_is_rejected(self):
        with self.assertRaises(urllib.error.HTTPError) as caught:
            self.post({"kind": "train-cpu", "params": {"output": "../../tmp/escape"}})
        self.assertEqual(caught.exception.code, 400)

    def test_out_of_range_steps_are_rejected(self):
        with self.assertRaises(urllib.error.HTTPError) as caught:
            self.post({"kind": "train-cpu", "params": {"steps": 0}})
        self.assertEqual(caught.exception.code, 400)

    def test_client_rejects_unknown_kind_before_the_network(self):
        with self.assertRaises(node.NodeError):
            node.submit(self.endpoint, "shell", token=TOKEN)

    def test_cli_probe_prints_json(self):
        os.environ["VOIDAI_NODE_TOKEN"] = TOKEN
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = commands.run("node", ["probe", "--endpoint", self.endpoint, "--json"])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out.getvalue())["node"], "voidai")
        finally:
            os.environ.pop("VOIDAI_NODE_TOKEN", None)

    def test_cli_reports_an_unreachable_node(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = commands.run("node", ["probe", "--endpoint", "http://127.0.0.1:1"])
        self.assertEqual(code, 1)
        self.assertIn("node error", err.getvalue())


class CommandCompositionTests(unittest.TestCase):
    def test_train_cpu_command_is_whitelisted_and_bounded(self):
        command, pythonpath = node_server.command_for(
            "train-cpu", {"steps": 20, "seq": 512, "output": "dist/run"}, ROOT
        )
        self.assertEqual(command[1], "scripts/train_cpu_lora.py")
        self.assertIn("--max-steps", command)
        self.assertEqual(command[command.index("--max-steps") + 1], "20")
        self.assertEqual(command[command.index("--max-seq-length") + 1], "512")
        self.assertTrue(command[command.index("--output") + 1].endswith("dist/run"))
        self.assertEqual(pythonpath, str(ROOT / "python-src"))

    def test_selftest_command_uses_the_cli(self):
        command, _ = node_server.command_for("selftest", {}, ROOT)
        self.assertEqual(command[1:4], ["-m", "voidai.cli", "own-model"])

    def test_unknown_kind_raises(self):
        with self.assertRaises(node_server.NodeRequestError):
            node_server.command_for("pretrain-671b", {}, ROOT)

    def test_defaults_are_the_v2_splits(self):
        command, _ = node_server.command_for("train-cpu", {}, ROOT)
        self.assertTrue(command[command.index("--train") + 1].endswith("training/data/v2/train.jsonl"))
        self.assertTrue(command[command.index("--val") + 1].endswith("training/data/v2/val.jsonl"))


if __name__ == "__main__":
    unittest.main()
