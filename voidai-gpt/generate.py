"""Sample from a VOIDAI GPT checkpoint."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch

from model import GPT, GPTConfig
from tokenizer import ByteTokenizer, GPT2Tokenizer, load_tokenizer


def load_model(ckpt_path: str, device: str):
    checkpoint = torch.load(ckpt_path, map_location=device, weights_only=False)
    config = GPTConfig(**checkpoint["config"])
    model = GPT(config)
    model.load_state_dict(checkpoint["model"])
    model.to(device).eval()
    return model, checkpoint


def main():
    parser = argparse.ArgumentParser(description="Generate text with VOIDAI GPT")
    parser.add_argument("--ckpt", required=True)
    parser.add_argument("--prompt", default="VOIDAI is")
    parser.add_argument("--max-new-tokens", type=int, default=120)
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--top-k", type=int, default=40)
    parser.add_argument("--top-p", type=float, default=0.95)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--tokenizer", default=None, help="tokenizer.json from prepare.py")
    args = parser.parse_args()

    device = args.device
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    model, _ = load_model(args.ckpt, device)
    tokenizer = load_tokenizer(args.tokenizer) if args.tokenizer else ByteTokenizer()
    ids = tokenizer.encode(args.prompt)
    idx = torch.tensor([ids], dtype=torch.long, device=device)
    out = model.generate(
        idx,
        max_new_tokens=args.max_new_tokens,
        temperature=args.temperature,
        top_k=args.top_k,
        top_p=args.top_p,
    )
    print(tokenizer.decode(out[0].tolist()))


if __name__ == "__main__":
    main()
