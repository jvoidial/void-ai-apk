"""Hugging Face repo ids in docs must name repos that exist or are real targets.

The check is offline: it pins the specific ids that were wrong so they cannot
come back, rather than querying the Hub during a test run.
"""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT_SUFFIXES = (".md", ".yml", ".yaml", ".py", ".sh", ".toml", ".json")


def corpus():
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        if any(part in {".git", "node_modules", "__pycache__", "downloads"} for part in path.parts):
            continue
        if path.name == Path(__file__).name:
            continue  # this file names the bad ids on purpose
        try:
            yield path, path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue


class RepoReferenceTest(unittest.TestCase):
    def test_no_reference_to_the_nonexistent_astra_8b_repo(self):
        # The merged 8B model is published as VOIDASI/voidasi-gpt-8b.
        for path, text in corpus():
            self.assertNotIn("VOIDASI/voidasi-astra-8b", text, str(path))

    def test_glp_vectors_use_one_repo_name(self):
        # glp-qwen3-0.6b is the published sibling, so 8B is glp-qwen3-8b.
        for path, text in corpus():
            self.assertNotIn("VOIDASI/glp-voidasi-", text, str(path))

    def test_local_build_paths_may_keep_the_old_name(self):
        # A local dist directory is not a Hub repo id and is left alone.
        route = ROOT / "docs" / "8B_PRODUCTION_ROUTES.md"
        if route.exists():
            self.assertIn("dist/voidasi-astra-8b", route.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
