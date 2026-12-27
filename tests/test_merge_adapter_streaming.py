import importlib.util
import tempfile
import unittest
from pathlib import Path

try:
    import torch
    from safetensors.torch import load_file, save_file
except ModuleNotFoundError as exc:
    raise unittest.SkipTest("torch and safetensors are optional merge extras") from exc

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "merge_adapter_streaming", ROOT / "scripts" / "merge_adapter_streaming.py"
)
merge = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(merge)


class MergeAdapterTests(unittest.TestCase):
    def test_base_key_strips_peft_prefix(self):
        self.assertEqual(
            merge.base_key("base_model.model.model.layers.0.self_attn.q_proj"),
            "model.layers.0.self_attn.q_proj.weight",
        )
        self.assertEqual(
            merge.base_key("model.layers.0.self_attn.q_proj"),
            "model.layers.0.self_attn.q_proj.weight",
        )

    def test_merge_tensor_applies_lora_scaling(self):
        weight = torch.tensor([[1.0, 2.0], [3.0, 4.0]], dtype=torch.float32)
        a = torch.tensor([[1.0, 0.0]], dtype=torch.float32)
        b = torch.tensor([[1.0], [2.0]], dtype=torch.float32)
        merged = merge.merge_tensor(weight, a, b, 2.0)
        expected = torch.tensor([[3.0, 2.0], [7.0, 4.0]], dtype=torch.float32)
        self.assertTrue(torch.equal(merged, expected))

    def test_merge_tensor_rejects_shape_mismatch(self):
        with self.assertRaises(ValueError):
            merge.merge_tensor(
                torch.zeros(2, 2),
                torch.zeros(1, 3),
                torch.zeros(2, 1),
                1.0,
            )

    def test_adapter_pairs_and_shard_merge(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            adapter_path = root / "adapter_model.safetensors"
            save_file(
                {
                    "base_model.model.model.layers.0.self_attn.q_proj.lora_A.weight": torch.tensor([[1.0, 0.0]]),
                    "base_model.model.model.layers.0.self_attn.q_proj.lora_B.weight": torch.tensor([[1.0], [2.0]]),
                    "base_model.model.model.layers.0.self_attn.q_proj.lora_A.default.weight": torch.tensor([[9.0, 9.0]]),
                },
                str(adapter_path),
            )
            pairs = merge.adapter_pairs(adapter_path)
            self.assertEqual(len(pairs), 1)
            self.assertEqual(
                list(pairs)[0],
                "base_model.model.model.layers.0.self_attn.q_proj",
            )

            base_path = root / "base.safetensors"
            save_file(
                {
                    "model.layers.0.self_attn.q_proj.weight": torch.tensor([[1.0, 2.0], [3.0, 4.0]]),
                    "model.embed_tokens.weight": torch.tensor([[1.0, 1.0]]),
                },
                str(base_path),
            )
            output = root / "merged.safetensors"
            keyed = {merge.base_key(name): value for name, value in pairs.items()}
            merged = merge.merge_shard(base_path, output, keyed, 2.0)
            self.assertEqual(merged, 1)
            tensors = load_file(str(output))
            self.assertTrue(
                torch.equal(
                    tensors["model.layers.0.self_attn.q_proj.weight"],
                    torch.tensor([[3.0, 2.0], [7.0, 4.0]]),
                )
            )
            self.assertTrue(
                torch.equal(tensors["model.embed_tokens.weight"], torch.tensor([[1.0, 1.0]]))
            )


if __name__ == "__main__":
    unittest.main()
