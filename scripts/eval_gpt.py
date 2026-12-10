#!/usr/bin/env python3
"""Evaluate a VOIDAI GPT checkpoint: perplexity, generation, and sampling.

This is a scalable evaluation harness. The same checks run on a CPU tiny
checkpoint or a GPU 1B checkpoint. It does not claim model quality from a tiny
demo run.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "voidai-gpt"))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from model import GPT, GPTConfig  # noqa: E402
from tokenizer import ByteTokenizer, load_tokenizer  # noqa: E402

DEFAULT_PROMPTS = (
    "VOIDAI is",
    "The PHB layer is",
    "A good forecast states",
    "Write a Python function that returns 7 squared:",
    "What is the scientific method?",
    "Alice should answer",
)


def load_model(ckpt_path: str, device: str):
    checkpoint = torch.load(ckpt_path, map_location=device, weights_only=False)
    model = GPT(GPTConfig(**checkpoint["config"]))
    model.load_state_dict(checkpoint["model"])
    model.to(device).eval()
    return model, checkpoint


def perplexity(model, data_path: Path, batch_size: int, device: str, iters: int) -> float:
    data = np.memmap(data_path, dtype=np.uint16, mode="r")
    block = model.config.block_size
    if len(data) <= block + 1:
        return float("nan")
    losses = []
    with torch.no_grad():
        for _ in range(iters):
            ix = torch.randint(len(data) - block - 1, (batch_size,))
            x = torch.stack([
                torch.from_numpy(data[i:i + block].astype(np.int64)) for i in ix
            ]).to(device)
            y = torch.stack([
                torch.from_numpy(data[i + 1:i + 1 + block].astype(np.int64)) for i in ix
            ]).to(device)
            _, loss = model(x, y)
            losses.append(loss.item())
    return math.exp(sum(losses) / len(losses))


def generate(model, tokenizer, prompt, max_new_tokens, temperature, seed, device):
    torch.manual_seed(seed)
    prompt_ids = tokenizer.encode(prompt)
    idx = torch.tensor([prompt_ids], dtype=torch.long, device=device)
    started = time.time()
    out = model.generate(
        idx, max_new_tokens, temperature=temperature, top_k=40, top_p=0.95
    )
    elapsed = time.time() - started
    ids = out[0].tolist()
    new_tokens = max(0, len(ids) - len(prompt_ids))
    return {
        "prompt": prompt,
        "seed": seed,
        "temperature": temperature,
        "response": tokenizer.decode(ids),
        "tokens": len(ids),
        "new_tokens": new_tokens,
        "latency_s": round(elapsed, 4),
        "tokens_per_second": round(new_tokens / elapsed, 2) if elapsed else 0.0,
        "has_eos": getattr(tokenizer, "eos_token_id", None) in ids,
    }


def evaluate(args):
    device = args.device
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    model, checkpoint = load_model(args.ckpt, device)
    tokenizer = load_tokenizer(args.tokenizer) if args.tokenizer else ByteTokenizer()

    result = {
        "checkpoint": str(Path(args.ckpt).resolve()),
        "device": device,
        "parameters": model.num_parameters(),
        "non_embedding_parameters": model.num_parameters(non_embedding=True),
        "config": checkpoint.get("config", {}),
        "step": checkpoint.get("step"),
    }

    if args.data_dir:
        data_dir = Path(args.data_dir)
        val = data_dir / "val.bin"
        if not val.exists() or val.stat().st_size // 2 <= model.config.block_size + 1:
            val = data_dir / "train.bin"
        result["perplexity"] = round(perplexity(
            model, val, args.perplexity_batch, device, args.perplexity_iters
        ), 6)

    prompts = list(DEFAULT_PROMPTS)
    if args.prompts:
        prompts = [
            line.strip() for line in Path(args.prompts).read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

    generations = []
    for prompt in prompts:
        generations.append(generate(
            model, tokenizer, prompt, args.max_new_tokens, args.temperature,
            args.seed, device,
        ))
    result["generations"] = generations

    first = generations[0]
    repeat = generate(
        model, tokenizer, first["prompt"], args.max_new_tokens,
        args.temperature, args.seed, device,
    )
    result["deterministic"] = repeat["response"] == first["response"]

    temperatures = [float(value) for value in args.temperatures.split(",") if value.strip()]
    monte_carlo = []
    for temperature in temperatures:
        rows = [
            generate(
                model, tokenizer, args.mc_prompt, args.max_new_tokens,
                temperature, seed, device,
            )
            for seed in range(1, args.mc_seeds + 1)
        ]
        responses = [row["response"] for row in rows]
        unique = len(set(responses))
        monte_carlo.append({
            "temperature": temperature,
            "seeds": len(rows),
            "unique": unique,
            "unique_ratio": round(unique / len(rows), 4),
            "mean_new_tokens": round(sum(row["new_tokens"] for row in rows) / len(rows), 2),
            "mean_latency_s": round(sum(row["latency_s"] for row in rows) / len(rows), 4),
            "eos_rate": round(sum(1 for row in rows if row["has_eos"]) / len(rows), 4),
        })
    result["monte_carlo"] = monte_carlo

    checks = {
        "parameters_positive": result["parameters"] > 0,
        "generation_non_empty": all(row["response"].strip() for row in generations),
        "deterministic": result["deterministic"],
        "monte_carlo_ran": all(row["seeds"] == args.mc_seeds for row in monte_carlo),
        "perplexity_finite": (
            "perplexity" not in result
            or (math.isfinite(result["perplexity"]) and result["perplexity"] > 0)
        ),
    }
    result["checks"] = checks
    result["ok"] = all(checks.values())
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ckpt", required=True)
    parser.add_argument("--tokenizer", default=None)
    parser.add_argument("--data-dir", default=None)
    parser.add_argument("--prompts", default=None)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--max-new-tokens", type=int, default=32)
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--seed", type=int, default=1337)
    parser.add_argument("--mc-prompt", default="VOIDAI is")
    parser.add_argument("--mc-seeds", type=int, default=5)
    parser.add_argument("--temperatures", default="0.2,0.7,1.0")
    parser.add_argument("--perplexity-iters", type=int, default=10)
    parser.add_argument("--perplexity-batch", type=int, default=4)
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)

    result = evaluate(args)
    text = json.dumps(result, indent=2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
    print(text)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
