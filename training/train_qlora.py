#!/usr/bin/env python3
"""QLoRA fine-tune a VOIDAI PHB adapter on an OpenAI-style JSONL dataset."""

import argparse
import json
import os
from pathlib import Path

os.environ.setdefault("UNSLOTH_DISABLE_CPU_FALLBACK", "1")


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-model", default="Qwen/Qwen3-8B")
    parser.add_argument("--train", default="training/data/train.jsonl")
    parser.add_argument("--val", default="training/data/val.jsonl")
    parser.add_argument("--output", default="training/out/voidai-phb-8b")
    parser.add_argument("--epochs", type=float, default=2)
    parser.add_argument("--max-seq-length", type=int, default=4096)
    parser.add_argument("--batch-size", type=int, default=2)
    parser.add_argument("--grad-accum", type=int, default=4)
    parser.add_argument("--learning-rate", type=float, default=2e-4)
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--alpha", type=int, default=32)
    parser.add_argument("--max-steps", type=int, default=-1)
    parser.add_argument("--save-steps", type=int, default=50)
    parser.add_argument("--eval-steps", type=int, default=50)
    parser.add_argument("--save-total-limit", type=int, default=2)
    parser.add_argument(
        "--resume-from-checkpoint",
        default=None,
        help="Checkpoint path, or 'auto' to resume the newest checkpoint in --output.",
    )
    parser.add_argument("--optim", default="adamw_8bit")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument(
        "--hub-model-id",
        default="",
        help="Optional HF repo, e.g. VOIDASI/voidasi-astra-adapter. Requires HF_TOKEN.",
    )
    parser.add_argument("--hub-private", action="store_true", default=True)
    parser.add_argument("--hub-public", action="store_true")
    parser.add_argument("--hub-strategy", default="checkpoint")
    parser.add_argument("--merge", action="store_true")
    parser.add_argument("--use-rslora", action="store_true",
                        help="rank-stabilised LoRA scaling (alpha/sqrt(r))")
    parser.add_argument("--use-dora", action="store_true",
                        help="weight-decomposed LoRA")
    parser.add_argument("--packing", action="store_true",
                        help="pack short examples into full-length sequences")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def latest_checkpoint(output):
    candidates = [
        path
        for path in Path(output).glob("checkpoint-*")
        if path.is_dir() and path.name.rsplit("-", 1)[-1].isdigit()
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda path: int(path.name.rsplit("-", 1)[-1]))


def count_lines(path):
    target = Path(path)
    if not target.exists():
        return 0
    return sum(1 for line in target.open(encoding="utf-8") if line.strip())


