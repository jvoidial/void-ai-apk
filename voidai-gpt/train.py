"""Train VOIDAI GPT from scratch or continue pretraining."""

from __future__ import annotations

import argparse
import json
import math
import os
import time
from contextlib import nullcontext
from pathlib import Path

import numpy as np
import torch

from model import GPT, GPTConfig
from tokenizer import load_tokenizer


def load_config(path: str, data_dir: Path, overrides: dict) -> GPTConfig:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    meta = json.loads((data_dir / "meta.json").read_text(encoding="utf-8"))
    raw["vocab_size"] = int(meta["vocab_size"])
    raw.update({k: v for k, v in overrides.items() if v is not None})
    return GPTConfig(**raw)


def get_batch(data: np.memmap, block_size: int, batch_size: int, device: str):
    if len(data) <= block_size + 1:
        raise SystemExit("dataset is too small for the configured block_size")
    ix = torch.randint(len(data) - block_size - 1, (batch_size,))
    x = torch.stack([torch.from_numpy(data[i:i + block_size].astype(np.int64)) for i in ix])
    y = torch.stack([torch.from_numpy(data[i + 1:i + 1 + block_size].astype(np.int64)) for i in ix])
    if device.startswith("cuda"):
        x = x.pin_memory().to(device, non_blocking=True)
        y = y.pin_memory().to(device, non_blocking=True)
    else:
        x, y = x.to(device), y.to(device)
    return x, y


@torch.no_grad()
def estimate_loss(model, splits, block_size, batch_size, device, eval_iters):
    model.eval()
    out = {}
    for name, data in splits.items():
        losses = torch.zeros(eval_iters)
        for k in range(eval_iters):
            x, y = get_batch(data, block_size, batch_size, device)
            _, loss = model(x, y)
            losses[k] = loss.item()
        out[name] = losses.mean().item()
    model.train()
    return out


def lr_at(step: int, max_steps: int, learning_rate: float, min_lr: float, warmup: int) -> float:
    if warmup > 0 and step < warmup:
        return learning_rate * (step + 1) / warmup
    if step >= max_steps:
        return min_lr
    ratio = (step - warmup) / max(1, max_steps - warmup)
    coeff = 0.5 * (1.0 + math.cos(math.pi * ratio))
    return min_lr + coeff * (learning_rate - min_lr)


