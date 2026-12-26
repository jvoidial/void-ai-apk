#!/usr/bin/env python3
"""Merge a PEFT LoRA adapter into a sharded Hugging Face checkpoint.

The base is processed one safetensors shard at a time and each merged shard is
uploaded before the next one is downloaded. That keeps peak disk and RAM low
enough for a standard 16 GB GitHub runner.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import torch
from huggingface_hub import HfApi, hf_hub_download
from safetensors.torch import load_file, save_file

ADAPTER_PREFIX = "base_model.model."


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def adapter_pairs(path: Path) -> dict[str, tuple[torch.Tensor, torch.Tensor]]:
    tensors = load_file(str(path))
    pairs: dict[str, tuple[torch.Tensor, torch.Tensor]] = {}
    for key, value in tensors.items():
        if not key.endswith(".lora_A.weight"):
            continue
        base = key[: -len(".lora_A.weight")]
        second = tensors.get(base + ".lora_B.weight")
        if second is not None:
            pairs[base] = (value, second)
    return pairs


def base_key(adapter_base: str) -> str:
    value = adapter_base[len(ADAPTER_PREFIX):] if adapter_base.startswith(ADAPTER_PREFIX) else adapter_base
    return value + ".weight"


def merge_tensor(weight: torch.Tensor, a: torch.Tensor, b: torch.Tensor, scaling: float) -> torch.Tensor:
    if weight.shape != (b.shape[0], a.shape[1]):
        raise ValueError("adapter shape %s does not match base shape %s" % ((b.shape[0], a.shape[1]), tuple(weight.shape)))
    delta = (b.float() @ a.float()) * float(scaling)
    return (weight.float() + delta).to(dtype=weight.dtype)


def merge_shard(source: Path, target: Path, pairs: dict[str, tuple[torch.Tensor, torch.Tensor]], scaling: float) -> int:
    tensors = load_file(str(source))
    merged = 0
    for key, weight in list(tensors.items()):
        pair = pairs.get(key)
        if pair is None:
            continue
        tensors[key] = merge_tensor(weight, pair[0], pair[1], scaling)
        merged += 1
    save_file(tensors, str(target), metadata={"format": "pt"})
    return merged


def model_card(repo: str, base: str, adapter: str, scaling: float, layers: int, adapter_sha: str) -> str:
    return """---
base_model: {base}
library_name: transformers
license: apache-2.0
pipeline_tag: text-generation
tags:
- voidasi
- voidasi-astra
- alice
- qlora-merged
---

# VOIDASI GPT 8B

This repository contains the merged weights for **VOIDASI GPT / VOIDASI Astra**,
the model voice also called Alice.

- Base: `{base}` (Apache-2.0)
- Adapter: [`{adapter}`](https://huggingface.co/{adapter}) (LoRA, rank 16, alpha 32)
- Merge scaling: `{scaling}`
- Merged layer modules: `{layers}`
- Adapter SHA-256: `{adapter_sha}`

## Use

```python
from transformers import AutoModelForCausalLM, AutoTokenizer

model_id = "{repo}"
tokenizer = AutoTokenizer.from_pretrained(model_id)
model = AutoModelForCausalLM.from_pretrained(model_id, device_map="auto")
```

For Qwen3 bases, pass `enable_thinking=False` to `apply_chat_template` when you
want a direct answer without an empty thinking block.

## Boundary

This is a merged fine-tune of a public base model. It is not sentient, not
conscious, and not superintelligence. The symbolic VOIDAI layers are control
and diagnostic code. Evaluation against the base model is still required before
calling this a production release.
""".format(repo=repo, base=base, adapter=adapter, scaling=scaling, layers=layers, adapter_sha=adapter_sha)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="Qwen/Qwen3-8B")
    parser.add_argument("--adapter", default="VOIDASI/voidasi-gpt-8b-adapter")
    parser.add_argument("--repo", default="VOIDASI/voidasi-gpt-8b")
    parser.add_argument("--revision", default="")
    parser.add_argument("--private", action="store_true")
    parser.add_argument("--token", default=os.environ.get("HF_TOKEN", ""))
    parser.add_argument("--keep", action="store_true", help="keep the temporary work directory")
    args = parser.parse_args(argv)

    if not args.token:
        raise SystemExit("HF_TOKEN is required")

    api = HfApi(token=args.token)
    base_info = api.model_info(args.base, revision=args.revision or None, files_metadata=False)
    files = [item.rfilename for item in base_info.siblings]
    shards = sorted(name for name in files if name.endswith(".safetensors") and not name.endswith(".index.json"))
    if not shards:
        raise SystemExit("base repository has no safetensors shards")

    api.create_repo(args.repo, repo_type="model", private=args.private, exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        adapter_path = Path(hf_hub_download(args.adapter, "adapter_model.safetensors", token=args.token, local_dir=str(work / "adapter")))
        adapter_config = json.loads(Path(hf_hub_download(args.adapter, "adapter_config.json", token=args.token, local_dir=str(work / "adapter"))).read_text())
        rank = int(adapter_config.get("r") or 16)
        alpha = float(adapter_config.get("lora_alpha") or rank)
        scaling = alpha / rank
        pairs = {base_key(name): value for name, value in adapter_pairs(adapter_path).items()}
        if not pairs:
            raise SystemExit("adapter has no lora_A/lora_B pairs")

        layers = len({name.split(".layers.")[1].split(".")[0] for name in pairs if ".layers." in name})
        adapter_sha = sha256(adapter_path)

        for shard in shards:
            local = Path(hf_hub_download(args.base, shard, revision=args.revision or None, token=args.token, local_dir=str(work / "base")))
            output = work / shard
            merged = merge_shard(local, output, pairs, scaling)
            print("merged %s tensors in %s" % (merged, shard))
            api.upload_file(path_or_fileobj=str(output), path_in_repo=shard, repo_id=args.repo)
            local.unlink(missing_ok=True)
            output.unlink(missing_ok=True)

        for name in files:
            if name.endswith(".safetensors") or name.endswith(".bin") or name.endswith(".pt"):
                continue
            local = Path(hf_hub_download(args.base, name, revision=args.revision or None, token=args.token, local_dir=str(work / "base")))
            api.upload_file(path_or_fileobj=str(local), path_in_repo=name, repo_id=args.repo)

        card = work / "README.md"
        card.write_text(model_card(args.repo, args.base, args.adapter, scaling, layers, adapter_sha), encoding="utf-8")
        api.upload_file(path_or_fileobj=str(card), path_in_repo="README.md", repo_id=args.repo)

        manifest = {
            "base": args.base,
            "base_revision": base_info.sha,
            "adapter": args.adapter,
            "adapter_sha256": adapter_sha,
            "rank": rank,
            "alpha": alpha,
            "scaling": scaling,
            "layers": layers,
            "shards": shards,
            "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "boundary": "Merged fine-tune of a public base model. Not sentient, conscious, or superintelligence.",
        }
        manifest_path = work / "merge-manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        api.upload_file(path_or_fileobj=str(manifest_path), path_in_repo="merge-manifest.json", repo_id=args.repo)
        print("published %s from %s + %s" % (args.repo, args.base, args.adapter))

        if args.keep:
            shutil.copytree(work, Path("merge-work"), dirs_exist_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
