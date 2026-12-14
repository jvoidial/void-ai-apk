#!/usr/bin/env python3
"""Export a VOIDASI GPT checkpoint as a standard Transformers model.

The output can be loaded with:

    AutoConfig.from_pretrained(path, trust_remote_code=True)
    AutoModelForCausalLM.from_pretrained(path, trust_remote_code=True)
    AutoTokenizer.from_pretrained(path)

The exporter writes the custom model code next to the weights, saves a
byte-level tokenizer with vocabulary 260, and verifies the reloaded model
against the in-memory model before reporting success.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "voidai-gpt"))


def _require_torch():
    try:
        import torch
    except ImportError as exc:
        raise SystemExit(
            "torch is required: pip install -r voidai-gpt/requirements-transformers.txt"
        ) from exc
    return torch


def bytes_to_unicode():
    bs = list(range(ord("!"), ord("~") + 1)) + list(range(ord("¡"), ord("¬") + 1))
    bs += list(range(ord("®"), ord("ÿ") + 1))
    cs = bs[:]
    n = 0
    for byte in range(2**8):
        if byte not in bs:
            bs.append(byte)
            cs.append(2**8 + n)
            n += 1
    return dict(zip(bs, [chr(code) for code in cs]))


def byte_tokenizer(max_length=128):
    from tokenizers import Tokenizer, decoders, models, pre_tokenizers
    from transformers import PreTrainedTokenizerFast

    alphabet = pre_tokenizers.ByteLevel.alphabet()
    unicode_to_byte = {char: byte for byte, char in bytes_to_unicode().items()}
    vocab = {char: unicode_to_byte[char] for char in alphabet}
    for index, token in enumerate(("<|eos|>", "<|bos|>", "<|pad|>", "<|unk|>"), start=256):
        vocab[token] = index
    backend = Tokenizer(models.BPE(vocab=vocab, merges=[], unk_token="<|unk|>"))
    backend.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    backend.decoder = decoders.ByteLevel()
    return PreTrainedTokenizerFast(
        tokenizer_object=backend,
        bos_token="<|bos|>",
        eos_token="<|eos|>",
        pad_token="<|pad|>",
        unk_token="<|unk|>",
        model_max_length=max_length,
    )


def load_config(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def build_model(config_dict, seed=1337):
    import torch
    from transformers_model import VoidAIConfig, VoidAIForCausalLM

    torch.manual_seed(seed)
    config = VoidAIConfig(**config_dict)
    config.architectures = ["VoidAIForCausalLM"]
    config.auto_map = {
        "AutoConfig": "transformers_model.VoidAIConfig",
        "AutoModelForCausalLM": "transformers_model.VoidAIForCausalLM",
    }
    return VoidAIForCausalLM(config)


def load_checkpoint(path):
    import torch

    data = torch.load(path, map_location="cpu")
    if not isinstance(data, dict):
        raise SystemExit("checkpoint is not a dictionary")
    return data


def apply_checkpoint(data, model):
    state = data.get("model") or data.get("state_dict") or data
    if not isinstance(state, dict):
        raise SystemExit("checkpoint does not contain a state dict")
    state = {key.removeprefix("module."): value for key, value in state.items()}
    missing, unexpected = model.load_state_dict(state, strict=False)
    if missing or unexpected:
        raise SystemExit(
            "checkpoint keys do not match: missing=%s unexpected=%s"
            % (missing[:5], unexpected[:5])
        )


def smoke_train(model, tokenizer, text_path, steps, block_size, batch_size, learning_rate):
    import torch

    text = Path(text_path).read_text(encoding="utf-8")
    ids = tokenizer.encode(text, add_special_tokens=False)
    if len(ids) <= block_size + 1:
        raise SystemExit("smoke corpus is too small for the block size")
    data = torch.tensor(ids, dtype=torch.long)
    model.train()
    optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate)
    first_loss = None
    last_loss = None
    for step in range(max(1, steps)):
        starts = torch.randint(0, len(data) - block_size - 1, (batch_size,))
        x = torch.stack([data[i:i + block_size] for i in starts])
        y = torch.stack([data[i + 1:i + 1 + block_size] for i in starts])
        loss = model(x, labels=y).loss
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        optimizer.step()
        last_loss = float(loss.item())
        if first_loss is None:
            first_loss = last_loss
        if (step + 1) % 10 == 0 or step == 0:
            print("smoke step %d loss %.4f" % (step + 1, last_loss))
    model.eval()
    return {"steps": steps, "first_loss": first_loss, "last_loss": last_loss}


def verify(out_dir, original_model, tokenizer):
    import torch
    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer

    config = AutoConfig.from_pretrained(out_dir, trust_remote_code=True)
    reloaded = AutoModelForCausalLM.from_pretrained(out_dir, trust_remote_code=True)
    loaded_tokenizer = AutoTokenizer.from_pretrained(out_dir)
    ids = torch.tensor([tokenizer.encode("VOIDAI is", add_special_tokens=False)])
    with torch.no_grad():
        original_logits = original_model(ids).logits
        reloaded_logits = reloaded(ids).logits
    max_diff = float((original_logits - reloaded_logits).abs().max().item())
    generated = reloaded.generate(
        ids,
        max_new_tokens=16,
        do_sample=False,
        pad_token_id=loaded_tokenizer.pad_token_id,
        eos_token_id=loaded_tokenizer.eos_token_id,
    )
    text = loaded_tokenizer.decode(generated[0], skip_special_tokens=True)
    result = {
        "ok": max_diff < 1e-4 and config.model_type == "voidai",
        "model_type": config.model_type,
        "parameters": sum(p.numel() for p in reloaded.parameters()),
        "max_logit_diff": max_diff,
        "generated": text,
        "files": sorted(path.name for path in Path(out_dir).iterdir()),
    }
    (Path(out_dir) / "verification.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    if not result["ok"]:
        raise SystemExit("Transformers reload verification failed: %s" % result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", default=None,
                        help="optional voidai-gpt .pt checkpoint to convert")
    parser.add_argument("--config", default=None,
                        help="config JSON; defaults to the checkpoint config or tiny.json")
    parser.add_argument("--out-dir", default="dist/voidasi-transformers")
    parser.add_argument("--seed", type=int, default=1337)
    parser.add_argument("--smoke-train-steps", type=int, default=0,
                        help="train the tiny model before export; 0 skips training")
    parser.add_argument("--smoke-corpus", default="voidai-gpt/data/sample.txt")
    parser.add_argument("--smoke-block-size", type=int, default=64)
    parser.add_argument("--smoke-batch-size", type=int, default=4)
    parser.add_argument("--smoke-learning-rate", type=float, default=3e-4)
    parser.add_argument("--no-verify", action="store_true")
    args = parser.parse_args(argv)

    _require_torch()
    from transformers_model import VoidAIForCausalLM  # noqa: F401

    checkpoint_data = load_checkpoint(args.checkpoint) if args.checkpoint else None
    config_dict = load_config(args.config) if args.config else None
    if config_dict is None and checkpoint_data:
        config_dict = checkpoint_data.get("config")
    if config_dict is None:
        config_dict = load_config("voidai-gpt/configs/tiny.json")
    model = build_model(config_dict, seed=args.seed)
    if checkpoint_data:
        apply_checkpoint(checkpoint_data, model)
    tokenizer = byte_tokenizer(max_length=100000)

    train_result = None
    if args.smoke_train_steps:
        train_result = smoke_train(
            model, tokenizer, args.smoke_corpus, args.smoke_train_steps,
            args.smoke_block_size, args.smoke_batch_size, args.smoke_learning_rate,
        )

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(out_dir, safe_serialization=True)
    tokenizer.save_pretrained(out_dir)
    shutil.copy2(ROOT / "voidai-gpt" / "transformers_model.py", out_dir / "transformers_model.py")

    readme = """---
library_name: transformers
pipeline_tag: text-generation
license: gpl-2.0
---

# VOIDASI GPT Transformers checkpoint

This is a Transformers-compatible export of the VOIDASI GPT decoder
architecture (RoPE, RMSNorm, SwiGLU, tied embeddings).

```python
from transformers import AutoModelForCausalLM, AutoTokenizer

model = AutoModelForCausalLM.from_pretrained("PATH", trust_remote_code=True)
tokenizer = AutoTokenizer.from_pretrained("PATH")
```

The checkpoint is a pipeline verification artifact unless it was trained on a
reviewed corpus. It is not a claim of sentience or general intelligence.
"""
    (out_dir / "README.md").write_text(readme, encoding="utf-8")

    verification = None
    if not args.no_verify:
        verification = verify(out_dir, model, tokenizer)

    manifest = {
        "ok": True,
        "out_dir": str(out_dir),
        "checkpoint": str(args.checkpoint) if args.checkpoint else None,
        "config": config_dict,
        "parameters": sum(p.numel() for p in model.parameters()),
        "train": train_result,
        "verification": verification,
    }
    (out_dir / "export-manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
