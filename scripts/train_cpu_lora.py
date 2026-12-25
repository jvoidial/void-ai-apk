#!/usr/bin/env python3
"""Train a CPU LoRA adapter for the VOIDASI own-model path.

This is the CPU reference path. The production build uses QLoRA on a CUDA
runner. It fine-tunes an Apache-2.0 Qwen base instead of an OpenAI base and
merges the adapter so the published repository is a complete local model.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import torch
from datasets import Dataset
from peft import LoraConfig, TaskType, get_peft_model
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    Trainer,
    TrainingArguments,
)

ROOT = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-model", default="Qwen/Qwen3-0.6B")
    parser.add_argument("--train", default="astra/data/train.jsonl")
    parser.add_argument("--val", default="astra/data/val.jsonl")
    parser.add_argument("--output", default="dist/voidasi-gpt-0.6b")
    parser.add_argument("--max-seq-length", type=int, default=512)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--grad-accum", type=int, default=4)
    parser.add_argument("--epochs", type=float, default=1.0)
    parser.add_argument("--max-steps", type=int, default=-1)
    parser.add_argument(
        "--save-steps",
        type=int,
        default=0,
        help="Write a resumable checkpoint every N steps (0 disables).",
    )
    parser.add_argument("--learning-rate", type=float, default=1e-4)
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--alpha", type=int, default=32)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument(
        "--eval-steps",
        type=int,
        default=50,
        help="Evaluate on the validation split every N steps and keep the best checkpoint.",
    )
    parser.add_argument(
        "--allow-contamination",
        action="store_true",
        help="Proceed even if validation rows share n-grams with training rows.",
    )
    return parser.parse_args()


def load_rows(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def render(rows: list[dict], tokenizer) -> Dataset:
    records = []
    for row in rows:
        messages = row.get("messages") or []
        if not messages:
            continue
        prompt_text = tokenizer.apply_chat_template(
            messages[:-1],
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=False,
        )
        text = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=False,
            enable_thinking=False,
        )
        encoded = tokenizer(
            text,
            truncation=True,
            max_length=args.max_seq_length,
            padding=False,
        )
        prompt = tokenizer(
            prompt_text,
            truncation=True,
            max_length=args.max_seq_length,
            padding=False,
        )
        prompt_tokens = min(len(prompt["input_ids"]), len(encoded["input_ids"]))
        labels = [-100] * prompt_tokens + encoded["input_ids"][prompt_tokens:]
        records.append(
            {
                "input_ids": encoded["input_ids"],
                "attention_mask": encoded["attention_mask"],
                "labels": labels,
            }
        )
    return Dataset.from_list(records)


def collate(batch, tokenizer) -> dict:
    pad_id = tokenizer.pad_token_id
    width = max(len(item["input_ids"]) for item in batch)
    input_ids, attention_mask, labels = [], [], []
    for item in batch:
        pad = width - len(item["input_ids"])
        input_ids.append(item["input_ids"] + [pad_id] * pad)
        attention_mask.append(item["attention_mask"] + [0] * pad)
        labels.append(item["labels"] + [-100] * pad)
    return {
        "input_ids": torch.tensor(input_ids, dtype=torch.long),
        "attention_mask": torch.tensor(attention_mask, dtype=torch.long),
        "labels": torch.tensor(labels, dtype=torch.long),
    }


def main() -> int:
    global args
    args = parse_args()
    started = time.time()
    train_path = Path(args.train)
    val_path = Path(args.val)
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)

    tokenizer = AutoTokenizer.from_pretrained(args.base_model, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        trust_remote_code=True,
        dtype=torch.float32,
        device_map=None,
    )
    model.config.use_cache = False

    lora = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        r=args.rank,
        lora_alpha=args.alpha,
        lora_dropout=0.05,
        bias="none",
        target_modules=[
            "q_proj",
            "k_proj",
            "v_proj",
            "o_proj",
            "gate_proj",
            "up_proj",
            "down_proj",
        ],
    )
    model = get_peft_model(model, lora)
    model.print_trainable_parameters()

    train_rows = load_rows(train_path)
    val_rows = load_rows(val_path)

    sys.path.insert(0, str(ROOT / "python-src"))
    from voidai import contamination

    def dialogue_only(rows):
        return [
            {"messages": [m for m in row.get("messages", []) if m.get("role") != "system"]}
            for row in rows
        ]

    overlap = contamination.report(dialogue_only(train_rows), dialogue_only(val_rows))
    print(
        "contamination: %d of %d validation rows share %d-grams with training"
        % (overlap["contaminated"], overlap["val_rows"], overlap["n"])
    )
    if not overlap["clean"] and not args.allow_contamination:
        for hit in overlap["hits"][:5]:
            print("  val[%d] shares %d n-grams: %s"
                  % (hit["val_index"], hit["shared_ngrams"], hit["preview"]))
        raise SystemExit(
            "error: validation overlaps training; pass --allow-contamination to override"
        )
    train_dataset = render(train_rows, tokenizer)
    val_dataset = render(val_rows, tokenizer)
    collator = lambda batch: collate(batch, tokenizer)

    import math

    steps_per_epoch = max(
        1, math.ceil(len(train_dataset) / (args.batch_size * args.grad_accum))
    )
    total_steps = (
        args.max_steps if args.max_steps > 0 else math.ceil(args.epochs * steps_per_epoch)
    )
    warmup_steps = max(1, int(0.03 * total_steps))

    training_args = TrainingArguments(
        output_dir=str(output / "checkpoints"),
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        num_train_epochs=args.epochs,
        max_steps=args.max_steps,
        learning_rate=args.learning_rate,
        logging_steps=1,
        save_strategy="steps",
        save_steps=max(args.save_steps or args.eval_steps, 1),
        save_total_limit=2,
        eval_strategy="steps",
        eval_steps=args.eval_steps,
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        optim="adamw_torch",
        lr_scheduler_type="cosine",
        warmup_steps=warmup_steps,
        report_to=[],
        use_cpu=True,
        dataloader_num_workers=0,
        remove_unused_columns=False,
        seed=args.seed,
    )
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
        data_collator=collator,
    )
    result = trainer.train()
    adapter_dir = output / "adapter"
    model.save_pretrained(adapter_dir)
    tokenizer.save_pretrained(adapter_dir)

    merged = model.merge_and_unload()
    merged_dir = output / "merged"
    merged.save_pretrained(merged_dir, safe_serialization=True)
    tokenizer.save_pretrained(merged_dir)

    # Generate with the same chat template the rows were trained on so the
    # reported sample reflects the actual persona and prompt format.
    system_prompt = ""
    if train_rows and train_rows[0].get("messages"):
        first = train_rows[0]["messages"][0]
        if first.get("role") == "system":
            system_prompt = first.get("content", "")
    sample_messages = []
    if system_prompt:
        sample_messages.append({"role": "system", "content": system_prompt})
    sample_messages.append({"role": "user", "content": "Who are you?"})
    sample_prompt = tokenizer.apply_chat_template(
        sample_messages,
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
    )
    encoded = tokenizer(sample_prompt, return_tensors="pt")
    with torch.no_grad():
        generated = merged.generate(
            **encoded,
            max_new_tokens=80,
            do_sample=True,
            temperature=0.7,
            top_p=0.9,
            pad_token_id=tokenizer.pad_token_id,
        )
    sample = tokenizer.decode(
        generated[0][encoded["input_ids"].shape[-1]:], skip_special_tokens=True
    )

    report = {
        "base_model": args.base_model,
        "train_examples": len(train_rows),
        "val_examples": len(val_rows),
        "train_file": str(train_path),
        "val_file": str(val_path),
        "max_seq_length": args.max_seq_length,
        "batch_size": args.batch_size,
        "grad_accum": args.grad_accum,
        "epochs": args.epochs,
        "max_steps": args.max_steps,
        "save_steps": args.save_steps,
        "eval_steps": args.eval_steps,
        "contaminated_val_rows": overlap["contaminated"],
        "learning_rate": args.learning_rate,
        "lora_rank": args.rank,
        "lora_alpha": args.alpha,
        "train_runtime_seconds": round(time.time() - started, 1),
        "train_loss": result.training_loss,
        "sample": sample,
        "adapter": str(adapter_dir),
        "merged": str(merged_dir),
        "warning": (
            "CPU LoRA preview on a small reviewed set. Not a full production "
            "8B-20B model. Evaluate before serving."
        ),
    }
    (output / "training_report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
