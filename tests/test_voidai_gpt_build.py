"""Tests for the automated VOIDAI GPT builder."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import voidai_gpt_build as build


class GPTBuildTests(unittest.TestCase):
    def test_auto_selects_tiny_without_cuda(self):
        with patch.object(build, "cuda_available", return_value=False):
            self.assertEqual(build.resolve_mode("auto"), "tiny")
            self.assertEqual(build.resolve_dtype("auto"), "float32")

    def test_auto_selects_base_with_cuda(self):
        with patch.object(build, "cuda_available", return_value=True):
            self.assertEqual(build.resolve_mode("auto"), "base")
            self.assertEqual(build.resolve_dtype("auto"), "bfloat16")

    def test_mode_defaults_exist(self):
        for mode in ("tiny", "small", "base", "medium", "1b"):
            self.assertIn(mode, build.CONFIGS)
            self.assertGreater(build.DEFAULT_STEPS[mode], 0)
            self.assertGreater(build.DEFAULT_BATCH[mode], 0)

    def test_build_corpus_includes_repo_seed_and_extra_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seed = root / "seed.jsonl"
            seed.write_text(
                json.dumps({"messages": [{"role": "user", "content": "hi"}]}) + "\n",
                encoding="utf-8",
            )
            extra = root / "extra"
            extra.mkdir()
            (extra / "notes.txt").write_text("licensed training text", encoding="utf-8")
            out = root / "corpus.jsonl"
            info = build.build_corpus(seed, [str(extra)], out)
            self.assertGreaterEqual(info["documents"], 2)
            self.assertGreater(info["chars"], 0)
            self.assertEqual(info["path"], str(out))
            self.assertTrue(out.read_text(encoding="utf-8").strip())

    def test_path_label_handles_external_paths(self):
        self.assertEqual(build.path_label(Path("/tmp/outside/model")), "/tmp/outside/model")


if __name__ == "__main__":
    unittest.main()
