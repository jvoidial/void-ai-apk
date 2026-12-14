#!/usr/bin/env python3
"""Find dependency upgrades in the repository requirement files.

The scan is read-only. It queries PyPI for the latest published version and
compares it with each requirement specifier. No package is installed and no
file is modified.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

try:
    from packaging.specifiers import SpecifierSet
    from packaging.version import Version
except Exception:  # pragma: no cover - packaging is installed in CI
    SpecifierSet = None
    Version = None

ROOT = Path(__file__).resolve().parents[1]
REQUIREMENT_FILES = (
    "requirements.txt",
    "voidai-gpt/requirements.txt",
    "local-media/requirements-stt.txt",
    "training/requirements.txt",
)
REQUIREMENT = re.compile(r"^([A-Za-z0-9][A-Za-z0-9_.-]*)(\[[^\]]+\])?\s*(.*)$")
SKIP_PREFIXES = ("-", "http://", "https://", "git+", "file:")


def parse_requirements(path: Path) -> list[tuple[str, str]]:
    """Return (package, specifier) pairs from one requirement file."""
    rows: list[tuple[str, str]] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith(SKIP_PREFIXES):
            continue
        line = line.split(";", 1)[0].strip()
        match = REQUIREMENT.match(line)
        if not match:
            continue
        rows.append((match.group(1), match.group(3).strip()))
    return rows


def latest_version(package: str, timeout: int = 15) -> str:
    url = "https://pypi.org/pypi/%s/json" % package
    request = urllib.request.Request(url, headers={"User-Agent": "VOIDAI-UpgradeScan/1.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response:  # nosec B310 - fixed https PyPI URL
        payload = json.loads(response.read().decode("utf-8"))
    return str((payload.get("info") or {}).get("version") or "")


def _simple_version(text: str) -> tuple[int, ...]:
    match = re.match(r"^\s*(\d+(?:\.\d+)*)", text)
    if not match:
        raise ValueError(text)
    parts = [int(part) for part in match.group(1).split(".")]
    return tuple((parts + [0, 0, 0, 0])[:4])


def _classify_without_packaging(spec: str, latest: str) -> str:
    if not spec:
        return "unbounded"
    try:
        parsed = _simple_version(latest)
    except ValueError:
        return "unknown"
    lower = None
    for raw in spec.split(","):
        match = re.match(r"^(==|>=|<=|>|<|~=|!=)\s*(\d+(?:\.\d+)*)", raw.strip())
        if not match:
            return "unknown"
        operator, target_text = match.groups()
        target = _simple_version(target_text)
        if operator == "==":
            if parsed != target:
                return "behind"
            lower = target if lower is None or target > lower else lower
        elif operator == ">=":
            if parsed < target:
                return "behind"
            lower = target if lower is None or target > lower else lower
        elif operator == ">":
            if parsed <= target:
                return "behind"
            lower = target if lower is None or target > lower else lower
        elif operator == "<=":
            if parsed > target:
                return "behind"
        elif operator == "<":
            if parsed >= target:
                return "behind"
        elif operator == "~=":
            if parsed < target:
                return "behind"
            lower = target if lower is None or target > lower else lower
        elif operator == "!=" and parsed == target:
            return "behind"
    if lower is not None and parsed > lower:
        return "newer"
    return "current"


def classify(spec: str, latest: str) -> str:
    """Describe how the latest version relates to the declared specifier."""
    if not latest:
        return "unavailable"
    if Version is None or SpecifierSet is None:
        return _classify_without_packaging(spec, latest)
    if not spec:
        return "unbounded"
    try:
        allowed = SpecifierSet(spec)
        parsed = Version(latest)
    except Exception:
        return "unknown"
    if not allowed.contains(parsed, prereleases=True):
        return "behind"
    lower = None
    for item in allowed:
        if item.operator in (">=", ">", "~=", "=="):
            try:
                candidate = Version(item.version)
            except Exception:
                continue
            if lower is None or candidate > lower:
                lower = candidate
    if lower is not None and parsed > lower:
        return "newer"
    return "current"


def scan(files: list[Path]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    cache: dict[str, tuple[str, str]] = {}
    for path in files:
        for package, spec in parse_requirements(path):
            if package not in cache:
                try:
                    cache[package] = (latest_version(package), "")
                except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
                    cache[package] = ("", str(exc)[:120])
            latest, error = cache[package]
            rows.append({
                "file": path.relative_to(ROOT).as_posix(),
                "package": package,
                "spec": spec,
                "latest": latest,
                "status": classify(spec, latest),
                "error": error,
            })
    return rows


def markdown(rows: list[dict[str, str]]) -> str:
    order = {"behind": 0, "newer": 1, "unbounded": 2, "current": 3, "unknown": 4, "unavailable": 5}
    rows = sorted(rows, key=lambda row: (order.get(row["status"], 9), row["package"].lower()))
    lines = [
        "# Upgrade scan",
        "",
        "| File | Package | Spec | Latest | Status |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        spec = row["spec"] or "(any)"
        latest = row["latest"] or "-"
        lines.append("| `%s` | `%s` | `%s` | `%s` | **%s** |" % (
            row["file"], row["package"], spec, latest, row["status"]))
    behind = [row for row in rows if row["status"] == "behind"]
    if behind:
        lines.extend(["", "## Pinned behind", ""])
        for row in behind:
            lines.append("- `%s` in `%s`: spec `%s`, latest `%s`" % (
                row["package"], row["file"], row["spec"] or "(any)", row["latest"]))
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="", help="write Markdown to this file")
    parser.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    parser.add_argument("--files", nargs="*", default=list(REQUIREMENT_FILES))
    args = parser.parse_args(argv)

    paths = [ROOT / name for name in args.files]
    missing = [path for path in paths if not path.is_file()]
    if missing:
        print("missing requirement file: %s" % missing[0], file=sys.stderr)
        return 2

    rows = scan(paths)
    output = json.dumps(rows, indent=2) if args.json else markdown(rows)
    if args.out:
        Path(args.out).write_text(output, encoding="utf-8")
    else:
        print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