def run_cpu_lora(args):
    """Plain LoRA through transformers and peft, for machines without CUDA.

    The QLoRA lane above needs unsloth and bitsandbytes, both of which require a
    GPU. This lane keeps the same dataset format, chat template, and output
    layout so an adapter trained here loads the same way.
    """
    import torch
    from datasets import load_dataset
    from peft import LoraConfig, get_peft_model
    from transformers import (
        AutoModelForCausalLM,
        AutoTokenizer,
        DataCollatorForSeq2Seq,
        Trainer,
        TrainingArguments,
    )

    torch.manual_seed(args.seed)
    print("device: cpu (LoRA in float32)")

    tokenizer = AutoTokenizer.from_pretrained(args.base_model)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(args.base_model, dtype=torch.float32)
    model.config.use_cache = False

    config = LoraConfig(
        r=args.rank,
        lora_alpha=args.alpha,
        lora_dropout=0.0,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                        "gate_proj", "up_proj", "down_proj"],
    )
    model = get_peft_model(model, config)
    model.print_trainable_parameters()

    def encode(example):
        prompt = tokenizer.apply_chat_template(
            example["messages"][:-1], tokenize=False, add_generation_prompt=True)
        answer = example["messages"][-1]["content"] + tokenizer.eos_token
        prompt_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
        answer_ids = tokenizer(answer, add_special_tokens=False)["input_ids"]
        input_ids = (prompt_ids + answer_ids)[: args.max_seq_length]
        labels = ([-100] * len(prompt_ids) + answer_ids)[: args.max_seq_length]
        return {"input_ids": input_ids, "labels": labels,
                "attention_mask": [1] * len(input_ids)}

    train_data = load_dataset("json", data_files=args.train, split="train").map(encode)
    eval_data = load_dataset("json", data_files=args.val, split="train").map(encode)
    print("train rows: %d | val rows: %d" % (len(train_data), len(eval_data)))

    training_args = TrainingArguments(
        output_dir=args.output,
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        num_train_epochs=args.epochs,
        max_steps=args.max_steps,
        learning_rate=args.learning_rate,
        logging_steps=1,
        save_strategy="no",
        eval_strategy="no",
        optim="adamw_torch",
        lr_scheduler_type="linear",
        warmup_steps=2,
        report_to="none",
        seed=args.seed,
        data_seed=args.seed,
        dataloader_num_workers=0,
        use_cpu=True,
    )
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_data,
        eval_dataset=eval_data,
        data_collator=DataCollatorForSeq2Seq(tokenizer, padding=True, label_pad_token_id=-100),
    )
    result = trainer.train()
    Path(args.output).mkdir(parents=True, exist_ok=True)
    model.save_pretrained(args.output)
    tokenizer.save_pretrained(args.output)

    merged = None
    if args.merge:
        merged_path = args.output + "-merged"
        merged_model = model.merge_and_unload()
        merged_model.save_pretrained(merged_path, safe_serialization=True)
        tokenizer.save_pretrained(merged_path)
        merged = merged_path
        print("merged model at", merged_path)

    summary = {
        "lane": "cpu-lora",
        "base_model": args.base_model,
        "train_rows": len(train_data),
        "val_rows": len(eval_data),
        "max_steps": args.max_steps,
        "max_seq_length": args.max_seq_length,
        "rank": args.rank,
        "alpha": args.alpha,
        "learning_rate": args.learning_rate,
        "train_loss": result.training_loss,
        "train_runtime_s": round(result.metrics.get("train_runtime", 0.0), 1),
        "steps_per_second": round(result.metrics.get("train_steps_per_second", 0.0), 4),
        "merged": merged,
        "adapter": args.output,
    }
    (Path(args.output) / "TRAINING.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


def main():
    args = parse_args()
    config = vars(args).copy()
    config["train_size"] = count_lines(args.train)
    config["val_size"] = count_lines(args.val)
    if args.resume_from_checkpoint == "auto":
        config["resume_from_checkpoint"] = str(latest_checkpoint(args.output) or "")
    if args.dry_run:
        print(json.dumps(config, indent=2))
        return

    import torch
    from datasets import DatasetDict, load_dataset

    if not torch.cuda.is_available():
        run_cpu_lora(args)
        return

    from unsloth import FastLanguageModel
    from trl import SFTTrainer
    print("GPU:", torch.cuda.get_device_name(0))

    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=args.base_model,
        max_seq_length=args.max_seq_length,
        dtype=None,
        load_in_4bit=True,
    )
    # rslora and dora exist in newer Unsloth builds only. Detect support so an
    # older install ignores the flag instead of failing a long Colab run.
    import inspect
    supported = inspect.signature(FastLanguageModel.get_peft_model).parameters
    extra = {}
    applied = []
    if args.use_rslora and "use_rslora" in supported:
        extra["use_rslora"] = True
        applied.append("rslora")
    if args.use_dora and "use_dora" in supported:
        extra["use_dora"] = True
        applied.append("dora")
    for requested, name in ((args.use_rslora, "rslora"), (args.use_dora, "dora")):
        if requested and name not in applied:
            print("warning: this Unsloth build does not support %s; continuing without it" % name)
    if applied:
        print("adapter techniques:", ", ".join(applied))

    model = FastLanguageModel.get_peft_model(
        model,
        r=args.rank,
        lora_alpha=args.alpha,
        lora_dropout=0,
        bias="none",
        target_modules=[
            "q_proj", "k_proj", "v_proj", "o_proj",
            "gate_proj", "up_proj", "down_proj",
        ],
        use_gradient_checkpointing="unsloth",
        random_state=args.seed,
        **extra,
    )

    train_data = load_dataset("json", data_files=args.train, split="train")
    val_data = load_dataset("json", data_files=args.val, split="train")
    data = DatasetDict({"train": train_data, "val": val_data})

    def to_text(example):
        return {"text": tokenizer.apply_chat_template(
            example["messages"],
            tokenize=False,
            add_generation_prompt=False,
            enable_thinking=False,
        )}

    data["train"] = data["train"].map(to_text, remove_columns=data["train"].column_names)
    data["val"] = data["val"].map(to_text, remove_columns=data["val"].column_names)

    try:
        from trl import SFTConfig
        training_args = SFTConfig(
            output_dir=args.output,
            per_device_train_batch_size=args.batch_size,
            gradient_accumulation_steps=args.grad_accum,
            num_train_epochs=args.epochs,
            max_steps=args.max_steps,
            learning_rate=args.learning_rate,
            logging_steps=10,
            save_strategy="steps",
            save_steps=max(args.save_steps, 1),
            save_total_limit=max(args.save_total_limit, 1),
            eval_strategy="steps",
            eval_steps=max(args.eval_steps, 1),
            bf16=torch.cuda.is_bf16_supported(),
            fp16=not torch.cuda.is_bf16_supported(),
            optim=args.optim,
            lr_scheduler_type="linear",
            warmup_steps=5,
            max_length=args.max_seq_length,
            dataset_text_field="text",
            report_to="none",
            seed=args.seed,
            data_seed=args.seed,
            dataloader_num_workers=2,
            push_to_hub=bool(args.hub_model_id),
            hub_model_id=args.hub_model_id or None,
            hub_private_repo=not args.hub_public,
            hub_strategy=args.hub_strategy,
        )
    except ImportError:
        from transformers import TrainingArguments
        training_args = TrainingArguments(
            output_dir=args.output,
            per_device_train_batch_size=args.batch_size,
            gradient_accumulation_steps=args.grad_accum,
            num_train_epochs=args.epochs,
            max_steps=args.max_steps,
            learning_rate=args.learning_rate,
            logging_steps=10,
            save_strategy="steps",
            save_steps=max(args.save_steps, 1),
            save_total_limit=max(args.save_total_limit, 1),
            evaluation_strategy="steps",
            eval_steps=max(args.eval_steps, 1),
            bf16=torch.cuda.is_bf16_supported(),
            fp16=not torch.cuda.is_bf16_supported(),
            optim=args.optim,
            lr_scheduler_type="linear",
            warmup_steps=5,
            report_to="none",
            seed=args.seed,
            data_seed=args.seed,
            dataloader_num_workers=2,
            push_to_hub=bool(args.hub_model_id),
            hub_model_id=args.hub_model_id or None,
            hub_private_repo=not args.hub_public,
            hub_strategy=args.hub_strategy,
        )

    resume = args.resume_from_checkpoint
    if resume == "auto":
        found = latest_checkpoint(args.output)
        resume = str(found) if found else None

    trainer_kwargs = {}
    if args.packing:
        # packing moved from SFTTrainer to the config in newer trl. Try the
        # trainer first, then the config, then continue unpacked.
        if "packing" in inspect.signature(SFTTrainer.__init__).parameters:
            trainer_kwargs["packing"] = True
        elif hasattr(training_args, "packing"):
            training_args.packing = True
        else:
            print("warning: this trl build has no packing support; continuing unpacked")

    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=data["train"],
        eval_dataset=data["val"],
        args=training_args,
        **trainer_kwargs,
    )

    try:
        from unsloth.chat_templates import train_on_responses_only
        trainer = train_on_responses_only(
            trainer,
            instruction_part="<|im_start|>user\n",
            response_part="<|im_start|>assistant\n",
        )
    except Exception:
        pass

    trainer.train(resume_from_checkpoint=resume)
    Path(args.output).mkdir(parents=True, exist_ok=True)
    model.save_pretrained(args.output)
    tokenizer.save_pretrained(args.output)
    if args.merge:
        model.save_pretrained_merged(args.output + "-merged", tokenizer, save_method="merged_16bit")
    print("saved adapter to", args.output)


if __name__ == "__main__":
    main()
