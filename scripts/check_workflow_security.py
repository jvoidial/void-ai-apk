#!/usr/bin/env python3
"""Check GitHub Actions workflows for common privilege and supply-chain risks.

The check is static and dependency-free. It prints only the file, line, rule,
and severity; it never prints secret values.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SEVERITY_ORDER = {"high": 0, "warn": 1}
ACTION_RE = re.compile(r"^\s*(?:-\s*)?uses\s*:\s*([^\s#]+)@([^\s#]+)")
SHA_RE = re.compile(r"^[0-9a-fA-F]{40}$")


def findings_for(text):
    findings = []

    def add(line, severity, rule):
        findings.append({"line": line, "severity": severity, "rule": rule})

    if not re.search(r"(?m)^permissions\s*:", text):
        add(1, "high", "missing top-level permissions")
    if re.search(r"(?m)^permissions\s*:\s*write-all\s*$", text):
        add(1, "high", "write-all permissions")
    if "pull_request_target" in text:
        add(text[: text.index("pull_request_target")].count("\n") + 1,
            "high", "pull_request_target")
    if "secrets: inherit" in text:
        add(text[: text.index("secrets: inherit")].count("\n") + 1,
            "high", "secrets: inherit")
    if re.search(r"runs-on\s*:.*self-hosted", text):
        add(1, "warn", "self-hosted runner")

    for number, line in enumerate(text.splitlines(), 1):
        if re.search(r"curl[^\n|]*\|\s*(?:ba)?sh", line):
            add(number, "high", "curl pipe shell")
        if re.search(r"wget[^\n|]*\|\s*(?:ba)?sh", line):
            add(number, "high", "wget pipe shell")
        if re.search(r"\beval\s+", line):
            add(number, "high", "eval")
        match = ACTION_RE.match(line)
        if match:
            action, ref = match.groups()
            if not action.startswith(("./", "docker://")) and not SHA_RE.match(ref):
                add(number, "warn", "unpinned action %s@%s" % (action, ref))
    return findings


def workflow_files(root):
    base = Path(root) / ".github" / "workflows"
    if not base.is_dir():
        return []
    return sorted(list(base.glob("*.yml")) + list(base.glob("*.yaml")))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--strict", action="store_true",
                        help="fail on warnings as well as high findings")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    results = []
    for path in workflow_files(args.root):
        text = path.read_text(encoding="utf-8", errors="replace")
        findings = findings_for(text)
        if findings:
            results.append({"path": str(path), "findings": findings})

    high = sum(1 for item in results for f in item["findings"] if f["severity"] == "high")
    warn = sum(1 for item in results for f in item["findings"] if f["severity"] == "warn")
    report = {"ok": high == 0 and (not args.strict or warn == 0),
              "high": high, "warn": warn, "workflows": results}

    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    elif results:
        print("Workflow security findings:")
        for item in results:
            for f in item["findings"]:
                print("  %s:%s [%s] %s" % (item["path"], f["line"], f["severity"], f["rule"]))
        print("%s high, %s warning" % (high, warn))
    else:
        print("No workflow security findings.")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
