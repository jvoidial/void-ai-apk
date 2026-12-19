"""Cross-reference the surfaces: CLI, chat, HTTP routes, docs, and tests.

Every surface in this tree is written by hand, so they drift. This module reads
each surface, pairs them up, and reports the gaps: a command nobody documented,
a handler nobody wired, a route nobody mentions, a command no test names.

The audit fails on the gaps that mean a user cannot discover or reach something.
It reports test coverage without failing on it, because a coverage number is a
measurement, not a defect.
"""

from __future__ import annotations

import re
from pathlib import Path

from . import commands, config  # noqa: F401  (config keeps the import order stable)

ROOT = Path(__file__).resolve().parent.parent.parent
CHAT = ROOT / "python-src/voidai/chat.py"
SHELLS = (
    CHAT,
    ROOT / "python-src/voidai/cli.py",
    ROOT / "python-src/voidai/commands.py",
)
WORKER = ROOT / "cloudflare-worker/worker.js"
DOCS = ("README.md", "AGENTS.md", "docs/CLI.md", "docs/BOT.md", "docs/API.md")

DISCLOSURE = (
    "A cross-reference audit of hand-written surfaces. It reports gaps in "
    "discoverability and wiring, not runtime correctness."
)


def _read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError:
        return ""


def cli_commands():
    return sorted(commands.COMMANDS)


def help_commands():
    """Command names the CLI help mentions, including declared aliases."""
    found = []
    for line in commands.HELP.splitlines():
        stripped = line.strip()
        if (
            not stripped
            or stripped.startswith("-")
            or stripped.startswith("voidai")
            or stripped.endswith(":")
        ):
            continue
        name = stripped.split()[0]
        if not re.fullmatch(r"[a-z][a-z0-9-]*", name):
            continue
        found.append(name)
        # "aliases?" would mean "aliase" + optional "s"; the word is "alias".
        for group in re.findall(r"alias(?:es)?: ([^)]+)", stripped):
            found.extend(part.strip(" )") for part in group.split(",") if part.strip(" )"))
    return found


def _code(path):
    """Source with every triple-quoted block removed, so docstrings do not count."""
    return re.sub(r'"""[\s\S]*?"""', "", _read(path))


def chat_handlers():
    """Handlers wired in the chat surface and in both CLI shells."""
    names = set()
    for path in SHELLS:
        names |= set(re.findall(r'"(@[a-z]+)', _code(path)))
    return sorted(names)


def chat_help_handlers():
    text = _read(CHAT)
    block = text.split("HELP_TEXT = ", 1)
    if len(block) < 2:
        return []
    body = block[1].split('"""')
    body = body[1] if len(body) > 1 else ""
    return sorted(set(re.findall(r"@[a-z]+", body)))


def http_routes():
    """Routes the worker actually matches, not upstream URLs it calls."""
    raw = _read(WORKER)
    paths = set(re.findall(r"pathname === '(/[a-z0-9/-]*)'", raw))
    paths |= set(re.findall(r"endsWith\('(/[a-z0-9/-]*)'\)", raw))
    return sorted(path for path in paths if path != "/")


def doc_text():
    return "\n".join(_read(ROOT / name) for name in DOCS if (ROOT / name).is_file())


def test_mentions():
    """How many test files mention each command name."""
    counts = {}
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        text = _read(path)
        for name in commands.COMMANDS:
            if re.search(r"\b%s\b" % re.escape(name), text):
                counts[name] = counts.get(name, 0) + 1
    return counts


def audit():
    cli = set(cli_commands())
    help_names = help_commands()
    help_set = set(help_names)
    handlers = chat_handlers()
    handler_help = set(chat_help_handlers())
    routes = http_routes()
    docs = doc_text().lower()
    mentions = test_mentions()

    checks = []

    def check(name, ok, detail):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    undocumented = sorted(cli - help_set)
    check(
        "cli: every command is in the help",
        not undocumented,
        ", ".join(undocumented) or "none",
    )

    ghosts = sorted(help_set - cli)
    check(
        "cli: every help entry is a real command",
        not ghosts,
        ", ".join(ghosts) or "none",
    )

    unwired = sorted(set(handlers) - handler_help)
    check(
        "chat: every handler is in the help",
        not unwired,
        ", ".join(unwired) or "none",
    )

    ghost_handlers = sorted(handler_help - set(handlers))
    check(
        "chat: every help entry is a wired handler",
        not ghost_handlers,
        ", ".join(ghost_handlers) or "none",
    )

    missing_routes = [route for route in routes if route not in docs]
    check(
        "http: every worker route appears in the docs",
        not missing_routes,
        ", ".join(missing_routes) or "none",
    )

    untested = sorted(name for name in cli if not mentions.get(name))
    covered = len(cli) - len(untested)
    return {
        "ok": True,
        "consistent": all(item["ok"] for item in checks),
        "checks": checks,
        "counts": {
            "cli_commands": len(cli),
            "help_entries": len(help_names),
            "chat_handlers": len(handlers),
            "http_routes": len(routes),
            "commands_with_a_test": covered,
        },
        "untested": untested,
        "handlers": handlers,
        "routes": routes,
        "disclosure": DISCLOSURE,
    }


def text(data=None):
    data = data if isinstance(data, dict) else audit()
    lines = ["CROSS-REFERENCE AUDIT (hand-written surfaces)"]
    for name, value in data["counts"].items():
        lines.append("  %-22s %d" % (name, value))
    lines.append("- checks:")
    for item in data["checks"]:
        lines.append("  %s %s (%s)" % (
            "PASS" if item["ok"] else "FAIL", item["name"], item["detail"],
        ))
    if data["untested"]:
        lines.append("- commands with no test mention (%d): %s" % (
            len(data["untested"]), ", ".join(data["untested"]),
        ))
    lines.append("- " + ("all wiring checks pass" if data["consistent"] else "gaps found"))
    lines.append("- boundary: " + DISCLOSURE)
    return "\n".join(lines)


def command(arg="", user=None):
    action = str(arg or "").strip().lower()
    if action in ("", "audit", "status", "show"):
        return text(audit())
    if action in ("cli", "commands"):
        return "\n".join("%-18s %s" % (name, "tested" if test_mentions().get(name) else "-")
                         for name in cli_commands())
    if action in ("chat", "handlers"):
        return "\n".join(chat_handlers())
    if action in ("http", "routes"):
        return "\n".join(http_routes())
    if action == "explain":
        return "\n".join([
            "CROSS-REFERENCE",
            "- surfaces: CLI commands, the CLI help text, chat handlers, chat help, "
            "worker routes, and the docs.",
            "- the audit fails when a command is missing from the help, a help entry is "
            "not a command, a chat handler is missing from the chat help, or a worker "
            "route is missing from the docs.",
            "- test coverage is reported, not enforced: a coverage number is a "
            "measurement, not a defect.",
            "- boundary: " + DISCLOSURE,
        ])
    return "Unknown xref command. Use audit, cli, chat, http, or explain."
