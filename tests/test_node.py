import contextlib
import hashlib
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from voidai import build_plan, commands, node, node_server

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


class BuildPlanTests(unittest.TestCase):
    def test_plan_counts_the_dataset_it_will_train_on(self):
        report = build_plan.plan(base="deepseek-r1-14b", gpu_id="rtx4090", epochs=2.0, seq=2048, dry_run=True)
        expected = build_plan._count(pathlib.Path(report["dataset"]) / "train.jsonl")
        self.assertEqual(report["train_examples"], expected)
        self.assertAlmostEqual(report["tokens_b"], expected * 2048 * 2.0 / 1e9, places=9)

    def test_plan_uses_the_registry_model_id(self):
        report = build_plan.plan(base="deepseek-r1-7b")
        self.assertEqual(report["base_model"], "deepseek-ai/DeepSeek-R1-Distill-Qwen-7B")
        self.assertEqual(report["license"], "MIT")
        self.assertEqual(report["job"]["params"]["base"], "deepseek-r1-7b")

    def test_plan_job_is_dispatchable_as_is(self):
        report = build_plan.plan(base="astra", epochs=1.0, seq=1024, dry_run=True)
        params = report["job"]["params"]
        self.assertEqual(report["job"]["kind"], "build")
        self.assertEqual(params["epochs"], 1.0)
        self.assertEqual(params["seq"], 1024)
        self.assertTrue(params["dry_run"])
        self.assertTrue(params["train"].endswith("train.jsonl"))

    def test_larger_base_costs_more(self):
        with tempfile.TemporaryDirectory() as tmp:
            dataset = pathlib.Path(tmp)
            (dataset / "train.jsonl").write_text('{"messages": []}\n' * 40, encoding="utf-8")
            (dataset / "val.jsonl").write_text('{"messages": []}\n' * 2, encoding="utf-8")
            small = build_plan.plan(base="deepseek-r1-1.5b", gpu_id="rtx4090", dataset=str(dataset))
            large = build_plan.plan(base="deepseek-r1-14b", gpu_id="rtx4090", dataset=str(dataset))
        self.assertGreater(large["gpu_hours"], small["gpu_hours"])

    def test_plan_text_names_dispatch_and_publish(self):
        rendered = build_plan.text_plan(build_plan.plan(base="astra", repo_id="jvoidial/voidasi-astra"))
        self.assertIn("voidai build dispatch", rendered)
        self.assertIn("hf_publish.py", rendered)
        self.assertIn("jvoidial/voidasi-astra", rendered)

    def test_unknown_base_is_rejected(self):
        with self.assertRaises(ValueError):
            build_plan.plan(base="gpt-5")


class BuildJobTests(unittest.TestCase):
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

    def build(self, params):
        job = node.submit(self.endpoint, "build", params, TOKEN)
        final = node.wait(self.endpoint, job["id"], TOKEN, interval=0.2, timeout=120)
        self.assertEqual(final["state"], "done", final.get("log_tail"))
        return final

    def test_dry_run_build_produces_a_manifest(self):
        final = self.build({"base": "deepseek-r1-7b", "dry_run": True, "output": "dist/node-build-dry"})
        manifest = node.manifest(self.endpoint, final["id"], TOKEN)
        self.assertEqual(manifest["state"], "done")
        self.assertEqual(manifest["base_model"], "deepseek-ai/DeepSeek-R1-Distill-Qwen-7B")
        self.assertEqual(manifest["license"], "MIT")
        self.assertEqual(len(manifest["manifest_sha256"]), 64)

    def test_manifest_hashes_the_files_it_found(self):
        target = ROOT / "dist" / "node-build-hash"
        target.mkdir(parents=True, exist_ok=True)
        payload = b"weights-probe" * 4
        (target / "model.safetensors").write_bytes(payload)
        final = self.build({"base": "qwen3-0.6b", "dry_run": True, "output": "dist/node-build-hash"})
        manifest = node.manifest(self.endpoint, final["id"], TOKEN)
        entry = next(item for item in manifest["files"] if item["path"] == "model.safetensors")
        self.assertEqual(entry["bytes"], len(payload))
        self.assertEqual(entry["sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(manifest["total_bytes"], len(payload))

    def test_unknown_base_is_rejected_over_http(self):
        request = urllib.request.Request(
            self.endpoint + "/jobs",
            data=json.dumps({"kind": "build", "params": {"base": "gpt-5"}}).encode(),
            method="POST",
        )
        request.add_header("Content-Type", "application/json")
        request.add_header("Authorization", "Bearer " + TOKEN)
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request, timeout=20)
        self.assertEqual(caught.exception.code, 400)

    def test_build_command_merges_and_honours_dry_run(self):
        command, _ = node_server.command_for("build", {"base": "astra", "dry_run": True}, ROOT)
        self.assertEqual(command[1], "training/train_qlora.py")
        self.assertIn("--merge", command)
        self.assertIn("--dry-run", command)
        self.assertEqual(command[command.index("--base-model") + 1], "Qwen/Qwen3-8B")

    def test_build_command_rejects_out_of_range_epochs(self):
        with self.assertRaises(node_server.NodeRequestError):
            node_server.command_for("build", {"base": "astra", "epochs": 99}, ROOT)

    def test_build_command_can_skip_merge_for_a_16gb_card(self):
        command, _ = node_server.command_for(
            "build",
            {
                "base": "astra",
                "merge": False,
                "max_steps": 300,
                "seq": 768,
                "hub_model_id": "VOIDASI/voidasi-astra-adapter",
            },
            ROOT,
        )
        self.assertNotIn("--merge", command)
        self.assertEqual(command[command.index("--max-steps") + 1], "300")
        self.assertEqual(command[command.index("--seq") + 1] if "--seq" in command else command[command.index("--max-seq-length") + 1], "768")
        self.assertEqual(command[command.index("--hub-model-id") + 1], "VOIDASI/voidasi-astra-adapter")

    def test_build_command_rejects_bad_hub_repo(self):
        with self.assertRaises(node_server.NodeRequestError):
            node_server.command_for("build", {"base": "astra", "hub_model_id": "not a repo"}, ROOT)

    def test_publish_dry_run_lists_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            pathlib.Path(tmp, "config.json").write_text("{}")
            pathlib.Path(tmp, "model.safetensors").write_bytes(b"x" * 8)
            result = subprocess.run(
                [sys.executable, "-m", "voidai.cli", "build", "publish",
                 "--model-dir", tmp, "--repo-id", "someone/model", "--dry-run"],
                capture_output=True, text=True, cwd=str(ROOT),
                env=dict(os.environ, PYTHONPATH=str(ROOT / "python-src")),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("model.safetensors", result.stdout)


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
