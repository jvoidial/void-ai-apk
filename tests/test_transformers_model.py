"""Tests for the Transformers-compatible VOIDASI GPT export."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "voidai-gpt"))
sys.path.insert(0, str(ROOT / "scripts"))

try:
    import torch
    import transformers  # noqa: F401
except ImportError:
    torch = None

if torch is not None:
    from model import GPT, GPTConfig
    from transformers_model import VoidAIConfig, VoidAIForCausalLM


CONFIG = {
    "vocab_size": 260,
    "block_size": 32,
    "n_layer": 2,
    "n_head": 2,
    "n_embd": 32,
    "dropout": 0.0,
    "bias": False,
    "use_rope": True,
    "use_swiglu": True,
    "tie_embeddings": True,
}


@unittest.skipIf(torch is None, "torch and transformers are not installed")
class TransformersModelTests(unittest.TestCase):
    def test_architecture_matches_training_model(self):
        torch.manual_seed(7)
        training = GPT(GPTConfig(**CONFIG))
        exported = VoidAIForCausalLM(VoidAIConfig(**CONFIG))
        missing, unexpected = exported.load_state_dict(training.state_dict(), strict=False)
        self.assertEqual(missing, [])
        self.assertEqual(unexpected, [])
        ids = torch.tensor([[1, 2, 3, 4, 5]])
        with torch.no_grad():
            training_logits = training(ids)[0]
            exported_logits = exported(ids).logits
        self.assertLess(float((training_logits - exported_logits).abs().max()), 1e-5)

    def test_forward_loss_and_save_reload(self):
        model = VoidAIForCausalLM(VoidAIConfig(**CONFIG))
        ids = torch.tensor([[1, 2, 3, 4, 5]])
        output = model(ids, labels=ids)
        self.assertEqual(tuple(output.logits.shape), (1, 5, 260))
        self.assertIsNotNone(output.loss)
        with tempfile.TemporaryDirectory() as tmp:
            model.save_pretrained(tmp, safe_serialization=True)
            from transformers import AutoConfig, AutoModelForCausalLM

            config = AutoConfig.from_pretrained(tmp, trust_remote_code=True)
            self.assertEqual(config.model_type, "voidai")
            reloaded = AutoModelForCausalLM.from_pretrained(tmp, trust_remote_code=True)
            with torch.no_grad():
                expected = model(ids).logits
                actual = reloaded(ids).logits
            self.assertLess(float((expected - actual).abs().max()), 1e-5)

    def test_byte_tokenizer_round_trips_utf8(self):
        from export_hf_model import byte_tokenizer

        tokenizer = byte_tokenizer()
        text = "VOIDASI: café — 你好"
        ids = tokenizer.encode(text, add_special_tokens=False)
        self.assertEqual(ids, list(text.encode("utf-8")))
        self.assertEqual(tokenizer.decode(ids), text)

    def test_export_script_writes_verified_model(self):
        from export_hf_model import main as export_main

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "model"
            code = export_main([
                "--config", str(ROOT / "voidai-gpt" / "configs" / "tiny.json"),
                "--out-dir", str(out),
                "--smoke-train-steps", "2",
                "--smoke-block-size", "16",
                "--smoke-batch-size", "2",
            ])
            self.assertEqual(code, 0)
            self.assertTrue((out / "model.safetensors").is_file())
            self.assertTrue((out / "transformers_model.py").is_file())
            verification = json.loads((out / "verification.json").read_text(encoding="utf-8"))
            self.assertTrue(verification["ok"])
            self.assertEqual(verification["model_type"], "voidai")

    def test_checkpoint_conversion_uses_saved_config(self):
        from export_hf_model import main as export_main

        training = GPT(GPTConfig(**CONFIG))
        with tempfile.TemporaryDirectory() as tmp:
            checkpoint = Path(tmp) / "ckpt.pt"
            torch.save({"model": training.state_dict(), "config": CONFIG}, checkpoint)
            out = Path(tmp) / "model"
            code = export_main([
                "--checkpoint", str(checkpoint),
                "--out-dir", str(out),
            ])
            self.assertEqual(code, 0)
            config = json.loads((out / "config.json").read_text(encoding="utf-8"))
            self.assertEqual(config["n_layer"], CONFIG["n_layer"])
            verification = json.loads((out / "verification.json").read_text(encoding="utf-8"))
            self.assertTrue(verification["ok"])


if __name__ == "__main__":
    unittest.main()
