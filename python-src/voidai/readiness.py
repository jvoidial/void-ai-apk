"""Whole-system readiness audit.

It aggregates the existing version, cross-reference, and coherence audits with
the source-surface, preview-artifact, and production-data checks. It never
calls the network and never claims that a preview checkpoint is production.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import coherence, hardware, versions, xref

ROOT = Path(__file__).resolve().parent.parent.parent

SURFACES = (
    ("android UI", "android-app/app/src/main/assets/index.html"),
    ("cloudflare worker", "cloudflare-worker/worker.js"),
    ("python core", "python-src/voidai/__init__.py"),
    ("desktop client", "python-src/voidai_desktop/__init__.py"),
    ("ios project", "ios-app/project.yml"),
)

COMMUNICATION_SURFACES = (
    ("python persona", "python-src/voidai/persona.py"),
    ("python PHB", "python-src/voidai/phb.py"),
    ("cloudflare worker prompt", "cloudflare-worker/worker.js"),
    ("shared mobile/iOS UI", "android-app/app/src/main/assets/index.html"),
)

PREVIEW_DIR = Path("dist/voidasi-gpt-0.6b-v3")
PREVIEW_FILES = (
    "publish/model.safetensors",
    "publish/README.md",
    "training_report.json",
    "eval.json",
)

PRODUCTION_DIR = Path("dist/voidasi-gpt-8b")
PRODUCTION_FILES = (
    "merged/config.json",
    "merged/model.safetensors",
    "training_report.json",
)

TARGET_TRAIN_EXAMPLES = 5000


def _count_rows(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open(encoding="utf-8", errors="replace") as handle:
        return sum(1 for line in handle if line.strip())


def audit(run_tests: bool = False) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    blockers: list[str] = []

    for name, relative in SURFACES:
        path = ROOT / relative
        checks.append({"name": "surface: %s" % name, "ok": path.exists(), "detail": relative})
        if not path.exists():
            blockers.append("missing source surface: %s" % relative)

    for name, relative in COMMUNICATION_SURFACES:
        path = ROOT / relative
        text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
        ok = "I am VOIDAI Astra, also called Alice" in text
        checks.append({"name": "identity: %s" % name, "ok": ok, "detail": relative})
        if not ok:
            blockers.append("canonical identity is missing from %s" % relative)

    for name, function in (("versions", versions.audit), ("xref", xref.audit), ("coherence", coherence.report)):
        try:
            report = function()
            ok = bool(report.get("ok"))
            failed = [item["name"] for item in report.get("checks", []) if not item.get("ok")]
            checks.append({
                "name": name,
                "ok": ok,
                "detail": "all checks pass" if ok else ", ".join(failed[:3]) or "failed",
            })
            if not ok:
                blockers.append("%s audit failed" % name)
        except Exception as exc:  # noqa: BLE001 - an audit must report, not crash
            checks.append({"name": name, "ok": False, "detail": str(exc)})
            blockers.append("%s audit raised %s" % (name, type(exc).__name__))

    preview_missing = [item for item in PREVIEW_FILES if not (ROOT / PREVIEW_DIR / item).exists()]
    checks.append({
        "name": "preview artifacts",
        "ok": not preview_missing,
        "detail": "complete" if not preview_missing else "missing: " + ", ".join(preview_missing),
    })
    if preview_missing:
        blockers.append("preview artifacts incomplete: " + ", ".join(preview_missing))

    hw = hardware.summary()
    cuda = bool(hw["accelerators"].get("cuda"))
    checks.append({
        "name": "compute",
        "ok": cuda,
        "detail": "CUDA available" if cuda else "CPU only; production QLoRA needs a CUDA GPU",
    })
    if not cuda:
        blockers.append("no CUDA GPU; production QLoRA cannot run on this host")

    data_dir = ROOT / "training/data/v2"
    if not (data_dir / "train.jsonl").is_file():
        data_dir = ROOT / "training/data/cpu-preview"
    train_rows = _count_rows(data_dir / "train.jsonl")
    data_ok = train_rows >= TARGET_TRAIN_EXAMPLES
    checks.append({
        "name": "production data",
        "ok": data_ok,
        "detail": "%d train rows from %s; target >= %d" % (train_rows, data_dir.relative_to(ROOT), TARGET_TRAIN_EXAMPLES),
    })
    if not data_ok:
        blockers.append("production data is %d rows; need at least %d" % (train_rows, TARGET_TRAIN_EXAMPLES))

    production_missing = [item for item in PRODUCTION_FILES if not (ROOT / PRODUCTION_DIR / item).exists()]
    checks.append({
        "name": "production artifacts",
        "ok": not production_missing,
        "detail": "complete" if not production_missing else "missing: " + ", ".join(production_missing),
    })
    if production_missing:
        blockers.append("8B production artifacts are absent")

    if run_tests:
        import subprocess
        import sys

        completed = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=600,
        )
        checks.append({
            "name": "unit tests",
            "ok": completed.returncode == 0,
            "detail": "all tests pass" if completed.returncode == 0 else "tests failed",
        })
        if completed.returncode != 0:
            blockers.append("unit tests failed")

    local_ok = all(
        item["ok"]
        for item in checks
        if item["name"] not in ("preview artifacts", "production data", "production artifacts", "compute")
    )
    return {
        "ok": local_ok,
        "production_ready": data_ok and not production_missing and cuda,
        "checks": checks,
        "blockers": blockers,
        "counts": {
            "train_rows": train_rows,
            "target_train_rows": TARGET_TRAIN_EXAMPLES,
            "surfaces": len(SURFACES),
        },
        "paths": {
            "preview": str(PREVIEW_DIR),
            "production": str(PRODUCTION_DIR),
        },
        "disclosure": (
            "Readiness is a local wiring and artifact audit. It does not train a model, "
            "does not call a provider, and does not claim superintelligence or sentience."
        ),
    }


def text(report: dict[str, Any] | None = None) -> str:
    data = report if isinstance(report, dict) else audit()
    lines = [
        "VOIDAI SYSTEM READINESS",
        "- local wiring: %s" % ("PASS" if data["ok"] else "FAIL"),
        "- production model: %s" % ("READY" if data["production_ready"] else "NOT READY"),
        "- checks:",
    ]
    for item in data["checks"]:
        lines.append("  [%s] %s - %s" % ("PASS" if item["ok"] else "FAIL", item["name"], item["detail"]))
    if data["blockers"]:
        lines.append("- blockers:")
        lines.extend("  - " + item for item in data["blockers"])
    lines.append("- boundary: " + data["disclosure"])
    return "\n".join(lines)


def json_text(report: dict[str, Any] | None = None) -> str:
    data = report if isinstance(report, dict) else audit()
    return json.dumps(data, indent=2, sort_keys=True)
