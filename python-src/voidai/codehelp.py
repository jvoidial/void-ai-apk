"""Deterministic code helper for VOIDAI.

Static inspection, syntax checks, scaffolds, traceback summaries, JSON
formatting, and regex tests. It never executes user code, never writes files,
and never uses the network.
"""

from __future__ import annotations

import ast
import json
import re
from typing import Any

DISCLOSURE = (
    "Static code helper. It does not execute code, write files, install "
    "packages, or use the network. Review generated scaffolds before running "
    "them, and treat regex testing as a convenience, not a hardened sandbox."
)

MAX_CODE = 200_000
MAX_PATTERN = 500
MAX_TEXT = 5_000
MAX_MATCHES = 50


class CodeError(ValueError):
    """Raised when a code input is invalid."""


def _code(value) -> str:
    text = str(value or "")
    if len(text) > MAX_CODE:
        raise CodeError("code is too large")
    return text


def outline(code, language="python") -> dict[str, Any]:
    text = _code(code)
    if not text.strip():
        raise CodeError("code is empty")
    items = []
    if str(language or "python").lower() in ("python", "py"):
        try:
            tree = ast.parse(text)
        except SyntaxError as exc:
            raise CodeError("syntax error: %s (line %s)" % (exc.msg, exc.lineno)) from exc
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                items.append({
                    "kind": "function",
                    "name": node.name,
                    "line": node.lineno,
                    "args": [argument.arg for argument in node.args.args],
                })
            elif isinstance(node, ast.ClassDef):
                items.append({
                    "kind": "class",
                    "name": node.name,
                    "line": node.lineno,
                    "bases": [ast.unparse(base) for base in node.bases],
                })
    else:
        patterns = (
            (r"\bfunction\s+([A-Za-z_$][\w$]*)\s*\(", "function"),
            (r"\bclass\s+([A-Za-z_$][\w$]*)", "class"),
            (r"\bconst\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?\(", "function"),
            (r"\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*\([^)]*\)\s*=>", "function"),
        )
        for pattern, kind in patterns:
            for match in re.finditer(pattern, text):
                items.append({
                    "kind": kind,
                    "name": match.group(1),
                    "line": text[:match.start()].count("\n") + 1,
                })
    items.sort(key=lambda item: (item["line"], item["name"]))
    return {"ok": True, "language": language, "items": items, "count": len(items), "disclosure": DISCLOSURE}


def lint_python(code) -> dict[str, Any]:
    text = _code(code)
    try:
        compile(text, "<voidai>", "exec")
    except SyntaxError as exc:
        return {
            "ok": False,
            "error": {
                "type": type(exc).__name__,
                "message": exc.msg,
                "line": exc.lineno,
                "offset": exc.offset,
                "text": (exc.text or "").rstrip(),
            },
            "disclosure": DISCLOSURE,
        }
    return {"ok": True, "message": "syntax ok", "lines": len(text.splitlines()), "disclosure": DISCLOSURE}


def scaffold_python(name, description="", kind="module") -> dict[str, Any]:
    safe = re.sub(r"[^A-Za-z0-9_]", "_", str(name or "").strip())
    if not safe or safe[0].isdigit():
        raise CodeError("name must start with a letter or underscore")
    doc = str(description or "").strip() or "%s module." % safe
    if str(kind or "module").lower() == "class":
        class_name = "".join(part.capitalize() for part in safe.split("_")) or "Thing"
        code = '"""%s"""\n\nfrom __future__ import annotations\n\n\nclass %s:\n    """%s"""\n\n    def __init__(self) -> None:\n        pass\n' % (
            doc, class_name, doc,
        )
        filename = safe + ".py"
    else:
        code = '"""%s"""\n\nfrom __future__ import annotations\n\n\ndef main() -> int:\n    """Run the module."""\n    print("%s ready")\n    return 0\n\n\nif __name__ == "__main__":\n    raise SystemExit(main())\n' % (
            doc, safe,
        )
        filename = safe + ".py"
    return {"ok": True, "filename": filename, "code": code, "disclosure": DISCLOSURE}


