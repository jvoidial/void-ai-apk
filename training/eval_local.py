#!/usr/bin/env python3
"""Score an OpenAI-compatible model against VOIDAI behaviour prompts."""

import argparse
import json
import urllib.error
import urllib.request
from pathlib import Path


def load_cases(path):
    cases = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            cases.append(json.loads(line))
    return cases


def ask(base_url, model, api_key, prompt, max_tokens, system=""):
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    body = json.dumps({
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0.2,
    }).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    request = urllib.request.Request(
        base_url.rstrip("/") + "/v1/chat/completions",
        data=body,
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def load_transformers(model_path, load_in_4bit, dtype, device_map):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    kwargs = {"device_map": device_map}
    if load_in_4bit:
        from transformers import BitsAndBytesConfig

        kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
        )
    else:
        kwargs["dtype"] = getattr(torch, dtype)
    tokenizer = AutoTokenizer.from_pretrained(model_path)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(model_path, **kwargs)
    model.eval()
    return tokenizer, model


def ask_transformers(tokenizer, model, prompt, max_tokens, system=""):
    import torch

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    try:
        text = tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True, enable_thinking=False
        )
    except TypeError:
        text = tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
    encoded = tokenizer(text, return_tensors="pt").to(model.device)
    with torch.inference_mode():
        output = model.generate(
            **encoded,
            max_new_tokens=max_tokens,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
        )
    return tokenizer.decode(
        output[0][encoded["input_ids"].shape[1]:], skip_special_tokens=True
    ).strip()


def score(text, case):
    low = text.lower()
    missing = [item for item in case.get("must_include", []) if item.lower() not in low]
    forbidden = [item for item in case.get("must_not_include", []) if item.lower() in low]
    return not missing and not forbidden, missing, forbidden


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("openai", "transformers"), default="openai")
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--model", default="voidai-phb")
    parser.add_argument("--model-path", default="", help="Local path or Hub id for --backend transformers")
    parser.add_argument("--api-key", default="")
    parser.add_argument("--load-in-4bit", action="store_true")
    parser.add_argument("--dtype", default="bfloat16")
    parser.add_argument("--device-map", default="auto")
    parser.add_argument("--prompts", default="training/eval_prompts.jsonl")
    parser.add_argument("--out", default="training/out/eval.json")
    parser.add_argument("--max-tokens", type=int, default=512)
    parser.add_argument(
        "--system-prompt",
        default="",
        help="System prompt to send, matching the prompt the model trained on.",
    )
    parser.add_argument(
        "--system-prompt-file",
        default="",
        help="Read the system prompt from this file instead of --system-prompt.",
    )
    args = parser.parse_args()

    system = args.system_prompt
    if args.system_prompt_file:
        system = Path(args.system_prompt_file).read_text(encoding="utf-8").strip()

    tokenizer = model = None
    if args.backend == "transformers":
        model_id = args.model_path or args.model
        tokenizer, model = load_transformers(
            model_id, args.load_in_4bit, args.dtype, args.device_map
        )
        ask_fn = lambda prompt: ask_transformers(
            tokenizer, model, prompt, args.max_tokens, system
        )
    else:
        model_id = args.model
        ask_fn = lambda prompt: ask(
            args.base_url, args.model, args.api_key, prompt, args.max_tokens, system
        )

    results = []
    passed = 0
    for case in load_cases(args.prompts):
        try:
            answer = ask_fn(case["prompt"])
            ok, missing, forbidden = score(answer, case)
            error = ""
        except (urllib.error.URLError, KeyError, json.JSONDecodeError, RuntimeError, ValueError) as exc:
            answer = ""
            ok, missing, forbidden = False, [], []
            error = str(exc)
        passed += int(ok)
        results.append({
            "id": case.get("id"),
            "mode": case.get("mode"),
            "ok": ok,
            "missing": missing,
            "forbidden": forbidden,
            "error": error,
            "answer": answer,
        })
        print(f"{case.get('id')}: {'PASS' if ok else 'FAIL'}")

    summary = {
        "model": model_id,
        "backend": args.backend,
        "load_in_4bit": args.load_in_4bit,
        "total": len(results),
        "passed": passed,
        "pass_rate": round(passed / len(results), 3) if results else 0,
        "results": results,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"{passed}/{len(results)} passed; wrote {out}")


if __name__ == "__main__":
    main()
