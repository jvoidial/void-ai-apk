"""The free Colab notebook must match the trainer, the publisher and the corpus."""

import json
import re
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "VOIDASI-8B-COLAB-FREE.ipynb"


class ColabFreeNotebookTests(TestCase):
    def setUp(self):
        self.notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
        self.code = ["".join(cell["source"]) for cell in self.notebook["cells"] if cell["cell_type"] == "code"]
        self.text = "\n".join("".join(cell["source"]) for cell in self.notebook["cells"])

    def test_code_cells_compile(self):
        for index, source in enumerate(self.code):
            compile(source, "cell-%d" % index, "exec")

    def test_it_runs_the_maintained_free_gpu_recipe(self):
        script = ROOT / "scripts" / "free_8b_qlora.sh"
        self.assertTrue(script.is_file())
        self.assertIn("free_8b_qlora.sh", self.text)

    def test_it_leaves_sequence_length_to_the_card(self):
        script = (ROOT / "scripts" / "free_8b_qlora.sh").read_text(encoding="utf-8")
        self.assertIn("VRAM_MIB", script)
        self.assertNotIn("--max-seq-length", self.text)

    def test_it_passes_the_downloaded_splits_to_the_script(self):
        for name in ('"TRAIN"', '"VAL"'):
            self.assertIn(name, self.text)
        self.assertIn('DATA / "train.jsonl"', self.text)

    def test_every_flag_it_passes_is_a_flag_the_trainer_accepts(self):
        trainer = (ROOT / "training" / "train_qlora.py").read_text(encoding="utf-8")
        accepted = set(re.findall(r'add_argument\(\s*"(--[a-z0-9-]+)"', trainer))
        passed = set(re.findall(r'"( --)?(--[a-z0-9-]+)"', self.text))
        used = {flag for _lead, flag in passed if flag.startswith("--")}
        unknown = {flag for flag in used if flag not in accepted} - {"--query-gpu", "--format", "--depth", "--short"}
        self.assertEqual(set(), unknown, "notebook passes flags the trainer does not have")

    def test_it_does_not_merge_on_a_free_session(self):
        self.assertNotIn("--merge", self.text)

    def test_it_uses_the_published_dataset_and_checks_the_manifest(self):
        publisher = (ROOT / "scripts" / "publish_curriculum.py").read_text(encoding="utf-8")
        published = re.search(r'--repo", default="([^"]+)"', publisher).group(1)
        self.assertIn(published, self.text)
        self.assertIn('manifest["splits"]', self.text)

    def test_it_installs_the_pinned_training_requirements(self):
        self.assertTrue((ROOT / "training" / "requirements.txt").is_file())
        self.assertIn("training\" / \"requirements.txt\"", self.text)

    def test_it_never_embeds_a_token(self):
        self.assertIsNone(re.search(r"hf_[A-Za-z0-9]{20,}", self.text))
        self.assertIn("getpass", self.text)

    def test_the_boundary_is_stated(self):
        self.assertIn("not a frontier model", self.text)

    def test_it_targets_a_free_t4(self):
        self.assertEqual("T4", self.notebook["metadata"]["colab"]["gpuType"])
        self.assertIn("T4 GPU", self.text)
