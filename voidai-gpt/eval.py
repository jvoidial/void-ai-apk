"""Evaluate VOIDAI GPT: perplexity and behaviour prompts."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import torch

from model import GPT, GPTConfig
from tokenizer import ByteTokenizer, load_tokenizer


def load_model(ckpt_path: str, device: str):
    checkpoint = torch.load(ckpt_path, map_location=device, weights_only=False)
    model = GPT(GPTConfig(**checkpoint["config"]))
    model.load_state_dict(checkpoint["model"])
    model.to(device).eval()
    return model


def perplexity(model, data_path: Path, block_size: int, batch_size: int, device: str, iters: int) -> float:
    data = np.memmap(data_path, dtype=np.uint16, mode="r")
    if len(data) <= block_size + 1:
        return float("nan")
    losses = []
    with torch.no_grad():
        for _ in range(iters):
            ix = torch.randint(len(data) - block_size - 1, (batch_size,))
            x = torch.stack([torch.from_numpy(data[i:i + block_size].astype(np.int64)) for i in ix]).to(device)
            y = torch.stack([torch.from_numpy(data[i + 1:i + 1 + block_size].astype(np.int64)) for i in ix]).to(device)
            _, loss = model(x, y)
            losses.append(loss.item())
    return math.exp(sum(losses) / len(losses))


def main():
    parser = argparse.ArgumentParser(description="Evaluate VOIDAI GPT")
    parser.add_argument("--ckpt", required=True)
    parser.add_argument("--prompts", default=None)
    parser.add_argument("--data-dir", default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--max-new-tokens", type=int, default=80)
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--tokenizer", default=None)
    args = parser.parse_args()

    device = args.device
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    model = load_model(args.ckpt, device)
    tokenizer = load_tokenizer(args.tokenizer) if args.tokenizer else ByteTokenizer()
    result = {"checkpoint": args.ckpt, "device": device}
    if args.data_dir:
        data_dir = Path(args.data_dir)
        val = data_dir / "val.bin"
        if not val.exists() or not val.stat().st_size or val.stat().st_size // 2 <= model.config.block_size + 1:
            val = data_dir / "train.bin"
        result["perplexity"] = perplexity(model, val, model.config.block_size, 4, device, 10)
    if args.prompts:
        rows = []
        for line in Path(args.prompts).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            prompt = item.get("prompt") or item.get("text") or ""
            idx = torch.tensor([tokenizer.encode(prompt)], dtype=torch.long, device=device)
            out = model.generate(idx, args.max_new_tokens, temperature=args.temperature, top_k=40, top_p=0.95)
            rows.append({"prompt": prompt, "response": tokenizer.decode(out[0].tolist())})
        result["prompts"] = rows
    text = json.dumps(result, indent=2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
