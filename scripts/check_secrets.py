#!/usr/bin/env python3
"""Fail when tracked files contain credential-shaped strings.

This is a focused, dependency-free guard for the common leaked-token formats.
It prints only the file, line, and rule name; it never prints the matched value.

`--history` scans every commit instead of the working tree. A token that was
committed and later removed stays readable in the history, so this mode is the
check to run before a repository is made public or handed to a new owner.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

RULES = {
    "github-token": re.compile(r"\b(?:github_pat_[A-Za-z0-9_]{30,}|gh[pousr]_[A-Za-z0-9]{30,})\b"),
    "openai-token": re.compile(r"\bsk-(?:proj-|svcacct-|admin-|[A-Za-z0-9])[A-Za-z0-9_-]{20,}\b"),
    "anthropic-token": re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b"),
    "google-api-key": re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    "aws-access-key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "slack-token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    "stripe-live-key": re.compile(r"\b(?:sk|rk)_live_[A-Za-z0-9]{20,}\b"),
    "huggingface-token": re.compile(r"\bhf_[A-Za-z0-9]{30,}\b"),
    "groq-token": re.compile(r"\bgsk_[A-Za-z0-9]{30,}\b"),
    "openrouter-key": re.compile(r"\bsk-or-v1-[A-Za-z0-9]{32,}\b"),
    "openhands-key": re.compile(r"\bsk-oh-[A-Za-z0-9]{20,}\b"),
    "supabase-pat": re.compile(r"\bsbp_[A-Za-z0-9]{32,}\b"),
    "cloudflare-token": re.compile(r"\bcf(?:at|k|ut)_[A-Za-z0-9]{20,}\b"),
    "private-key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "jwt": re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
    "secret-assignment": re.compile(
        r"(?i)\b(?:api[_-]?key|access[_-]?token|auth[_-]?token|client[_-]?secret|"
        r"service[_-]?role[_-]?key)\b\s*[:=]\s*[\"'](?!(?:voidai_|sb_publishable_))"
        r"[A-Za-z0-9._~+/-]{24,}[\"']"
    ),
}

# These are intentionally public client identifiers, not provider credentials.
ALLOWED_PREFIXES = ("voidai_", "sb_publishable_")


def scan(text: str) -> list[tuple[int, str]]:
    """Rule names that match a line, without the matched value."""
    found = []
    for line_number, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if any(prefix in stripped for prefix in ALLOWED_PREFIXES):
            continue
        for name, pattern in RULES.items():
            if pattern.search(line):
                found.append((line_number, name))
    return found


def tracked_files() -> list[Path]:
    raw = subprocess.run(["git", "ls-files", "-z"], check=True, capture_output=True).stdout
    return [Path(item) for item in raw.decode().split("\0") if item]


def history_additions(diff: str) -> list[tuple[str, str, int, str]]:
    """(commit, path, line number, rule) for each added line that matches."""
    found = []
    commit = "?"
    path = "?"
    line_number = 0
    for line in diff.splitlines():
        if line.startswith("@@commit "):
            commit = line.split()[1]
            continue
        if line.startswith("+++ b/"):
            path = line[6:]
            line_number = 0
            continue
        if line.startswith("@@"):
            match = re.search(r"\+(\d+)", line)
            line_number = int(match.group(1)) - 1 if match else 0
            continue
        if not line.startswith("+") or line.startswith("+++"):
            continue
        line_number += 1
        for _, name in scan(line[1:]):
            found.append((commit, path, line_number, name))
    return found


def history_findings() -> list[tuple[str, str, int, str]]:
    diff = subprocess.run(
        ["git", "log", "-p", "--all", "--unified=0", "--format=@@commit %H"],
        check=True,
        capture_output=True,
    ).stdout.decode("utf-8", "replace")
    return history_additions(diff)


def main(argv: list[str] | None = None) -> int:
    arguments = sys.argv[1:] if argv is None else argv
    if "--history" in arguments:
        return report_history()
    findings: list[tuple[str, int, str]] = []
    for path in tracked_files():
        try:
            data = path.read_bytes()
        except OSError:
            continue
        if b"\0" in data[:4096]:
            continue
        for line_number, name in scan(data.decode("utf-8", "replace")):
            findings.append((str(path), line_number, name))
    if findings:
        print("Potential secrets found (values intentionally hidden):")
        for path, line, name in findings:
            print(f"  {path}:{line} [{name}]")
        print("Remove the value, rotate the credential, and use environment/secrets storage.")
        return 1
    print("No credential-shaped strings found in tracked files.")
    return 0


def report_history() -> int:
    findings = history_findings()
    if findings:
        print("Credential-shaped strings in history (values intentionally hidden):")
        for commit, path, line, name in findings:
            print(f"  {commit[:12]} {path}:{line} [{name}]")
        print("Rotate the credential first; a rewrite does not make a leaked key safe.")
        return 1
    print("No credential-shaped strings in the commit history.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
