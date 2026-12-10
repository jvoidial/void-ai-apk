import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GPT_DIR = ROOT / "voidai-gpt"
HAS_TORCH = importlib.util.find_spec("torch") is not None
HAS_NUMPY = importlib.util.find_spec("numpy") is not None


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


if HAS_TORCH:
    gpt_model = load_module("voidai_gpt_model", GPT_DIR / "model.py")
    gpt_tokenizer = load_module("voidai_gpt_tokenizer", GPT_DIR / "tokenizer.py")
else:
    gpt_model = None
    gpt_tokenizer = None


@unittest.skipUnless(HAS_TORCH, "PyTorch is not installed")
class GPTArchitectureTests(unittest.TestCase):
    def test_forward_backward_and_generate(self):
        import torch

        cfg = gpt_model.GPTConfig(
            vocab_size=64,
            block_size=16,
            n_layer=2,
            n_head=2,
            n_embd=32,
            dropout=0.0,
        )
        model = gpt_model.GPT(cfg)
        x = torch.randint(0, 64, (2, 16))
        y = torch.randint(0, 64, (2, 16))
        logits, loss = model(x, y)
        self.assertEqual(tuple(logits.shape), (2, 16, 64))
        self.assertIsNotNone(loss)
        loss.backward()
        self.assertTrue(any(p.grad is not None for p in model.parameters()))
        out = model.generate(x[:1, :4], max_new_tokens=3, temperature=1.0)
        self.assertEqual(tuple(out.shape), (1, 7))

    def test_byte_tokenizer_roundtrip(self):
        tokenizer = gpt_tokenizer.ByteTokenizer()
        text = "VOIDAI \u2713 offline mode"
        ids = tokenizer.encode(text)
        self.assertEqual(tokenizer.decode(ids), text)
        self.assertEqual(tokenizer.vocab_size, 260)


@unittest.skipUnless(HAS_TORCH and HAS_NUMPY, "PyTorch and NumPy are required")
class GPTEndToEndTests(unittest.TestCase):
    def test_prepare_and_tiny_train(self):
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / "data"
            out_dir = Path(tmp) / "out"
            subprocess.run(
                [sys.executable, str(GPT_DIR / "prepare.py"),
                 "--input", str(GPT_DIR / "data" / "sample.txt"),
                 "--out-dir", str(data_dir)],
                check=True,
                capture_output=True,
                timeout=60,
            )
            meta = json.loads((data_dir / "meta.json").read_text(encoding="utf-8"))
            self.assertGreater(meta["train_tokens"], 0)
            self.assertTrue((data_dir / "train.bin").exists())
            subprocess.run(
                [sys.executable, str(GPT_DIR / "train.py"),
                 "--config", str(GPT_DIR / "configs" / "tiny.json"),
                 "--data-dir", str(data_dir),
                 "--out-dir", str(out_dir),
                 "--max-steps", "2",
                 "--batch-size", "2",
                 "--eval-interval", "1",
                 "--eval-iters", "1",
                 "--save-interval", "0"],
                check=True,
                capture_output=True,
                timeout=180,
            )
            self.assertTrue((out_dir / "ckpt.pt").exists())

            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "eval_gpt.py"),
                 "--ckpt", str(out_dir / "ckpt.pt"),
                 "--tokenizer", str(data_dir / "tokenizer.json"),
                 "--data-dir", str(data_dir),
                 "--max-new-tokens", "8",
                 "--mc-seeds", "2"],
                check=False,
                capture_output=True,
                text=True,
                timeout=180,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertTrue(payload["ok"])
            self.assertTrue(payload["deterministic"])
            self.assertEqual(len(payload["monte_carlo"]), 3)


if __name__ == "__main__":
    unittest.main()
