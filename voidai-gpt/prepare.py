"""Turn text or conversation JSONL into token shards for VOIDAI GPT."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from tokenizer import ByteTokenizer, GPT2Tokenizer


def iter_documents(path: Path):
    suffix = path.suffix.lower()
    if suffix in {".jsonl", ".ndjson"}:
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    yield from documents_from_object(json.loads(line))
                except json.JSONDecodeError:
                    yield line
        return
    if suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        yield from documents_from_object(data)
        return
    yield path.read_text(encoding="utf-8")


def documents_from_object(data):
    if isinstance(data, str):
        yield data
    elif isinstance(data, list):
        for item in data:
            yield from documents_from_object(item)
    elif isinstance(data, dict):
        if isinstance(data.get("text"), str):
            yield data["text"]
        elif isinstance(data.get("messages"), list):
            parts = []
            for message in data["messages"]:
                if not isinstance(message, dict):
                    continue
                role = str(message.get("role") or "user")
                content = message.get("content")
                if isinstance(content, list):
                    content = " ".join(
                        str(part.get("text", "")) for part in content if isinstance(part, dict)
                    )
                if content:
                    parts.append(f"<|{role}|>\n{content}\n")
            if parts:
                yield "".join(parts)
        elif isinstance(data.get("conversations"), list):
            yield from documents_from_object(data["conversations"])
        elif isinstance(data.get("content"), str):
            yield data["content"]


def build_tokenizer(name: str):
    if name == "gpt2":
        return GPT2Tokenizer()
    return ByteTokenizer()


def main():
    parser = argparse.ArgumentParser(description="Prepare VOIDAI GPT token shards")
    parser.add_argument("--input", required=True, help="text, JSON, or JSONL file")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--val-fraction", type=float, default=0.05)
    parser.add_argument("--seed", type=int, default=1337)
    parser.add_argument("--tokenizer", choices=["byte", "gpt2"], default="byte")
    parser.add_argument("--no-eos", action="store_true")
    args = parser.parse_args()

    input_path = Path(args.input)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tokenizer = build_tokenizer(args.tokenizer)

    ids = []
    docs = 0
    for document in iter_documents(input_path):
        if not document.strip():
            continue
        ids.extend(tokenizer.encode(document, add_eos=not args.no_eos))
        docs += 1
    if not ids:
        raise SystemExit("no text found in input")

    val_size = max(1, int(len(ids) * args.val_fraction)) if len(ids) > 1 else 0
    val_ids = ids[-val_size:] if val_size else []
    train_ids = ids[:-val_size] if val_size else ids
    if not train_ids:
        train_ids, val_ids = ids, []

    dtype = np.uint16 if tokenizer.vocab_size <= 65535 else np.uint32
    np.array(train_ids, dtype=dtype).tofile(out_dir / "train.bin")
    np.array(val_ids, dtype=dtype).tofile(out_dir / "val.bin")
    tokenizer.save(out_dir / "tokenizer.json")
    meta = {
        "tokenizer": tokenizer.name,
        "vocab_size": tokenizer.vocab_size,
        "train_tokens": len(train_ids),
        "val_tokens": len(val_ids),
        "documents": docs,
        "dtype": "uint16" if dtype == np.uint16 else "uint32",
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
