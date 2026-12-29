#!/usr/bin/env python3
"""Fail when a workflow or a Space would leave the free tiers.

    python3 scripts/check_free_tier.py

GitHub-hosted standard runners cost nothing on a public repository, and the
self-hosted CUDA label is the operator's own hardware. A larger runner, or paid
Space hardware, is a bill. This guard names the change before it ships.

Dependency-free on purpose: `security.yml` runs it without installing anything.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Standard GitHub-hosted labels. Larger runners add a core suffix
# (`ubuntu-latest-8-core`) and macOS larger runners add `-xlarge`; neither is
# matched here, because both are billed.
STANDARD_RUNNER = re.compile(
    r"^(ubuntu-(?:latest|\d{2}\.\d{2})(?:-arm)?|windows-(?:latest|\d{4})|"
    r"macos-(?:latest|\d{2}(?:-intel)?))$")
SELF_HOSTED = {"gpu"}
PAID_SPACE_HARDWARE = {
    "cpu-upgrade", "cpu-performance",
    "t4-small", "t4-medium", "l4x1", "l4x4", "l40sx1", "l40sx4", "l40sx8",
    "a10g-small", "a10g-large", "a10g-largex2", "a10g-largex4", "a100-large",
    "zero-a10g",
}
EXPRESSION = re.compile(r"^\$\{\{\s*(.+?)\s*\}\}$")


class Block(dict):
    """A mapping written without a value; it may turn out to be a list."""


def scalar(text: str):
    text = text.strip()
    if " #" in text:
        text = text.split(" #", 1)[0].strip()
    if text.startswith("[") and text.endswith("]"):
        return [scalar(item) for item in text[1:-1].split(",") if item.strip()]
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"":
        return text[1:-1]
    return text


def parse_yaml_subset(text: str):
    """Mappings, block lists, and flow lists: enough for workflow fields."""
    rows = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        rows.append((len(line) - len(line.lstrip(" ")), line.strip()))
    root = Block()
    stack: list[tuple[int, object]] = [(-1, root)]
    index = 0
    while index < len(rows):
        indent, content = rows[index]
        index += 1
        while stack and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]
        if content.startswith("- "):
            item = content[2:].strip()
            if isinstance(parent, Block) and not parent:
                owner_indent = stack[-1][0]
                replacement: list = []
                for container in [c for _, c in reversed(stack[:-1])]:
                    if not isinstance(container, dict):
                        continue
                    for key, value in container.items():
                        if value is parent:
                            container[key] = replacement
                            break
                    else:
                        continue
                    break
                stack[-1] = (owner_indent, replacement)
                parent = replacement
            if not isinstance(parent, list):
                continue
            if ":" in item:
                key, _, rest = item.partition(":")
                entry = Block()
                parent.append(entry)
                if rest.strip():
                    entry[key.strip()] = scalar(rest)
                stack.append((indent, entry))
            else:
                parent.append(scalar(item))
            continue
        key, _, rest = content.partition(":")
        key, rest = key.strip(), rest.strip()
        if not isinstance(parent, dict):
            continue
        if rest:
            parent[key] = scalar(rest)
            continue
        following = rows[index][1] if index < len(rows) else ""
        child = [] if following.startswith("- ") else Block()
        parent[key] = child
        stack.append((indent, child))
    return root


def expand(value, matrix: dict, inputs: dict) -> list[str]:
    """Concrete runner labels for one `runs-on` value."""
    if isinstance(value, list):
        return [str(item) for item in value]
    match = EXPRESSION.match(str(value).strip())
    if not match:
        return [str(value)]
    body = match.group(1)
    if body.startswith("matrix."):
        name = body.split(".", 1)[1]
        entry = matrix.get(name)
        if entry is None and isinstance(matrix.get("include"), list):
            return [str(item.get(name, "")) for item in matrix["include"]
                    if isinstance(item, dict)]
        if isinstance(entry, list):
            return [str(item) for item in entry]
        return [""] if entry is None else [str(entry)]
    if body.startswith("inputs."):
        spec = inputs.get(body.split(".", 1)[1]) or {}
        return [str(spec.get("default", ""))] if isinstance(spec, dict) else [""]
    return [""]


def workflow_runners(path: Path) -> list[tuple[str, str]]:
    """Every (job, runner) pair a workflow can use."""
    data = parse_yaml_subset(path.read_text(encoding="utf-8"))
    dispatch = data.get("on") if isinstance(data.get("on"), dict) else {}
    inputs = ((dispatch.get("workflow_dispatch") or {}).get("inputs") or {})
    found = []
    for job_name, job in (data.get("jobs") or {}).items():
        if not isinstance(job, dict):
            continue
        matrix = ((job.get("strategy") or {}).get("matrix") or {})
        runners = job.get("runs-on")
        if runners is None:
            found.append((job_name, "(no runs-on)"))
            continue
        for value in (runners if isinstance(runners, list) else [runners]):
            for label in expand(value, matrix, inputs):
                found.append((job_name, label))
    return found


def audited_workflows(directory: Path) -> dict:
    billed, free = [], 0
    for path in sorted(directory.glob("*.yml")):
        for job, runner in workflow_runners(path):
            label = str(runner).strip()
            if not label or label.startswith("("):
                billed.append((path.name, job, label or "(empty)"))
            elif label in SELF_HOSTED or STANDARD_RUNNER.match(label):
                free += 1
            else:
                billed.append((path.name, job, label))
    return {"free": free, "billed": billed}


def audited_spaces(directory: Path) -> dict:
    paid, free = [], []
    for readme in sorted(directory.glob("*/README.md")):
        text = readme.read_text(encoding="utf-8")
        if not text.startswith("---"):
            continue
        meta = parse_yaml_subset(text.split("---", 2)[1])
        hardware = str(meta.get("hardware") or "cpu-basic").strip()
        sdk = str(meta.get("sdk") or "").strip()
        (paid if hardware in PAID_SPACE_HARDWARE else free).append(
            (readme.parent.name, sdk, hardware))
    return {"free": free, "paid": paid}


def report(workflows: dict, spaces: dict) -> str:
    lines = ["FREE TIER: %d free runners, %d billed" % (
        workflows["free"], len(workflows["billed"]))]
    for name, job, label in workflows["billed"]:
        lines.append("  BILLED RUNNER %s job=%s label=%s" % (name, job, label))
    lines.append("  Spaces: %d on free hardware, %d on paid hardware" % (
        len(spaces["free"]), len(spaces["paid"])))
    for name, sdk, hardware in spaces["paid"]:
        lines.append("  PAID HARDWARE %s sdk=%s hardware=%s" % (name, sdk, hardware))
    ok = not workflows["billed"] and not spaces["paid"]
    lines.append("  " + ("nothing here leaves the free tier" if ok
                         else "a billed resource is configured"))
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check the free tiers still hold.")
    parser.add_argument("--workflows", default=".github/workflows")
    parser.add_argument("--spaces", default="hf-spaces")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    workflows = audited_workflows(Path(args.workflows))
    spaces = audited_spaces(Path(args.spaces))
    ok = not workflows["billed"] and not spaces["paid"]
    if args.json:
        print(json.dumps({"workflows": workflows, "spaces": spaces, "ok": ok}, indent=1))
    else:
        print(report(workflows, spaces))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
