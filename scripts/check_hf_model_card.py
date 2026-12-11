#!/usr/bin/env python3
"""Validate the Hugging Face model card before a model upload."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REQUIRED_FRONT_MATTER = {
    "license": "apache-2.0",
    "base_model": "openai/gpt-oss-20b",
    "library_name": "transformers",
    "pipeline_tag": "text-generation",
}

REQUIRED_HEADINGS = (
    "## Model",
    "## Intended use",
    "## Out of scope",
    "## Training data",
    "## Evaluation",
    "## Hugging Face hosting",
    "## Limitations",
    "## Licence and attribution",
)

REQUIRED_TEXT = (
    "Apache 2.0",
    "not OpenAI GPT-6 Astra",
    "Hugging Face",
    "private",
)


def parse_front_matter(text: str) -> dict[str, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    values: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        values[key.strip()] = value.strip().strip('"')
    return values


def check(path: Path) -> list[str]:
    if not path.is_file():
        return ["missing model card: %s" % path]
    text = path.read_text(encoding="utf-8")
    front = parse_front_matter(text)
    errors = []
    for key, expected in REQUIRED_FRONT_MATTER.items():
        actual = front.get(key, "")
        if actual != expected:
            errors.append("front matter %s: expected %r, got %r" % (key, expected, actual))
    for heading in REQUIRED_HEADINGS:
        if heading not in text:
            errors.append("missing heading: %s" % heading)
    plain = text.replace("*", "").replace("`", "").lower()
    for phrase in REQUIRED_TEXT:
        if phrase.lower() not in plain:
            errors.append("missing text: %s" % phrase)
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", default="astra/MODEL_CARD.md")
    args = parser.parse_args(argv)
    errors = check(Path(args.path))
    if errors:
        for error in errors:
            print("error: %s" % error, file=sys.stderr)
        return 1
    print("Hugging Face model card verified: %s" % args.path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
