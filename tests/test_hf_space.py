import importlib.util
import json
import pathlib
import threading
import unittest
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPACE = ROOT / "deploy" / "hf-space-0.6b"


def load_space_app():
    spec = importlib.util.spec_from_file_location("voidasi_hf_space_app", SPACE / "app.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SpaceFilesTests(unittest.TestCase):
    def test_required_files_exist(self):
        for name in ("README.md", "Dockerfile", "requirements.txt", "app.py"):
            self.assertTrue((SPACE / name).is_file(), name)

    def test_space_card_uses_docker_port(self):
        text = (SPACE / "README.md").read_text(encoding="utf-8")
        self.assertIn("sdk: docker", text)
        self.assertIn("app_port: 7860", text)
        self.assertIn("VOIDASI/voidasi-gpt-0.6b", text)

    def test_docker_uses_cpu_torch_and_bounded_requirements(self):
        docker = (SPACE / "Dockerfile").read_text(encoding="utf-8")
        requirements = (SPACE / "requirements.txt").read_text(encoding="utf-8")
        self.assertIn("download.pytorch.org/whl/cpu", docker)
        for line in requirements.splitlines():
            if line.strip() and not line.startswith("#"):
                self.assertRegex(line, r"[<>=].*[<>=]", line)

    def test_space_upload_excludes_bytecode(self):
        spec = importlib.util.spec_from_file_location(
            "deploy_hf_space", ROOT / "scripts" / "deploy_hf_space.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        names = [path.name for path in module.files()]
        self.assertNotIn("__pycache__", names)
        self.assertFalse(any(name.endswith(".pyc") for name in names))

    def test_space_files_do_not_carry_credentials(self):
        for name in ("README.md", "Dockerfile", "requirements.txt", "app.py"):
            text = (SPACE / name).read_text(encoding="utf-8")
            for marker in ("gsk_", "sk-", "sbp_", "cf_", "dop_v1_", "VOIDAI_KEY"):
                self.assertNotIn(marker, text, "%s contains %s" % (name, marker))


class SpacePayloadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = load_space_app()

    def test_normalize_messages_keeps_text_parts(self):
        messages = self.app.normalize_messages({
            "messages": [
                {"role": "system", "content": "be direct"},
                {"role": "user", "content": [{"type": "text", "text": "hello"}]},
            ]
        })
        self.assertEqual(messages[-1]["content"], "hello")

    def test_normalize_messages_requires_a_user_turn(self):
        with self.assertRaises(ValueError):
            self.app.normalize_messages({"messages": [{"role": "system", "content": "x"}]})

    def test_max_tokens_is_bounded(self):
        self.assertEqual(self.app.request_max_tokens({"max_tokens": 99999}), self.app.MAX_NEW_TOKENS)
        self.assertEqual(self.app.request_max_tokens({"max_completion_tokens": 0}), 1)

    def test_completion_shape_is_openai_compatible(self):
        payload = self.app.completion_payload("hello", prompt_tokens=2, completion_tokens=1)
        self.assertEqual(payload["object"], "chat.completion")
        self.assertEqual(payload["choices"][0]["message"]["content"], "hello")
        self.assertEqual(payload["usage"]["total_tokens"], 3)


class SpaceHealthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = load_space_app()
        cls.server = cls.app.Server(("127.0.0.1", 0), cls.app.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:%d" % cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def test_health_reports_cpu_without_loading_the_model(self):
        body = json.load(urllib.request.urlopen(self.base + "/health", timeout=10))
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["device"], "cpu")
        self.assertFalse(body["loaded"])

    def test_bad_request_is_json_400(self):
        request = urllib.request.Request(
            self.base + "/v1/chat/completions",
            data=b'{"messages":[]}',
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request, timeout=10)
        self.assertEqual(caught.exception.code, 400)


if __name__ == "__main__":
    unittest.main()


class SpaceDeployTests(unittest.TestCase):
    """The deploy lane must say why a free account cannot host the Space."""

    def run_script(self, *args):
        import subprocess
        import sys
        return subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "deploy_hf_space.py"), *args],
            capture_output=True, text=True,
        )

    def test_the_dry_run_plan_names_the_space_sdk(self):
        result = self.run_script("--dry-run", "--space-sdk", "static")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual("static", json.loads(result.stdout)["space_sdk"])

    def test_an_unknown_sdk_is_rejected(self):
        result = self.run_script("--dry-run", "--space-sdk", "kubernetes")
        self.assertNotEqual(0, result.returncode)

    def test_the_script_reports_the_paid_plan_wall(self):
        source = (ROOT / "scripts" / "deploy_hf_space.py").read_text(encoding="utf-8")
        self.assertIn("status == 402", source)
        self.assertIn("needs a paid plan", source)
        self.assertIn("return 3", source)

    def test_the_workflow_skips_instead_of_failing_on_the_wall(self):
        workflow = (ROOT / ".github" / "workflows" / "deploy-hf-space.yml").read_text(encoding="utf-8")
        self.assertIn('"$code" -eq 3', workflow)
        self.assertIn("::warning::", workflow)
        self.assertIn("SKIPPED_HOSTING", workflow)
        self.assertIn("space_sdk", workflow)
