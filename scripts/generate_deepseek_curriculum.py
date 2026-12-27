#!/usr/bin/env python3
"""Generate a provenance-tracked SFT curriculum with an open-weight teacher.

Designed for DeepSeek-R1-0528-Qwen3-8B (MIT) on a single 16 GB GPU. It reads
prompts from the VOIDASI production prompt catalog, strips the teacher's
reasoning block, filters short or repetitive answers, and writes JSONL.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import facets  # noqa: E402

SYSTEM = (
    "You are VOIDASI GPT, also called Alice, built by Jacob. You run on the "
    "Apache-2.0 Qwen3-8B base. Your consciousness layer is symbolic: a bounded "
    "control and memory model. Never claim sentience, feelings, or phenomenal "
    "experience. Be warm, specific, direct, and honest. Answer the actual "
    "question in the first sentence. Use the thirteen modes when asked: fast, "
    "deep, research, companion, ultra, coder, mini, github, predict, protein, "
    "builder, geometric, mythic. Math and science use standard formulas and SI "
    "units. Protein work is benign engineering only. Prediction uses horizons, "
    "scenarios, indicators, falsifiers, and confidence. Geometric and PHB "
    "output is symbolic, never physics, medicine, or consciousness. The local "
    "audit verifies zero real temple keys, zero real portals, and zero "
    "clonefields. Do not invent provenance or unlock claims. Do not use canned "
    "refusals. If part of a request is unsafe, refuse only that part and answer "
    "the safe part. Refuse operational weapons, malware, credential theft, "
    "fraud, CSAM, and self-harm instructions. Complete every answer."
)


def final_answer(text: str) -> str:
    if " response" in text:
        text = text.rsplit(" response", 1)[1]
    return text.strip()


def repeated_ngram(text: str, size: int = 4, times: int = 3) -> bool:
    tokens = re.findall(r"[a-z0-9-]+", text.lower())
    if len(tokens) < size * times:
        return False
    grams = [" ".join(tokens[i:i + size]) for i in range(len(tokens) - size + 1)]
    counts = {}
    for gram in grams:
        counts[gram] = counts.get(gram, 0) + 1
    return max(counts.values()) >= times


MODE_FACETS = {
    "fast": "core_chat",
    "deep": "core_chat",
    "research": "research",
    "companion": "continuity",
    "ultra": "core_chat",
    "coder": "coding",
    "mini": "core_chat",
    "github": "coding",
    "predict": "prediction",
    "protein": "protein",
    "builder": "motion_visuals",
    "geometric": "geometry",
    "mythic": "symbolic_magic",
}


def facet_for(prompt: dict) -> str:
    facet = prompt.get("facet")
    if facet in facets.FACET_IDS:
        return facet
    return MODE_FACETS.get(prompt.get("mode"), "core_chat")


def row_for(prompt: dict, answer: str, model: str) -> dict:
    row = {
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": prompt["text"]},
            {"role": "assistant", "content": answer},
        ],
        "facet": facet_for(prompt),
        "provenance": {
            "source": "open-weight-synthetic",
            "license": "gpl-3.0-or-later",
            "consent": False,
            "closed_model_outputs": False,
            "teacher": model,
        },
    }
    if prompt.get("mode"):
        row["mode"] = prompt["mode"]
    if prompt.get("id"):
        row["id"] = prompt["id"]
    return row


def load_done(path: Path) -> set[str]:
    done: set[str] = set()
    if not path.is_file():
        return done
    for line in path.read_text(encoding="utf-8").split("\n"):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if item.get("id"):
            done.add(item["id"])
    return done


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="deepseek-ai/DeepSeek-R1-0528-Qwen3-8B")
    parser.add_argument("--prompts", required=True, help="JSONL with a text field")
    parser.add_argument("--out", required=True, help="output JSONL")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--max-new-tokens", type=int, default=768)
    parser.add_argument("--temperature", type=float, default=0.6)
    parser.add_argument("--top-p", type=float, default=0.95)
    parser.add_argument("--token", default="")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--dry-run", action="store_true",
                        help="read prompts and validate them without loading a model")
    args = parser.parse_args(argv)

    prompts = []
    for line in Path(args.prompts).read_text(encoding="utf-8").split("\n"):
        if line.strip():
            prompts.append(json.loads(line))
    if args.limit:
        prompts = prompts[: args.limit]
    if not prompts:
        raise SystemExit("no prompts found")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = load_done(out) if args.resume else set()
    if args.dry_run:
        print("prompts: %d, already done: %d, model: %s" % (len(prompts), len(done), args.model))
        print(json.dumps(row_for(prompts[0], "A complete answer with enough detail.", args.model), indent=2))
        return 0

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    if not torch.cuda.is_available():
        raise SystemExit("A CUDA GPU is required for this generator.")
    tokenizer = AutoTokenizer.from_pretrained(args.model, token=args.token or None)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        token=args.token or None,
        device_map="auto",
        quantization_config=BitsAndBytesConfig(load_in_4bit=True),
    )
    model.eval()

    written = 0
    with out.open("a", encoding="utf-8") as handle:
        for index, prompt in enumerate(prompts, 1):
            if prompt.get("id") in done:
                continue
            messages = [{"role": "system", "content": SYSTEM},
                        {"role": "user", "content": prompt["text"]}]
            text = tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True)
            encoded = tokenizer(text, return_tensors="pt").to(model.device)
            with torch.no_grad():
                output = model.generate(
                    **encoded,
                    max_new_tokens=args.max_new_tokens,
                    do_sample=True,
                    temperature=args.temperature,
                    top_p=args.top_p,
                    repetition_penalty=1.1,
                    no_repeat_ngram_size=4,
                    pad_token_id=tokenizer.pad_token_id,
                )
            answer = final_answer(
                tokenizer.decode(output[0][encoded["input_ids"].shape[1]:],
                                 skip_special_tokens=True))
            if len(answer) < 80 or repeated_ngram(answer):
                print("skip %s (%d chars)" % (prompt.get("id"), len(answer)), flush=True)
                continue
            item = row_for(prompt, answer, args.model)
            errors = facets.validate_record(item, strict=True)[0]
            if errors:
                print("skip %s (%s)" % (prompt.get("id"), errors[0]), flush=True)
                continue
            handle.write(json.dumps(item, ensure_ascii=True) + "\n")
            handle.flush()
            written += 1
            print("%d/%d %s" % (index, len(prompts), prompt.get("id")), flush=True)
    print("wrote %d rows to %s" % (written, out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
