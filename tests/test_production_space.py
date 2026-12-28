"""The production Space bundle is deployable and contains no keys."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPACE = ROOT / "hf-spaces" / "voidasi-production"
WORKFLOW = ROOT / ".github" / "workflows" / "deploy-production-space.yml"


class ProductionSpaceTests(unittest.TestCase):
    def test_required_files_exist(self):
        for name in ("README.md", "requirements.txt", "app.py"):
            self.assertTrue((SPACE / name).is_file(), name)

    def test_readme_is_a_gradio_space(self):
        text = (SPACE / "README.md").read_text(encoding="utf-8")
        self.assertIn("sdk: gradio", text)
        self.assertIn("app_file: app.py", text)
        self.assertIn("VOIDASI Production", text)

    def test_app_has_providers_and_no_hardcoded_keys(self):
        text = (SPACE / "app.py").read_text(encoding="utf-8")
        compile(text, "app.py", "exec")
        self.assertIn("api.groq.com/openai/v1", text)
        self.assertIn("openrouter.ai/api/v1", text)
        self.assertIn("google/gemma-4-31b-it:free", text)
        self.assertIn("GROQ_API_KEY", text)
        self.assertIn("OPENROUTER_API_KEY", text)
        self.assertIn("GROQ_MODEL", text)
        self.assertIn("OPENROUTER_MODEL", text)
        self.assertIn("gr.Dropdown", text)
        self.assertNotRegex(text, r"gsk_[A-Za-z0-9]{20,}")
        self.assertNotRegex(text, r"sk-or-v1-[A-Za-z0-9]{20,}")
        self.assertNotRegex(text, r"hf_[A-Za-z0-9]{20,}")

    def test_workflow_sets_space_secrets(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch", text)
        self.assertIn("push:", text)
        self.assertIn("hf-spaces/voidasi-production/**", text)
        self.assertIn("REPO_ID", text)
        self.assertIn("HF_TOKEN", text)
        self.assertIn("GROQ_API_KEY", text)
        self.assertIn("OPENROUTER_API_KEY", text)
        self.assertIn("GROQ_MODEL", text)
        self.assertIn("OPENROUTER_MODEL", text)
        self.assertIn("deploy_production_space.py", text)

    def test_create_repo_401_prints_guidance_instead_of_a_traceback(self):
        import os
        import subprocess
        import sys
        import textwrap
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            stub = Path(tmp) / "huggingface_hub"
            stub.mkdir()
            (stub / "__init__.py").write_text(textwrap.dedent("""
                class _Response:
                    status_code = 401

                class _Denied(Exception):
                    response = _Response()

                class HfApi:
                    def __init__(self, token=""):
                        pass

                    def whoami(self):
                        return {"name": "VOIDASI", "orgs": []}

                    def create_repo(self, *args, **kwargs):
                        raise _Denied("Client error '401 Unauthorized'")
                """), encoding="utf-8")
            env = dict(os.environ, PYTHONPATH=tmp, HF_TOKEN="test-token",
                       GROQ_API_KEY="test-key")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "deploy_production_space.py")],
                cwd=ROOT, env=env, capture_output=True, text=True, timeout=60,
            )
        output = proc.stdout + proc.stderr
        self.assertNotEqual(proc.returncode, 0)
        self.assertNotIn("Traceback", output)
        self.assertIn("write access", output)
        self.assertIn("401", output)

    def test_deploy_dry_run_is_key_free(self):
        import subprocess
        import sys

        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "deploy_production_space.py"), "--dry-run"],
            cwd=ROOT, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        plan = json.loads(proc.stdout)
        self.assertEqual(plan["repo_id"], "VOIDASI/voidasi-production")
        self.assertIn("app.py", plan["files"])
        self.assertNotIn("gsk_", proc.stdout)
        self.assertNotIn("sk-or-", proc.stdout)


if __name__ == "__main__":
    unittest.main()


class ProductionDeployWallTests(unittest.TestCase):
    """A free account cannot host a Gradio Space; the lane must say so, not crash."""

    def run_script(self, *args):
        import subprocess
        import sys
        return subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "deploy_production_space.py"), *args],
            capture_output=True, text=True,
        )

    def test_the_dry_run_plan_names_the_space_sdk(self):
        result = self.run_script("--dry-run", "--space-sdk", "static")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual("static", json.loads(result.stdout)["space_sdk"])

    def test_the_script_reports_the_paid_plan_wall(self):
        source = (ROOT / "scripts" / "deploy_production_space.py").read_text(encoding="utf-8")
        self.assertIn("status == 402", source)
        self.assertIn("needs a paid plan", source)

    def test_the_workflow_skips_instead_of_failing_on_the_wall(self):
        workflow = (ROOT / ".github" / "workflows" / "deploy-production-space.yml").read_text(encoding="utf-8")
        self.assertIn('"$code" -eq 3', workflow)
        self.assertIn("::warning::", workflow)
        self.assertIn("space_sdk", workflow)