def scaffold_js(name, description="") -> dict[str, Any]:
    safe = re.sub(r"[^A-Za-z0-9_$]", "_", str(name or "").strip())
    if not safe or safe[0].isdigit():
        raise CodeError("name must start with a letter, underscore, or dollar sign")
    doc = str(description or "").strip() or "%s module." % safe
    code = "/** %s */\n\nexport function %s(...args) {\n  return args;\n}\n" % (doc, safe)
    return {"ok": True, "filename": safe + ".js", "code": code, "disclosure": DISCLOSURE}


def explain_error(traceback_text) -> dict[str, Any]:
    text = str(traceback_text or "")
    if not text.strip():
        raise CodeError("traceback is empty")
    frames = re.findall(r'File "([^"]+)", line (\d+), in (.+)', text)
    exception = None
    for line in reversed([line.strip() for line in text.splitlines() if line.strip()]):
        match = re.match(r"^([A-Za-z_][\w.]*(?:Error|Exception|Warning)?):\s*(.*)$", line)
        if match and not line.startswith("File "):
            exception = {"type": match.group(1), "message": match.group(2)}
            break
    return {
        "ok": True,
        "exception": exception,
        "frames": [{"file": file, "line": int(number), "function": function} for file, number, function in frames[-5:]],
        "disclosure": DISCLOSURE,
    }


def format_json(text) -> dict[str, Any]:
    raw = str(text or "")
    if not raw.strip():
        raise CodeError("JSON is empty")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        return {
            "ok": False,
            "error": {"message": exc.msg, "line": exc.lineno, "column": exc.colno},
            "disclosure": DISCLOSURE,
        }
    return {"ok": True, "json": json.dumps(data, indent=2, sort_keys=True), "disclosure": DISCLOSURE}


def regex_test(pattern, text, flags="") -> dict[str, Any]:
    raw_pattern = str(pattern or "")
    raw_text = str(text or "")
    if len(raw_pattern) > MAX_PATTERN:
        raise CodeError("pattern is too long")
    if len(raw_text) > MAX_TEXT:
        raise CodeError("text is too long")
    compiled_flags = 0
    if "i" in str(flags):
        compiled_flags |= re.IGNORECASE
    if "m" in str(flags):
        compiled_flags |= re.MULTILINE
    if "s" in str(flags):
        compiled_flags |= re.DOTALL
    try:
        compiled = re.compile(raw_pattern, compiled_flags)
    except re.error as exc:
        return {"ok": False, "error": str(exc), "disclosure": DISCLOSURE}
    matches = []
    for match in compiled.finditer(raw_text):
        matches.append({
            "match": match.group(0),
            "start": match.start(),
            "end": match.end(),
            "groups": list(match.groups()),
        })
        if len(matches) >= MAX_MATCHES:
            break
    return {"ok": True, "count": len(matches), "matches": matches, "disclosure": DISCLOSURE}


HOLYC_BOUNDARY = (
    "HolyC is the language of TempleOS, written by Terry A. Davis. This is a "
    "historical and educational reference. VOIDAI does not ship TempleOS, a "
    "HolyC compiler, or a JIT, and never executes the example. The code is not "
    "a scripture, a proof, or a religious claim."
)

HOLYC_REFERENCE = {
    "ok": True,
    "language": "HolyC",
    "origin": "TempleOS (Terry A. Davis, 2003-2013)",
    "status": "historical/educational reference; not executed, compiled, or shipped here",
    "syntax": [
        "C-like syntax, JIT-compiled inside TempleOS.",
        'U0 is void; I64 is a 64-bit signed integer; U8 is an unsigned 8-bit integer.',
        "A typical entry point is U0 Main().",
        'Print("text\\n"); writes to the TempleOS console.',
        "Doc and CDoc macros attach inline documentation.",
    ],
    "example": 'U0 Main()\n{\n  Print("Hello, world!\\n");\n}\n',
    "boundary": HOLYC_BOUNDARY,
}


def holyc_reference() -> dict[str, Any]:
    return dict(HOLYC_REFERENCE)


