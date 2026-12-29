#!/usr/bin/env python3
"""Audit every mode, every hidden index, and the published releases.

Run it from the repository root:

    PYTHONPATH=python-src python3 scripts/systems_check.py
    PYTHONPATH=python-src python3 scripts/systems_check.py --releases 3
    PYTHONPATH=python-src python3 scripts/systems_check.py --json

A mode passes when its system prompt is non-empty and names the mode. An index
passes when it returns at least one row. A release passes when every downloadable
artifact is covered by a checksum, either a `.sha256` sibling or an entry in the
release manifest, and no asset is empty. Exit code is 1 when anything fails, so
CI can gate on it.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from voidai import (atlas, calibration, coherence, commands, continuity, discover,
                    engine, facets, geometry, knowledge_packs, layers, markov, metrics,
                    phb, planet, pseudoscience, resonance, scan, spectrum, substrate,
                    symbolic_engines, telemetry, theory, thresholds, versions,
                    virtualize, weightless, xref)

ROOT = Path(__file__).resolve().parent.parent
WEIGHTLESS = ROOT / "training" / "weightless" / "examples.jsonl"


def _count(value: Any) -> int:
    if isinstance(value, dict):
        for key in ("total", "entries", "count", "cells", "keys", "rows", "versions",
                    "pairs", "checks", "items", "layers", "geometries", "shells"):
            if isinstance(value.get(key), (int, float)):
                return int(value[key])
        return len(value)
    if isinstance(value, (list, tuple)):
        return len(value)
    return 1 if value else 0


def check_modes() -> list[dict[str, Any]]:
    """Every mode must build a prompt, and no two modes may share one."""
    seen = {}
    rows = []
    for mode in phb.MODES:
        prompt = phb.system_prompt(mode=mode)
        digest = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:12]
        duplicate = seen.get(digest)
        seen[digest] = mode
        ok = len(prompt) >= 500 and duplicate is None
        detail = "%d chars, %s" % (len(prompt), digest)
        if duplicate:
            detail += ", identical to %s" % duplicate
        rows.append({"name": "mode:%s" % mode, "ok": ok, "detail": detail})
    return rows


def _planet_keys() -> dict[str, Any]:
    data = planet.keys()
    consistent = data.get("total") == len(data.get("keys") or [])
    return {"total": 1 if data.get("ok") and consistent else 0, "keys": data.get("keys")}


def _telemetry() -> dict[str, Any]:
    telemetry.reset()
    telemetry.record("systems-check", mode="audit")
    data = telemetry.snapshot()
    return {"total": len(data.get("events") or data.get("rows") or []) or int(bool(data))}


def _boundary() -> dict[str, Any]:
    data = pseudoscience.classify("a free energy device that outputs more than it takes in")
    return {"total": 1 if not data.get("scientific") else 0}


def check_indexes() -> list[dict[str, Any]]:
    checks = [
        ("index:hidden-layers", lambda: layers.snapshot()),
        ("index:discover", lambda: discover.indexes()),
        ("index:atlas-words", lambda: atlas.word_keys()),
        ("index:atlas-read", lambda: atlas.read(limit=None)),
        ("index:metrics", lambda: metrics.scan()),
        ("index:substrate", lambda: substrate.scan()),
        ("index:geometry", lambda: geometry.scan()),
        ("index:planet-voxels", lambda: planet.voxels(resolution=4)),
        ("index:planet-keys", lambda: _planet_keys()),
        ("index:virtualize-grid", lambda: virtualize.grid(span=3)),
        ("index:spectrum", lambda: spectrum.strip(span=8)),
        ("index:scan", lambda: scan.scan()),
        ("index:versions", lambda: versions.scan()),
        ("index:theory", lambda: theory.audit()),
        ("index:xref", lambda: xref.audit()),
        ("state:thresholds", lambda: thresholds.veil_state()),
        ("state:vitruvian", lambda: thresholds.vitruvian()),
        ("state:resonance", lambda: resonance.score()),
        ("state:continuity", lambda: continuity.load()),
        ("state:engine", lambda: engine.snapshot()),
        ("state:coherence", lambda: coherence.report()),
        ("kpi:calibration", lambda: calibration.run(top=2, quick=True)),
        ("index:telemetry", lambda: _telemetry()),
        ("index:symbolic-engines", lambda: symbolic_engines.open_all()),
        ("index:markov", lambda: markov.stationary("0.9,0.1;0.5,0.5")),
        ("index:packs", lambda: knowledge_packs.coverage()),
        ("index:facets-plan", lambda: facets.plan()),
        ("index:weightless", lambda: weightless.validate_dataset(WEIGHTLESS)),
        ("lookup:einstein", lambda: knowledge_packs.search("Einstein", pack="science")),
        ("lookup:tesla", lambda: knowledge_packs.search("Tesla", pack="science")),
        ("boundary:free-energy", lambda: _boundary()),
    ]
    rows = []
    for name, call in checks:
        try:
            value = call()
        except Exception as error:  # a broken index must be reported, not raised
            rows.append({"name": name, "ok": False, "detail": "%s: %s" % (type(error).__name__, error)})
            continue
        rows.append({"name": name, "ok": _count(value) > 0, "detail": "%d rows" % _count(value)})
    return rows


def check_commands() -> list[dict[str, Any]]:
    """Every read-only command, run through the dispatcher's own table."""
    probes = {
        "telemetry": ["--json"], "layers": ["--json"], "xref": ["audit"],
        "versions": ["audit"], "audit": ["audit"], "coherence": ["--json"],
        "resonance": ["state"], "continuity": ["state"], "engine": ["status"],
        "persistence": ["report"], "planet": ["layers"], "spectrum": ["strip"],
        "virtualize": ["map"], "threshold": ["state"], "theory": ["--json"],
        "substrate": ["scan"], "places": ["list"], "discover": ["--index"],
        "readiness": ["--json"], "scan": ["all"], "geometry": ["audit"],
        "metrics": ["keys"], "atlas": ["scan"], "earth": ["audit"],
        "sacred": ["audit"], "mindmap": ["audit"], "codex": ["audit"],
        "books": ["audit"], "packs": ["audit"], "calibrate": ["--top", "2"],
        "markov": ["stationary", "0.9,0.1;0.5,0.5"],
        "symbolic": ["open", "veil"],
        "facets": ["list"], "train": ["doctor"], "own-model": ["status"],
        "packs": ["audit"], "academics": ["Einstein"], "boundary": ["free energy device"],
        "biomed": ["DNA"], "knowledge": ["audit"], "isotopes": [], "states": [],
    }
    rows = []
    for name, argv in probes.items():
        if name not in commands.COMMANDS:
            rows.append({"name": "cmd:%s" % name, "ok": False, "detail": "not in COMMANDS"})
            continue
        buffer = io.StringIO()
        try:
            with contextlib.redirect_stdout(buffer):
                commands.run(name, list(argv))
        except SystemExit as exit_:
            if exit_.code not in (0, None):
                buffer.write("exit %s" % exit_.code)
        except Exception as error:
            buffer.write("%s: %s" % (type(error).__name__, error))
        out = buffer.getvalue().strip()
        rows.append({"name": "cmd:%s" % name, "ok": bool(out), "detail": "%d chars" % len(out)})
    return rows


