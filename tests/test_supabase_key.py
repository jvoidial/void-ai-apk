"""One publishable key, in every file that carries a copy."""

import importlib.util
import shutil
import tempfile
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("sync_supabase_key", ROOT / "scripts" / "sync_supabase_key.py")
key_sync = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(key_sync)


class SupabaseKeyTests(TestCase):
    def test_the_tree_carries_one_key(self):
        self.assertEqual(0, key_sync.check())

    def test_every_copy_is_reachable(self):
        for name in key_sync.COPIES:
            self.assertTrue((ROOT / name).is_file(), name)

    def test_install_rewrites_all_copies(self):
        new = "sb_publishable_" + "Z" * 30
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in key_sync.COPIES:
                copy = root / name
                copy.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, copy)
            original = key_sync.ROOT
            key_sync.ROOT = root
            try:
                key_sync.install(new)
                keys = {key_sync.stored_key(root / name) for name in key_sync.COPIES}
            finally:
                key_sync.ROOT = original
        self.assertEqual({new}, keys)

    def test_a_management_key_is_refused(self):
        with self.assertRaises(SystemExit):
            key_sync.install("sbp_" + "a" * 40)
