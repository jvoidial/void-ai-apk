"""The dataset card config repair must be idempotent and preserve front matter."""

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "repair_hf_dataset_configs", ROOT / "scripts" / "repair_hf_dataset_configs.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class DatasetConfigTests(unittest.TestCase):
    def test_inserts_configs_once_before_front_matter_end(self):
        readme = "---\nlicense: gpl-3.0\n---\n\n# Data\n"
        block = "configs:\n- config_name: default\n"
        repaired = MODULE.add_configs(readme, block)
        self.assertIn("configs:", repaired)
        self.assertLess(repaired.index("configs:"), repaired.index("\n---"))
        self.assertEqual(MODULE.add_configs(repaired, block), repaired)

    def test_preserves_body_and_adds_front_matter_when_missing(self):
        readme = "# Data\n\nBody\n"
        repaired = MODULE.add_configs(readme, "configs:\n- config_name: default\n")
        self.assertTrue(repaired.startswith("configs:"))
        self.assertIn("# Data", repaired)

    def test_known_repositories_have_configs(self):
        for repo_id in MODULE.CONFIGS:
            with self.subTest(repo=repo_id):
                self.assertIn("config_name: default", MODULE.CONFIGS[repo_id])


if __name__ == "__main__":
    unittest.main()
