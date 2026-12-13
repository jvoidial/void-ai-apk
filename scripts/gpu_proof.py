#!/usr/bin/env python3
"""Run a reproducible GPU proof for VOIDAI GPT and VOIDAI BOT.

The proof records the GPU environment, builds and evaluates a VOIDAI GPT
checkpoint, builds the Astra artifact when requested, runs the BOT and release
alignment tests, and optionally builds the Python release artifacts.

It measures model capability and release reliability. It does not prove
sentience, consciousness, feelings, precognition, physical energy, or a mind
clone.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOUNDARIES = [
    "This is a capability and release-reliability proof, not a sentience proof.",
    "A checkpoint and benchmark score do not demonstrate consciousness, feelings, or phenomenal experience.",
    "Forecast metrics are estimates, not precognition.",
    "Resource and energy fields are compute budgets, not physical energy measurements.",
    "A digital-twin profile is not a mind clone or an identity copy.",
]


def run(command: list[str], *, capture: bool = False, env: dict | None = None) -> subprocess.CompletedProcess:
    printable = " ".join(str(part) for part in command)
    print("+ " + printable, flush=True)
    return subprocess.run(
        [str(part) for part in command],
        cwd=str(ROOT),
        check=True,
        text=True,
        capture_output=capture,
        env=env,
    )


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def gpu_report() -> dict:
    report = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "torch": None,
        "cuda_available": False,
        "cuda_version": None,
        "gpus": [],
    }
    try:
        import torch

        report["torch"] = torch.__version__
        report["cuda_available"] = bool(torch.cuda.is_available())
        report["cuda_version"] = getattr(torch.version, "cuda", None)
        if report["cuda_available"]:
            for index in range(torch.cuda.device_count()):
                props = torch.cuda.get_device_properties(index)
                report["gpus"].append({
                    "index": index,
                    "name": props.name,
                    "total_memory_bytes": int(props.total_memory),
                    "major": int(props.major),
                    "minor": int(props.minor),
                })
    except Exception as exc:
        report["torch_error"] = str(exc)
    if shutil.which("nvidia-smi"):
        try:
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
                text=True,
                capture_output=True,
                check=False,
            )
            report["nvidia_smi"] = result.stdout.strip().splitlines()
        except OSError:
            pass
    return report


def bot_tests() -> dict:
    env = os.environ.copy()
    python_path = str(ROOT / "python-src")
    env["PYTHONPATH"] = python_path + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    run(
        [sys.executable, "-m", "unittest", "tests.test_bot_cli", "tests.test_release_alignment", "-v"],
        env=env,
    )
    version = run(
        [sys.executable, "-m", "voidai.bot_cli", "--version"],
        capture=True,
        env=env,
    ).stdout.strip()
    return {
        "tests": ["tests.test_bot_cli", "tests.test_release_alignment"],
        "ok": True,
        "version": version,
    }


def python_release(out_dir: Path) -> dict:
    target = out_dir / "python"
    target.mkdir(parents=True, exist_ok=True)
    run([
        sys.executable, "-m", "pip", "wheel", ".",
        "--no-deps",
        "--no-build-isolation",
        "-w", str(target),
    ])
    run([sys.executable, "scripts/check_release_assets.py", str(target)])
    wheels = sorted(target.glob("*.whl"))
    return {
        "wheel": wheels[-1].name if wheels else "",
        "sha256": sha256(wheels[-1]) if wheels else "",
        "credential_scan": "clean",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default="dist/gpu-proof")
    parser.add_argument("--gpt-mode", choices=("auto", "tiny", "small", "base", "medium", "1b"), default="auto")
    parser.add_argument("--gpt-steps", type=int, default=200)
    parser.add_argument("--gpt-data", action="append", default=[])
    parser.add_argument("--astra-mode", choices=("auto", "tiny", "qlora"), default="auto")
    parser.add_argument("--astra-steps", type=int, default=200)
    parser.add_argument("--astra-data", default="")
    parser.add_argument("--skip-astra", action="store_true")
    parser.add_argument("--skip-bot", action="store_true")
    parser.add_argument("--python-release", action="store_true")
    parser.add_argument("--allow-cpu", action="store_true")
    args = parser.parse_args(argv)

    started = time.time()
    out_dir = Path(args.out_dir).expanduser()
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    environment = gpu_report()
    if not environment["cuda_available"] and not args.allow_cpu:
        raise SystemExit(
            "no CUDA device is visible; run this on a GPU host or pass --allow-cpu for a tiny smoke proof"
        )

    report = {
        "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "environment": environment,
        "gpt": {},
        "astra": {},
        "bot": {},
        "python_release": {},
        "boundaries": BOUNDARIES,
    }

    gpt_dir = out_dir / "gpt"
    gpt_command = [
        sys.executable, "scripts/voidai_gpt_build.py",
        "--mode", args.gpt_mode,
        "--steps", str(args.gpt_steps),
        "--out-dir", str(gpt_dir),
    ]
    for value in args.gpt_data:
        gpt_command.extend(["--data", value])
    run(gpt_command)
    gpt_manifest = read_json(gpt_dir / "manifest.json")
    result = gpt_manifest.get("result") or {}
    eval_path = Path(result.get("eval") or "")
    if eval_path and not eval_path.is_absolute():
        eval_path = ROOT / eval_path
    report["gpt"] = {
        "mode": gpt_manifest.get("mode"),
        "steps": gpt_manifest.get("steps"),
        "duration_seconds": gpt_manifest.get("duration_seconds"),
        "artifact": result.get("artifact"),
        "sha256": result.get("sha256"),
        "eval": read_json(eval_path) if eval_path.is_file() else {},
    }

    if not args.skip_astra:
        astra_dir = out_dir / "astra"
        astra_command = [
            sys.executable, "scripts/astra_full_build.py",
            "--mode", args.astra_mode,
            "--steps", str(args.astra_steps),
            "--skip-scan",
            "--out-dir", str(astra_dir),
        ]
        if args.astra_data:
            astra_command.extend(["--data", args.astra_data])
        run(astra_command)
        astra_manifest = read_json(astra_dir / "manifest.json")
        report["astra"] = {
            "mode": astra_manifest.get("mode"),
            "duration_seconds": astra_manifest.get("duration_seconds"),
            "result": astra_manifest.get("result") or {},
            "manifest": str(astra_dir / "manifest.json"),
        }

    if not args.skip_bot:
        report["bot"] = bot_tests()

    if args.python_release:
        report["python_release"] = python_release(out_dir)

    report["finished_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    report["duration_seconds"] = round(time.time() - started, 1)
    proof_path = out_dir / "gpu-proof.json"
    proof_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    proof_path.with_name(proof_path.name + ".sha256").write_text(
        "%s  %s\n" % (sha256(proof_path), proof_path.name), encoding="utf-8"
    )

    print(json.dumps({
        "proof": str(proof_path),
        "cuda": environment["cuda_available"],
        "gpus": [gpu["name"] for gpu in environment["gpus"]],
        "gpt_mode": report["gpt"].get("mode"),
        "astra_mode": report["astra"].get("mode"),
        "bot_ok": report["bot"].get("ok", False),
        "duration_seconds": report["duration_seconds"],
    }, indent=2))
    print("boundary: capability and release proof only; not sentience.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
