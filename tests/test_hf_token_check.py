"""The Hugging Face write-token check names the fix instead of a traceback."""

import importlib.util
import io
import os
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("check_hf_token", ROOT / "scripts" / "check_hf_token.py")
hf = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(hf)


def run(argv, token="test-token"):
    out = io.StringIO()
    env = {"HF_TOKEN": token} if token is not None else {}
    with patch.dict(os.environ, env, clear=True), redirect_stdout(out):
        code = hf.main(argv)
    return code, out.getvalue()


class TokenCheckTests(unittest.TestCase):
    def test_missing_token(self):
        code, text = run(["--repo", "space:VOIDASI/voidasi-bot"], token=None)
        self.assertEqual(code, 2)
        self.assertIn("HF_TOKEN is not set", text)
        self.assertIn("settings/tokens", text)

    def test_rejected_token(self):
        with patch.object(hf, "whoami", return_value=(401, "{}")):
            code, text = run(["--repo", "space:VOIDASI/voidasi-bot"])
        self.assertEqual(code, 2)
        self.assertIn("not accepted by the Hub (HTTP 401)", text)

    def test_write_access(self):
        with patch.object(hf, "whoami", return_value=(200, '{"name": "VOIDASI"}')), \
                patch.object(hf, "probe", return_value=(200, "{}")):
            code, text = run(["--repo", "space:VOIDASI/voidasi-bot",
                              "--repo", "dataset:VOIDASI/voidai-package"])
        self.assertEqual(code, 0, text)
        self.assertIn("every repository accepts a write", text)

    def test_read_only_token_points_at_the_secret(self):
        with patch.object(hf, "whoami", return_value=(200, '{"name": "VOIDASI"}')), \
                patch.object(hf, "probe", return_value=(401, "{}")):
            code, text = run(["--repo", "space:VOIDASI/voidasi-bot"])
        self.assertEqual(code, 2)
        self.assertIn("no write access (HTTP 401)", text)
        self.assertIn("HF_TOKEN repository secret", text)

    def test_missing_repository(self):
        with patch.object(hf, "whoami", return_value=(200, '{"name": "VOIDASI"}')), \
                patch.object(hf, "probe", return_value=(404, "{}")):
            code, text = run(["--repo", "space:VOIDASI/voidasi-production"])
        self.assertEqual(code, 2)
        self.assertIn("repository not found", text)

    def test_missing_repository_may_be_created(self):
        with patch.object(hf, "whoami", return_value=(200, '{"name": "VOIDASI"}')), \
                patch.object(hf, "probe", return_value=(404, "{}")):
            code, text = run(["--repo", "space:VOIDASI/voidasi-production", "--allow-missing"])
        self.assertEqual(code, 0, text)
        self.assertIn("will create it", text)

    def test_repo_argument_needs_a_type(self):
        with self.assertRaises(Exception):
            hf.parse_repo("VOIDASI/voidasi-bot")
        with self.assertRaises(Exception):
            hf.parse_repo("bucket:VOIDASI/voidasi-bot")


if __name__ == "__main__":
    unittest.main()
