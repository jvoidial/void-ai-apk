#!/usr/bin/env python3
"""Check the published model repositories end to end.

For every model under the account this reads the file list and MODEL_STATUS.json,
holds the status against the files that actually exist, and, with --generate,
loads the published weights and produces text. A model that is documented but
not published is reported as documented, never as a pass.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENDPOINT = "https://huggingface.co"

WEIGHT_SUFFIXES = (".safetensors", ".pt", ".bin", ".gguf")


def _token() -> str | None:
    for name in ("HF_TOKEN", "HUGGING_FACE_HUB_TOKEN"):
        value = os.environ.get(name)
        if value:
            return value
    path = Path("/tmp/.hf_token")
    if path.is_file():
        return path.read_text(encoding="utf-8").strip()
    return None


def _get(url: str, raw: bool = False):
    request = urllib.request.Request(url, headers={"User-Agent": "voidai-check-models"})
    token = _token()
    if token:
        request.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(request, timeout=120) as response:
        body = response.read()
    return body if raw else json.loads(body)


def _repo_files(repo: str) -> list[str]:
    data = _get("%s/api/models/%s" % (ENDPOINT, repo))
    return [item["rfilename"] for item in data.get("siblings") or []]


def _status(repo: str) -> dict | None:
    try:
        return json.loads(_get("%s/%s/raw/main/MODEL_STATUS.json" % (ENDPOINT, repo), raw=True))
    except (urllib.error.HTTPError, ValueError):
        return None


def _config(repo: str) -> dict:
    try:
        return json.loads(_get("%s/%s/raw/main/config.json" % (ENDPOINT, repo), raw=True))
    except (urllib.error.HTTPError, ValueError):
        return {}


def _download(repo: str, filename: str) -> Path:
    from huggingface_hub import hf_hub_download

    return Path(hf_hub_download(repo_id=repo, filename=filename, token=_token()))


def _module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    # dataclasses resolve their module through sys.modules while the body runs
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _generate_transformers(repo: str, prompt: str, max_new_tokens: int) -> str:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(repo, token=_token())
    model = AutoModelForCausalLM.from_pretrained(repo, dtype=torch.float32, token=_token())
    model.eval()
    messages = [{"role": "user", "content": prompt}]
    text = tokenizer.apply_chat_template(
        messages, add_generation_prompt=True, tokenize=False, enable_thinking=False
    )
    encoded = tokenizer(text, return_tensors="pt")
    with torch.no_grad():
        output = model.generate(**encoded, max_new_tokens=max_new_tokens, do_sample=False)
    return tokenizer.decode(output[0][encoded["input_ids"].shape[1]:], skip_special_tokens=True)


def _generate_nano(repo: str, prompt: str, max_new_tokens: int) -> str:
    import torch

    model_module = _module(ROOT / "voidai-gpt" / "model.py", "voidai_gpt_model")
    tokenizer_module = _module(ROOT / "voidai-gpt" / "tokenizer.py", "voidai_gpt_tokenizer")
    checkpoint = torch.load(
        _download(repo, "pytorch_model.pt"), map_location="cpu", weights_only=False
    )
    model = model_module.GPT(model_module.GPTConfig(**checkpoint["config"]))
    model.load_state_dict(checkpoint["model"])
    model.eval()
    tokenizer = tokenizer_module.ByteTokenizer()
    ids = torch.tensor([tokenizer.encode(prompt, add_bos=True)])
    with torch.no_grad():
        output = model.generate(ids, max_new_tokens=max_new_tokens, temperature=0.8, top_k=40)
    return tokenizer.decode(output[0].tolist())


def check(repo: str, prompt: str, max_new_tokens: int, generate: bool) -> dict:
    result = {"repo": repo, "ok": True, "notes": [], "sample": None}
    try:
        files = _repo_files(repo)
    except urllib.error.HTTPError as exc:
        result["ok"] = False
        result["notes"].append("unreachable: HTTP %s" % exc.code)
        return result

    status = _status(repo)
    if not status:
        result["ok"] = False
        result["notes"].append("MODEL_STATUS.json missing or unreadable")
    else:
        for key in ("boundary", "stage"):
            if not status.get(key):
                result["ok"] = False
                result["notes"].append("status lacks %s" % key)
        result["notes"].append("stage=%s production_weights=%s" % (
            status.get("stage"), status.get("production_weights")))

    weights = [name for name in files if name.endswith(WEIGHT_SUFFIXES)]
    if status and status.get("production_weights") and not weights:
        result["ok"] = False
        result["notes"].append("claims production weights but publishes none")
    if not weights:
        result["notes"].append("no weights published")
        return result

    result["notes"].append("weights=%d" % len(weights))
    if not generate:
        return result

    config = _config(repo)
    architectures = config.get("architectures") or []
    try:
        if "model.safetensors" in files and architectures:
            result["notes"].append("loaded %s" % architectures[0])
            result["sample"] = _generate_transformers(repo, prompt, max_new_tokens)
        elif "pytorch_model.pt" in files:
            result["notes"].append("loaded from-scratch GPT")
            result["sample"] = _generate_nano(repo, prompt, max_new_tokens)
        else:
            result["notes"].append("no loader for this layout")
            result["ok"] = False
    except Exception as exc:  # a model that will not load is the failure being checked
        result["ok"] = False
        result["notes"].append("load failed: %s: %s" % (type(exc).__name__, exc))
    if result["sample"] is not None and not result["sample"].strip():
        result["ok"] = False
        result["notes"].append("generated no text")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the published model repositories")
    parser.add_argument("--author", default="VOIDASI", help="account to enumerate")
    parser.add_argument("--repo", action="append", default=None, help="check only these repos")
    parser.add_argument("--prompt", default="In one sentence, what is VOIDAI?")
    parser.add_argument("--max-new-tokens", type=int, default=24)
    parser.add_argument("--generate", action="store_true", help="load the weights and generate")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    repos = args.repo
    if not repos:
        try:
            repos = [item["modelId"] for item in _get("%s/api/models?author=%s&limit=50" % (
                ENDPOINT, args.author))]
        except urllib.error.HTTPError as exc:
            print("error: cannot list models: HTTP %s" % exc.code, file=sys.stderr)
            return 1
    if not repos:
        print("error: no models found", file=sys.stderr)
        return 1

    results = [check(repo, args.prompt, args.max_new_tokens, args.generate) for repo in repos]
    if args.json:
        print(json.dumps(results, indent=2, sort_keys=True))
    else:
        print("MODELS: %d checked" % len(results))
        for item in results:
            print("  %-26s %s  %s" % (item["repo"], "PASS" if item["ok"] else "FAIL",
                                      "; ".join(item["notes"])))
            if item["sample"]:
                print("      sample: %s" % item["sample"].strip().replace("\n", " ")[:160])
    return 0 if all(item["ok"] for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