def holyc_text(data=None) -> str:
    data = data if isinstance(data, dict) else holyc_reference()
    lines = [
        "HOLYC / TEMPLEOS REFERENCE (historical, not executed)",
        "- origin: %s" % data["origin"],
        "- status: %s" % data["status"],
        "- syntax:",
    ]
    lines.extend("  - " + item for item in data["syntax"])
    lines.append("- example:")
    lines.extend("  " + line for line in data["example"].rstrip("\n").splitlines())
    lines.append("- boundary: " + data["boundary"])
    return "\n".join(lines)


_REVIEW_RULES = (
    ("high", r"\b(?:eval|exec)\s*\(", "dynamic code execution"),
    ("high", r"\bshell\s*=\s*True\b", "subprocess shell=True"),
    ("high", r"\bpickle\.loads?\s*\(", "untrusted pickle deserialisation"),
    ("medium", r"\byaml\.load\s*\(", "yaml.load without SafeLoader"),
    ("medium", r"^\s*except\s*:\s*$", "bare except"),
    ("medium", r"^\s*except\s+Exception\s*:\s*pass\s*$", "silent exception"),
    ("high", r"(?i)\b(?:api[_-]?key|secret|password|token)\b\s*=\s*['\"][^'\"]{8,}['\"]", "possible hardcoded credential"),
    ("low", r"\b(?:TODO|FIXME|XXX)\b", "unfinished marker"),
)


def review(code, language="python") -> dict[str, Any]:
    """Static review only. It never runs the code and never prints a secret value."""
    text = _code(code)
    if not text.strip():
        raise CodeError("code is empty")
    lines = text.splitlines()
    findings = []
    severity_weight = {"high": 25, "medium": 10, "low": 3}
    for severity, pattern, message in _REVIEW_RULES:
        for match in re.finditer(pattern, text, re.MULTILINE):
            line = text[:match.start()].count("\n") + 1
            excerpt = ""
            if "credential" not in message and line - 1 < len(lines):
                excerpt = lines[line - 1].strip()[:120]
            findings.append({
                "severity": severity,
                "line": line,
                "issue": message,
                "excerpt": excerpt,
            })
    functions = classes = 0
    if str(language or "python").lower() in ("python", "py"):
        try:
            tree = ast.parse(text)
            functions = sum(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) for node in ast.walk(tree))
            classes = sum(isinstance(node, ast.ClassDef) for node in ast.walk(tree))
        except SyntaxError:
            pass
    findings.sort(key=lambda item: (item["line"], item["issue"]))
    long_lines = [index + 1 for index, line in enumerate(lines) if len(line) > 120]
    score = max(0, 100 - sum(severity_weight[item["severity"]] for item in findings))
    return {
        "ok": True,
        "language": language,
        "metrics": {
            "lines": len(lines),
            "nonblank": sum(1 for line in lines if line.strip()),
            "functions": functions,
            "classes": classes,
            "long_lines": len(long_lines),
            "max_line": max((len(line) for line in lines), default=0),
        },
        "findings": findings,
        "count": len(findings),
        "score": score,
        "disclosure": DISCLOSURE,
    }


def review_text(data) -> str:
    metrics = data["metrics"]
    lines = [
        "STATIC CODE REVIEW",
        "- lines=%d nonblank=%d functions=%d classes=%d long_lines=%d max_line=%d"
        % (metrics["lines"], metrics["nonblank"], metrics["functions"], metrics["classes"], metrics["long_lines"], metrics["max_line"]),
        "- score=%d/100 findings=%d" % (data["score"], data["count"]),
    ]
    for item in data["findings"]:
        lines.append("  [%s] line %d: %s" % (item["severity"], item["line"], item["issue"]))
    if not data["findings"]:
        lines.append("  no static findings")
    lines.append(DISCLOSURE)
    return "\n".join(lines)


def text() -> str:
    lines = [
        "VOIDAI code (static, no execution):",
        "- outline --file PATH [--language python|javascript]",
        "- lint --file PATH",
        "- scaffold NAME [--description TEXT] [--kind module|class] [--language python|javascript]",
        "- error --file TRACEBACK",
        "- json --file DATA.json",
        "- regex PATTERN TEXT [--flags i]",
        "- review --file PATH [--language python] — static findings, never executes",
        "- holyc — bounded HolyC/TempleOS reference (no execution)",
        "",
        DISCLOSURE,
    ]
    return "\n".join(lines)
