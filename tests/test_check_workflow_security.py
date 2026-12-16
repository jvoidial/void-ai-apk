"""Tests for the GitHub Actions workflow security checker."""

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "check_workflow_security", ROOT / "scripts" / "check_workflow_security.py"
)
CHECK = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = CHECK
SPEC.loader.exec_module(CHECK)


class WorkflowSecurityTests(unittest.TestCase):
    def test_safe_workflow_has_no_findings(self):
        text = """name: safe
on: push
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@0123456789abcdef0123456789abcdef01234567
      - run: python3 -m unittest
"""
        self.assertEqual(CHECK.findings_for(text), [])

    def test_missing_permissions_is_high(self):
        findings = CHECK.findings_for("name: x\non: push\njobs: {}\n")
        self.assertIn("missing top-level permissions",
                      [item["rule"] for item in findings])

    def test_secrets_inherit_and_pull_request_target_are_high(self):
        text = """name: x
on: pull_request_target
permissions:
  contents: read
jobs:
  call:
    uses: owner/repo/.github/workflows/x.yml@main
    secrets: inherit
"""
        rules = [item["rule"] for item in CHECK.findings_for(text)]
        self.assertIn("pull_request_target", rules)
        self.assertIn("secrets: inherit", rules)

    def test_unpinned_action_is_warning(self):
        text = """name: x
on: push
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
"""
        findings = CHECK.findings_for(text)
        self.assertTrue(any(item["rule"].startswith("unpinned action")
                            for item in findings))

    def test_pipe_to_shell_is_high(self):
        findings = CHECK.findings_for("permissions: {}\nrun: curl https://x | bash\n")
        self.assertIn("curl pipe shell", [item["rule"] for item in findings])


if __name__ == "__main__":
    unittest.main()
