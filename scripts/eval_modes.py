#!/usr/bin/env python3
"""Audit the VOIDAI modes for capability coverage and surface alignment."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import phb  # noqa: E402

WORKER = ROOT / "cloudflare-worker" / "worker.js"

CAPABILITIES = {
    "fast": ("direct", "efficient", "no preamble"),
    "deep": ("step by step", "reasoning", "verify"),
    "research": ("cite", "source", "conflict"),
    "companion": ("warm", "tone", "attentive"),
    "coder": ("runnable", "code", "fence"),
    "ultra": ("concise", "short paragraph", "no preamble"),
    "mini": ("smallest correct", "one sentence", "compact"),
    "github": ("repository", "files", "paths", "minimal"),
    "predict": ("horizon", "scenario", "leading indicator", "falsifier", "confidence"),
    "protein": ("benign", "non-pathogenic", "wet-lab", "refuse", "pathogen"),
    "builder": ("runnable", "self-contained", "objects", "physics", "budget"),
    "geometric": ("simulate", "deterministic", "unlocked", "svg", "adapt"),
    "mythic": ("index", "calculation", "forecast", "mythic", "gap"),
}


def worker_keys(source, name):
    match = re.search(r"const %s = \{(.*?)\n  \};" % name, source, re.S)
    if not match:
        return set()
    return set(re.findall(r"^\s{4}([a-z]+):", match.group(1), re.M))


def evaluate():
    modes = {}
    for mode, instruction in phb.MODES.items():
        text = instruction.lower()
        required = CAPABILITIES[mode]
        covered = [item for item in required if item in text]
        missing = [item for item in required if item not in text]
        modes[mode] = {
            "covered": covered,
            "missing": missing,
            "score": round(len(covered) / len(required), 4),
        }

    aliases = {
        alias: target for alias, target in phb.MODE_ALIASES.items()
        if target not in phb.MODES
    }
    circuits = {
        mode: value for mode, value in phb.MODE_CIRCUITS.items()
        if mode not in phb.MODES
    }
    circuit_names = set()
    for value in phb.MODE_CIRCUITS.values():
        if isinstance(value, str):
            circuit_names.update(re.split(r"\s*\+\s*", value))
        else:
            circuit_names.update(value)
    unknown_circuits = sorted(circuit_names - set(phb.CIRCUITS))

    source = WORKER.read_text(encoding="utf-8")
    worker_instructions = worker_keys(source, "modeInstructions")
    worker_circuits = worker_keys(source, "modeCircuits")
    expected = set(phb.MODES)
    return {
        "modes": modes,
        "total": len(phb.MODES),
        "complete": sum(1 for row in modes.values() if not row["missing"]),
        "aliases": len(phb.MODE_ALIASES),
        "bad_aliases": aliases,
        "bad_circuits": circuits,
        "unknown_circuits": unknown_circuits,
        "worker_instructions": sorted(worker_instructions),
        "worker_circuits": sorted(worker_circuits),
        "missing_worker_instructions": sorted(expected - worker_instructions),
        "extra_worker_instructions": sorted(worker_instructions - expected),
        "missing_worker_circuits": sorted(expected - worker_circuits),
        "extra_worker_circuits": sorted(worker_circuits - expected),
        "passed": (
            all(not row["missing"] for row in modes.values())
            and not aliases
            and not circuits
            and not unknown_circuits
            and worker_instructions == expected
            and worker_circuits == expected
        ),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    data = evaluate()
    if args.json:
        print(json.dumps(data, indent=2, sort_keys=True))
    else:
        print("VOIDAI MODE CAPABILITY AUDIT")
        print("- modes: %d" % data["total"])
        print("- local instructions complete: %d/%d" % (data["complete"], data["total"]))
        print("- aliases: %d, invalid: %d" % (data["aliases"], len(data["bad_aliases"])))
        print("- circuits: %d, invalid: %d" % (
            len(phb.MODE_CIRCUITS), len(data["bad_circuits"]),
        ))
        print("- unknown circuit names: %s" % (", ".join(data["unknown_circuits"]) or "none"))
        print("- worker instructions aligned: %s" % (
            "yes" if not data["missing_worker_instructions"] and not data["extra_worker_instructions"] else "no"
        ))
        print("- worker circuits aligned: %s" % (
            "yes" if not data["missing_worker_circuits"] and not data["extra_worker_circuits"] else "no"
        ))
        for mode, row in data["modes"].items():
            state = "OK" if not row["missing"] else "MISSING " + ", ".join(row["missing"])
            print("- %-9s %.0f%%  %s" % (mode, row["score"] * 100, state))
        if data["missing_worker_instructions"]:
            print("- missing worker instructions: " + ", ".join(data["missing_worker_instructions"]))
        if data["extra_worker_instructions"]:
            print("- extra worker instructions: " + ", ".join(data["extra_worker_instructions"]))
        if data["missing_worker_circuits"]:
            print("- missing worker circuits: " + ", ".join(data["missing_worker_circuits"]))
        if data["extra_worker_circuits"]:
            print("- extra worker circuits: " + ", ".join(data["extra_worker_circuits"]))
        print("PASS" if data["passed"] else "FAIL")
        print(
            "This audits instruction coverage and cross-surface alignment. "
            "It does not measure model intelligence or claim superintelligence."
        )
    return 0 if data["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
