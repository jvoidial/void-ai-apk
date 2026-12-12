#!/usr/bin/env python3
"""Build VOIDAI fine-tune JSONL from exported conversations."""

import argparse
import hashlib
import json
import random
import re
from pathlib import Path

SECRET_PATTERNS = [
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[redacted-email]"),
    (re.compile(r"\b(?:\+?\d[\d .()-]{7,}\d)\b"), "[redacted-phone]"),
    (re.compile(r"\b(?:sk|pk|rk)-[A-Za-z0-9_-]{16,}\b"), "[redacted-key]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"), "[redacted-token]"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"), "[redacted-key]"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"), "[redacted-token]"),
    (re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]{16,}=*", re.I), "Bearer [redacted-token]"),
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "[redacted-ip]"),
    (re.compile(r"([?&](?:token|key|secret|password|auth)=)[^&\s]+", re.I), r"\1[redacted]"),
]


def scrub(text):
    out = str(text or "")
    for pattern, replacement in SECRET_PATTERNS:
        out = pattern.sub(replacement, out)
    return out.strip()


def load_records(path):
    path = Path(path)
    if path.suffix == ".jsonl":
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line:
                    yield json.loads(line)
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        yield from data
    elif isinstance(data, dict):
        for key in ("conversations", "data", "rows", "items"):
            if isinstance(data.get(key), list):
                yield from data[key]
                return
        yield data


def normalize_messages(record):
    raw = record.get("messages") or record.get("conversation") or record.get("thread")
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            return []
    if not isinstance(raw, list):
        return []
    messages = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        role = str(item.get("role") or "").lower()
        if role not in ("user", "assistant"):
            continue
        content = scrub(item.get("content"))
        if not content:
            continue
        if len(content) > 12000:
            content = content[:12000] + "\n...[trimmed]"
        messages.append({"role": role, "content": content})
    return messages


def fingerprint(messages):
    text = "\n".join(m["role"] + ":" + m["content"] for m in messages)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_jsonl(path, rows):
    with Path(path).open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="JSON/JSONL export of conversations")
    parser.add_argument("--out-dir", default="training/data")
    parser.add_argument("--system-prompt-file", default="",
                        help="Optional system prompt inserted before every example")
    parser.add_argument("--min-messages", type=int, default=2)
    parser.add_argument("--val-ratio", type=float, default=0.1)
    parser.add_argument("--test-ratio", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--facet", default="",
                        help="optional facet id from `voidai facets list`")
    parser.add_argument("--source", default="owned_conversations",
                        help="provenance source (default: owned_conversations)")
    parser.add_argument("--license", default="owned",
                        help="provenance licence (default: owned)")
    parser.add_argument("--consent", action="store_true",
                        help="attest that the conversation owner consented")
    parser.add_argument("--attest-no-closed-model-outputs", action="store_true",
                        help="attest that the records do not contain closed-model outputs")
    args = parser.parse_args()

    system = ""
    if args.system_prompt_file:
        system = Path(args.system_prompt_file).read_text(encoding="utf-8").strip()

    examples = []
    seen = set()
    for record in load_records(args.input):
        messages = normalize_messages(record)
        if len(messages) < args.min_messages:
            continue
        if messages[0]["role"] != "user" or messages[-1]["role"] != "assistant":
            continue
        key = fingerprint(messages)
        if key in seen:
            continue
        seen.add(key)
        if system:
            messages = [{"role": "system", "content": system}] + messages
        example = {"messages": messages}
        if args.facet:
            example["facet"] = args.facet
        if args.source or args.license:
            provenance = {}
            if args.source:
                provenance["source"] = args.source
            if args.license:
                provenance["license"] = args.license
            if args.consent:
                provenance["consent"] = True
            if args.attest_no_closed_model_outputs:
                provenance["closed_model_outputs"] = False
            example["provenance"] = provenance
        examples.append(example)

    if not examples:
        raise SystemExit("no usable conversations found")

    random.Random(args.seed).shuffle(examples)
    total = len(examples)
    test_n = max(1, int(total * args.test_ratio)) if total >= 10 else 0
    val_n = max(1, int(total * args.val_ratio)) if total >= 10 else 0
    test = examples[:test_n]
    val = examples[test_n:test_n + val_n]
    train = examples[test_n + val_n:]

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    write_jsonl(out / "train.jsonl", train)
    write_jsonl(out / "val.jsonl", val)
    write_jsonl(out / "test.jsonl", test)
    print(f"wrote {len(train)} train, {len(val)} val, {len(test)} test to {out}")


if __name__ == "__main__":
    main()