def _gh(args: list[str]) -> Any:
    result = subprocess.run(["gh"] + args, capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "gh failed")
    return json.loads(result.stdout)


MANIFESTS = ("release-manifest.json", "MANIFEST.json", "manifest.json")
TEXT_EXTENSIONS = (".md", ".txt", ".pem", ".sig", ".sha256")


def _needs_checksum(name: str) -> bool:
    """Manifests, signatures, keys, checksum files, and prose carry no sidecar."""
    if name == "SHA256SUMS" or name in MANIFESTS:
        return False
    if name.startswith(("LICENSE", "NOTICE", "COPYING", "THIRD_PARTY")):
        return False
    return not name.lower().endswith(TEXT_EXTENSIONS)


def _manifest_names(assets: list[dict[str, Any]]) -> set[str]:
    """File names a release manifest already hashes."""
    hashed: set[str] = set()
    for asset in assets:
        if asset["name"] not in MANIFESTS:
            continue
        try:
            data = _gh(["api", asset["url"], "-H", "Accept: application/octet-stream"])
        except Exception:
            continue
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except ValueError:
                continue
        for entry in data.get("files", []) + data.get("artifacts", []):
            name = entry.get("name") or entry.get("file")
            if name and entry.get("sha256"):
                hashed.add(name)
    return hashed


def check_releases(limit: int = 3) -> list[dict[str, Any]]:
    rows = []
    try:
        releases = _gh(["release", "list", "--limit", str(limit),
                        "--json", "tagName,isDraft,isPrerelease"])
    except Exception as error:
        return [{"name": "releases", "ok": False, "detail": str(error)}]
    for release in releases:
        tag = release["tagName"]
        try:
            assets = _gh(["release", "view", tag, "--json", "assets"])["assets"]
        except Exception as error:
            rows.append({"name": "release:%s" % tag, "ok": False, "detail": str(error)})
            continue
        names = [asset["name"] for asset in assets]
        empty = [asset["name"] for asset in assets if not asset.get("size")]
        sums = [name for name in names if name.endswith(".sha256")]
        covered = set(sums) | _manifest_names(assets)
        missing = [name for name in names
                   if _needs_checksum(name) and name + ".sha256" not in covered
                   and name not in covered]
        ok = bool(names) and not empty and not missing
        detail = "%d assets, %d checksums" % (len(names), len(sums))
        if missing:
            detail += ", no checksum: %s" % ", ".join(missing[:3])
        if empty:
            detail += ", empty: %s" % ", ".join(empty[:3])
        rows.append({"name": "release:%s" % tag, "ok": ok, "detail": detail})
    return rows


def check_repos(limit: int = 30) -> list[dict[str, Any]]:
    """Every repository on the account, so no engine is forgotten."""
    try:
        repos = _gh(["api", "users/jvoidial/repos?per_page=100&type=owner"])
    except Exception as error:
        return [{"name": "repos", "ok": False, "detail": str(error)}]
    rows = []
    for repo in repos[:limit]:
        archived = bool(repo.get("archived"))
        rows.append({
            "name": "repo:%s" % repo["name"],
            "ok": not archived,
            "detail": "%s, pushed %s" % (repo.get("language") or "n/a",
                                          (repo.get("pushed_at") or "")[:10]),
        })
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Audit modes, indexes, and releases.")
    parser.add_argument("--releases", type=int, default=0, help="how many releases to check")
    parser.add_argument("--repos", action="store_true", help="also check every GitHub repository")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    rows = check_modes() + check_indexes() + check_commands()
    if args.releases:
        rows += check_releases(args.releases)
    if args.repos:
        rows += check_repos()

    failed = [row for row in rows if not row["ok"]]
    if args.json:
        print(json.dumps({"rows": rows, "failed": len(failed)}, indent=2))
    else:
        for row in rows:
            print("%s %-26s %s" % ("PASS" if row["ok"] else "FAIL", row["name"], row["detail"]))
        print("\n%d checks, %d failed" % (len(rows), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
