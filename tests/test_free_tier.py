"""A billed runner or a paid Space must fail the guard, not slip through."""

import importlib.util
import io
import json
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("check_free_tier", ROOT / "scripts" / "check_free_tier.py")
free_tier = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(free_tier)

WORKFLOW = """\
name: build
on:
  workflow_dispatch:
    inputs:
      runner:
        description: "Self-hosted label."
        default: gpu
jobs:
  plain:
    runs-on: ubuntu-latest
  matrixed:
    strategy:
      matrix:
        include:
          - os: ubuntu-22.04
            name: linux
          - os: macos-15-intel
            name: macos
    runs-on: ${{ matrix.os }}
  dispatched:
    runs-on: ${{ inputs.runner }}
"""

SPACE = """\
---
title: {title}
sdk: {sdk}
{hardware}
---

# {title}
"""


class FreeTierTests(TestCase):
    def build(self, workflow: str, space_hardware: str = "", sdk: str = "static"):
        root = Path(tempfile.mkdtemp())
        (root / "wf").mkdir()
        (root / "sp").mkdir()
        (root / "wf" / "build.yml").write_text(workflow, encoding="utf-8")
        (root / "sp" / "demo").mkdir()
        (root / "sp" / "demo" / "README.md").write_text(
            SPACE.format(title="demo", sdk=sdk, hardware=space_hardware), encoding="utf-8")
        return root

    def test_the_shapes_in_use_are_free(self):
        root = self.build(WORKFLOW)
        workflows = free_tier.audited_workflows(root / "wf")
        self.assertEqual([], workflows["billed"])
        self.assertEqual(4, workflows["free"])

    def test_a_larger_runner_is_billed(self):
        root = self.build(WORKFLOW.replace("runs-on: ubuntu-latest",
                                           "runs-on: ubuntu-latest-8-core"))
        workflows = free_tier.audited_workflows(root / "wf")
        self.assertEqual([("build.yml", "plain", "ubuntu-latest-8-core")], workflows["billed"])

    def test_an_unknown_dispatch_default_is_billed(self):
        root = self.build(WORKFLOW.replace("default: gpu", "default: ubuntu-24.04-16-core"))
        workflows = free_tier.audited_workflows(root / "wf")
        self.assertEqual([("build.yml", "dispatched", "ubuntu-24.04-16-core")],
                         workflows["billed"])

    def test_space_hardware_is_read_from_the_front_matter(self):
        root = self.build(WORKFLOW, space_hardware="hardware: a10g-small", sdk="gradio")
        spaces = free_tier.audited_spaces(root / "sp")
        self.assertEqual([("demo", "gradio", "a10g-small")], spaces["paid"])

    def test_a_space_without_hardware_runs_on_the_free_cpu(self):
        root = self.build(WORKFLOW)
        spaces = free_tier.audited_spaces(root / "sp")
        self.assertEqual([("demo", "static", "cpu-basic")], spaces["free"])

    def test_json_reports_the_verdict(self):
        root = self.build(WORKFLOW)
        with redirect_stdout(io.StringIO()) as out:
            code = free_tier.main(["--workflows", str(root / "wf"), "--spaces", str(root / "sp"),
                                   "--json"])
        self.assertEqual(0, code)
        self.assertTrue(json.loads(out.getvalue())["ok"])

    def test_this_repository_is_inside_the_free_tier(self):
        with redirect_stdout(io.StringIO()) as out:
            code = free_tier.main([])
        self.assertEqual(0, code, out.getvalue())