def main():
    parser = argparse.ArgumentParser(description="Train VOIDAI GPT")
    parser.add_argument("--config", required=True)
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--max-steps", type=int, default=1000)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--grad-accum", type=int, default=1)
    parser.add_argument("--learning-rate", type=float, default=3e-4)
    parser.add_argument("--min-lr", type=float, default=3e-5)
    parser.add_argument("--warmup", type=int, default=50)
    parser.add_argument("--weight-decay", type=float, default=0.1)
    parser.add_argument("--grad-clip", type=float, default=1.0)
    parser.add_argument("--eval-interval", type=int, default=100)
    parser.add_argument("--eval-iters", type=int, default=20)
    parser.add_argument("--log-interval", type=int, default=10)
    parser.add_argument("--save-interval", type=int, default=500)
    parser.add_argument("--seed", type=int, default=1337)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--dtype", choices=["float32", "bfloat16", "float16"], default="float32")
    parser.add_argument("--block-size", type=int, default=None)
    parser.add_argument("--n-layer", type=int, default=None)
    parser.add_argument("--n-head", type=int, default=None)
    parser.add_argument("--n-embd", type=int, default=None)
    parser.add_argument("--resume", default=None)
    parser.add_argument("--compile", action="store_true")
    parser.add_argument("--sample", default=None)
    parser.add_argument("--sample-tokens", type=int, default=80)
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    device = args.device
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    device_type = "cuda" if device.startswith("cuda") else "cpu"
    if device_type == "cpu":
        torch.set_num_threads(max(1, min(8, os.cpu_count() or 1)))

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    overrides = {
        "block_size": args.block_size,
        "n_layer": args.n_layer,
        "n_head": args.n_head,
        "n_embd": args.n_embd,
    }
    config = load_config(args.config, data_dir, overrides)
    if config.n_embd % config.n_head != 0:
        raise SystemExit("n_embd must be divisible by n_head")

    train_data = np.memmap(data_dir / "train.bin", dtype=np.uint16, mode="r")
    val_path = data_dir / "val.bin"
    val_data = np.memmap(val_path, dtype=np.uint16, mode="r") if val_path.exists() and val_path.stat().st_size else train_data
    if len(val_data) <= config.block_size + 1:
        val_data = train_data
    splits = {"train": train_data, "val": val_data}

    model = GPT(config).to(device)
    optimizer = model.configure_optimizers(args.weight_decay, args.learning_rate, (0.9, 0.95), device_type)
    scaler = torch.amp.GradScaler(device_type, enabled=(args.dtype == "float16" and device_type == "cuda"))
    start_step = 0
    if args.resume:
        checkpoint = torch.load(args.resume, map_location=device, weights_only=False)
        model.load_state_dict(checkpoint["model"])
        if "optimizer" in checkpoint:
            optimizer.load_state_dict(checkpoint["optimizer"])
        start_step = int(checkpoint.get("step", 0))
        print(f"resumed {args.resume} at step {start_step}")
    if args.compile and hasattr(torch, "compile"):
        model = torch.compile(model)

    print(json.dumps({
        "device": device,
        "dtype": args.dtype,
        "parameters": model.num_parameters(),
        "non_embedding_parameters": model.num_parameters(non_embedding=True),
        "config": config.to_dict(),
        "train_tokens": len(train_data),
        "val_tokens": len(val_data),
    }, indent=2))

    autocast = (
        torch.autocast(device_type=device_type, dtype=torch.bfloat16 if args.dtype == "bfloat16" else torch.float16)
        if device_type == "cuda" and args.dtype != "float32" else nullcontext()
    )
    model.train()
    optimizer.zero_grad(set_to_none=True)
    t0 = time.time()
    for step in range(start_step, args.max_steps):
        lr = lr_at(step, args.max_steps, args.learning_rate, args.min_lr, args.warmup)
        for group in optimizer.param_groups:
            group["lr"] = lr
        if step % args.eval_interval == 0:
            losses = estimate_loss(model, splits, config.block_size, args.batch_size, device, args.eval_iters)
            print(f"step {step}: train {losses['train']:.4f} val {losses['val']:.4f} lr {lr:.2e}")
        for _ in range(args.grad_accum):
            x, y = get_batch(train_data, config.block_size, args.batch_size, device)
            with autocast:
                _, loss = model(x, y)
            loss = loss / args.grad_accum
            scaler.scale(loss).backward()
        if args.grad_clip > 0:
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), args.grad_clip)
        scaler.step(optimizer)
        scaler.update()
        optimizer.zero_grad(set_to_none=True)
        if step % args.log_interval == 0:
            dt = time.time() - t0
            print(f"step {step}: loss {loss.item() * args.grad_accum:.4f} lr {lr:.2e} {dt:.1f}s")
        if args.save_interval > 0 and step > 0 and step % args.save_interval == 0:
            save_checkpoint(out_dir, model, optimizer, config, step, args)

    save_checkpoint(out_dir, model, optimizer, config, args.max_steps, args)
    if args.sample:
        tokenizer = load_tokenizer(data_dir / "tokenizer.json")
        ids = tokenizer.encode(args.sample)
        idx = torch.tensor([ids], dtype=torch.long, device=device)
        out = model.generate(idx, args.sample_tokens, temperature=0.8, top_k=40)
        print("\n--- sample ---")
        print(tokenizer.decode(out[0].tolist()))


def save_checkpoint(out_dir, model, optimizer, config, step, args):
    path = out_dir / "ckpt.pt"
    torch.save({
        "model": model.state_dict(),
        "optimizer": optimizer.state_dict(),
        "config": config.to_dict(),
        "step": step,
        "args": vars(args),
    }, path)
    print(f"saved {path}")


if __name__ == "__main__":
    main()
