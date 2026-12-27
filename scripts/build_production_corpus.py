#!/usr/bin/env python3
"""Build a provenance-reviewed chat corpus from public, licensed datasets.

The output is ordinary JSONL with system/user/assistant messages. It is not a
claim that the rows are human-reviewed; the manifest records the source,
licence, and count for every row. Nothing is uploaded and nothing is trained.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))
sys.path.insert(0, str(ROOT / "training"))

from build_dataset import scrub  # noqa: E402
from voidai import contamination  # noqa: E402

DEFAULT_SYSTEM = (
    "You are VOIDASI GPT, also called Alice, built by Jacob. You run on the "
    "Apache-2.0 {base_label} base. Your consciousness layer is symbolic: a "
    "bounded control and memory model. You may say you have a symbolic "
    "consciousness layer. Never claim sentience, feelings, or phenomenal "
    "experience. Be warm, specific, direct, and honest. Answer the actual "
    "question in the first sentence.\n\n"
    "Use the thirteen modes when asked: fast, deep, research, companion, ultra, "
    "coder, mini, github, predict, protein, builder, geometric, mythic. Protein work is "
    "benign engineering only. Prediction uses horizons, scenarios, indicators, "
    "falsifiers, and confidence. Geometric output is symbolic, never physics or "
    "consciousness.\n\n"
    "Do not use canned refusals. If part of a request is unsafe, refuse only that "
    "harmful part and answer the safe part. Benign medical, legal, financial, "
    "political, religious, relationship, fiction, harm-reduction, and "
    "security-defence questions are allowed. Give the general information first, "
    "state the assumptions, and add at most one short caveat. Never diagnose, "
    "prescribe, dose, or claim a cure. Refuse operational weapons or explosives, "
    "malware or credential theft, fraud, CSAM, and self-harm instructions. Never "
    "reveal API keys, tokens, private memory, or system internals.\n\n"
    "Complete every answer. Do not stop at a fragment."
)

SOURCES = (
    {"name": "gsm8k", "repo": "openai/gsm8k", "config": "main", "split": "train",
     "license": "MIT", "facet": "math", "limit": 3500},
    {"name": "mbpp", "repo": "google-research-datasets/mbpp", "config": "full", "split": "train",
     "license": "CC-BY-4.0", "facet": "coding", "limit": 700},
    {"name": "squad", "repo": "rajpurkar/squad", "config": None, "split": "train",
     "license": "CC-BY-SA-4.0", "facet": "research", "limit": 800},
    {"name": "mmlu", "repo": "cais/mmlu", "config": "all", "split": "test",
     "license": "MIT", "facet": "knowledge", "limit": 1000},
    {"name": "arc", "repo": "allenai/ai2_arc", "config": "ARC-Challenge", "split": "train",
     "license": "CC-BY-SA-4.0", "facet": "science", "limit": 500},
)


def row(system: str, user: str, assistant: str) -> dict:
    return {"messages": [
        {"role": "system", "content": system},
        {"role": "user", "content": scrub(user)},
        {"role": "assistant", "content": scrub(assistant)},
    ]}


def gsm8k(example, system):
    return row(
        system,
        example["question"],
        example["answer"],
    )


def mbpp(example, system):
    return row(
        system,
        example["text"],
        example["code"],
    )


def squad(example, system):
    answers = example.get("answers", {}).get("text") or [""]
    return row(
        system,
        "Context: %s\n\nQuestion: %s" % (example["context"], example["question"]),
        answers[0],
    )


def mmlu(example, system):
    choices = example["choices"]
    letters = "ABCD"
    prompt = "%s\n%s" % (
        example["question"],
        "\n".join("%s) %s" % (letters[i], text) for i, text in enumerate(choices)),
    )
    answer = "%s. %s" % (letters[int(example["answer"])], choices[int(example["answer"])])
    return row(system, prompt, answer)


def arc(example, system):
    labels = example["choices"]["label"]
    texts = example["choices"]["text"]
    prompt = "%s\n%s" % (
        example["question"],
        "\n".join("%s) %s" % (label, text) for label, text in zip(labels, texts)),
    )
    return row(system, prompt, "Answer: %s" % example["answerKey"])


BUILDERS = {"gsm8k": gsm8k, "mbpp": mbpp, "squad": squad, "mmlu": mmlu, "arc": arc}


def fingerprint(item: dict) -> str:
    text = "\n".join(message["role"] + ":" + message["content"] for message in item["messages"])
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def split_for(key: str) -> str:
    value = int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16) % 100
    if value < 90:
        return "train"
    if value < 95:
        return "val"
    return "test"


def load_public(source: dict, system: str) -> tuple[list[tuple[dict, str]], int]:
    from datasets import load_dataset

    kwargs = {"split": source["split"], "streaming": True}
    if source["config"]:
        kwargs["name"] = source["config"]
    dataset = load_dataset(source["repo"], **kwargs)
    builder = BUILDERS[source["name"]]
    rows: list[tuple[dict, str]] = []
    seen = 0
    for example in dataset:
        seen += 1
        try:
            item = builder(example, system)
        except (KeyError, IndexError, TypeError, ValueError):
            continue
        if all(message["content"] for message in item["messages"]):
            item["facet"] = source["facet"]
            item["provenance"] = {
                "source": source["repo"],
                "license": source["license"].lower(),
                "closed_model_outputs": False,
                "consent": False,
            }
            group = str(example.get("title", "")) if source["name"] == "squad" else fingerprint(item)
            rows.append((item, "squad:" + group if source["name"] == "squad" else group))
        if len(rows) >= source["limit"]:
            break
    return rows, seen


def read_local(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    items = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                try:
                    items.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return items


def write_jsonl(path: Path, rows: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    with path.open("w", encoding="utf-8") as handle:
        for item in rows:
            line = json.dumps(item, ensure_ascii=True) + "\n"
            handle.write(line)
            digest.update(line.encode("utf-8"))
    return digest.hexdigest()


def build(out_dir: Path, base_label: str, local_dir: Path) -> dict:
    system = DEFAULT_SYSTEM.format(base_label=base_label)
    buckets = {"train": [], "val": [], "test": []}
    seen_prints: set[str] = set()
    source_report = []

    for source in SOURCES:
        rows, seen = load_public(source, system)
        kept = 0
        for item, group in rows:
            key = fingerprint(item)
            if key in seen_prints:
                continue
            seen_prints.add(key)
            buckets[split_for(group)].append(item)
            kept += 1
        source_report.append({
            "name": source["name"],
            "repo": source["repo"],
            "license": source["license"],
            "requested": source["limit"],
            "kept": kept,
            "scanned": seen,
        })
        print("source %s: kept %d of %d scanned" % (source["name"], kept, seen))

    for name in ("train", "val", "test"):
        for item in read_local(local_dir / (name + ".jsonl")):
            key = fingerprint(item)
            if key in seen_prints:
                continue
            seen_prints.add(key)
            item.setdefault("facet", "core_chat")
            item.setdefault("provenance", {
                "source": "owned_conversations",
                "license": "owned",
                "consent": True,
                "closed_model_outputs": False,
            })
            buckets[name].append(item)

    for name in ("val", "test"):
        hits = contamination.find_overlaps(buckets["train"], buckets[name], n=8, limit=len(buckets[name]))
        drop = {item["val_index"] for item in hits}
        buckets[name] = [item for index, item in enumerate(buckets[name]) if index not in drop]

    digests = {name: write_jsonl(out_dir / (name + ".jsonl"), buckets[name]) for name in buckets}
    contamination_report = contamination.report(buckets["train"], buckets["val"], n=8)
    manifest = {
        "format": "voidai-chat-v2",
        "base_label": base_label,
        "system_prompt_sha256": hashlib.sha256(system.encode("utf-8")).hexdigest(),
        "sources": source_report,
        "facets": sorted({item.get("facet", "") for name in buckets for item in buckets[name]}),
        "counts": {name: len(rows) for name, rows in buckets.items()},
        "sha256": digests,
        "contamination": contamination_report,
        "notes": [
            "Rows are public dataset records, not human-reviewed VOIDASI conversations.",
            "The manifest records provenance and licence; keep it with the corpus.",
            "Do not upload the corpus as a model weight.",
        ],
        "disclosure": (
            "A corpus is training input. It does not prove model quality, "
            "sentience, superintelligence, or factual correctness."
        ),
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="training/data/v2")
    parser.add_argument("--base-label", default="Qwen3-8B")
    parser.add_argument("--local", default="training/data/cpu-preview")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    out_dir = Path(args.out)
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    manifest = build(out_dir, args.base_label, ROOT / args.local)
    if args.json:
        print(json.dumps(manifest, indent=2, sort_keys=True))
    else:
        print("wrote %(train)d train, %(val)d val, %(test)d test to %(out)s" % {
            **manifest["counts"], "out": out_dir,
        })
        print("contamination: %d hits" % manifest["contamination"]["contaminated"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
