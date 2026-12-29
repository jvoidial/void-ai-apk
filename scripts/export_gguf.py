#!/usr/bin/env python3
"""Turn a VOIDASI Hugging Face checkpoint into quantized GGUF and measure it.

This is the lane that runs on llama.cpp: CPU, a small GPU, an Android or iOS
device. It converts a merged checkpoint to GGUF, quantizes it, optionally
benchmarks it, and writes a manifest with the exact serving command.

    # plan only, nothing is written
    python3 scripts/export_gguf.py --model /path/to/voidasi-gpt-0.6b \
        --out /tmp/gguf --quant Q4_K_M --plan

    # convert, quantize, benchmark
    python3 scripts/export_gguf.py --model /path/to/voidasi-gpt-0.6b \
        --out /tmp/gguf --quant Q4_K_M --bench --json

The script never downloads weights and never uploads them. Point `--model` at a
local directory that holds `config.json` and the `*.safetensors` shards, and
publish the result yourself with the command the manifest prints.

Sizes are estimates from a measured bits-per-weight table, within about ten per
cent on dense decoders. A real file on disk is always the authority.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import struct
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

MANIFEST_SCHEMA = "voidasi.gguf-lane/1"

# bits per parameter, including the mixed-precision tensors llama.cpp keeps at a
# higher type than the name suggests. Calibrated on Qwen3-0.6B to within 1 per
# cent of the files this script produced.
QUANT_FORMATS = {
    "Q2_K": {"bits": 3.90, "imatrix": False,
             "note": "Smallest K-quant. Noticeable quality loss at 0.6B."},
    "Q3_K_M": {"bits": 4.60, "imatrix": False,
               "note": "Rarely worth it over Q4_K_M below 3B."},
    "Q4_0": {"bits": 4.80, "imatrix": False,
             "note": "Legacy 4-bit. Slower than Q4_K_M on most CPUs."},
    "Q4_K_M": {"bits": 5.25, "imatrix": False,
               "note": "Default production quant. Best size and quality balance."},
    "Q5_K_M": {"bits": 5.90, "imatrix": False,
               "note": "Small quality gain over Q4_K_M for about 12 per cent size."},
    "Q6_K": {"bits": 6.60, "imatrix": False,
             "note": "Near-lossless below 1B; larger than Q8_0 needs."},
    "Q8_0": {"bits": 8.50, "imatrix": False,
             "note": "Reference quant for evaluation baselines."},
    "F16": {"bits": 16.0, "imatrix": False,
            "note": "Unquantized. Mostly useful to compare against."},
    "BF16": {"bits": 16.0, "imatrix": False,
             "note": "Unquantized, as converted from the safetensors checkpoint."},
    "IQ2_M": {"bits": 3.20, "imatrix": True,
              "note": "Importance-matrix quant. Needs --imatrix."},
    "IQ3_XXS": {"bits": 3.60, "imatrix": True,
                "note": "Importance-matrix quant. Needs --imatrix."},
    "IQ4_XS": {"bits": 4.60, "imatrix": True,
               "note": "Importance-matrix quant. Needs --imatrix."},
}

DTYPE_BYTES = {
    "F64": 8, "I64": 8, "F32": 4, "I32": 4, "F16": 2, "BF16": 2, "I16": 2,
    "I8": 1, "U8": 1, "BOOL": 1, "F8_E4M3": 1, "F8_E5M2": 1,
}

LIMITS = (
    "This is a conversion and quantization lane. It does not improve a model; "
    "it makes an existing one fit and run faster.",
    "Quality follows the checkpoint. A 0.6B preview stays a 0.6B preview at any quant.",
    "A row marked size_is_estimate is an estimate. The file on disk is the authority.",
    "Importance-matrix quants (IQ*) need an imatrix file produced on real text; "
    "without one llama-quantize refuses them.",
)


def _fail(message: str) -> None:
    raise SystemExit("error: " + message)


def quant_format(name: str) -> dict:
    key = name.upper()
    if key not in QUANT_FORMATS:
        raise ValueError(
            "unknown quant %r; choose from %s" % (name, ", ".join(sorted(QUANT_FORMATS)))
        )
    return dict(QUANT_FORMATS[key], name=key)


def estimate_bytes(params: int, quant: str) -> int:
    """Estimated on-disk size of the quantized file."""
    fmt = quant_format(quant)
    return int(round(params * fmt["bits"] / 8.0))


def count_params(model_dir: Path) -> int:
    """Exact parameter count from the safetensors headers, without loading them."""
    total = 0
    found = False
    for path in sorted(Path(model_dir).glob("*.safetensors")):
        with path.open("rb") as handle:
            header_len = struct.unpack("<Q", handle.read(8))[0]
            header = json.loads(handle.read(header_len))
        for key, meta in header.items():
            if key == "__metadata__":
                continue
            found = True
            dtype_bytes = DTYPE_BYTES.get(meta.get("dtype"))
            if dtype_bytes is None:
                raise ValueError("%s: unsupported dtype %r" % (path.name, meta.get("dtype")))
            count = 1
            for dim in meta.get("shape", []):
                count *= int(dim)
            total += count
    if not found:
        _fail("no *.safetensors shards in %s" % model_dir)
    return total


def _exe(llama_cpp: Path, name: str, strict: bool = True) -> Path:
    for candidate in (llama_cpp / "build" / "bin" / name, llama_cpp / name):
        if candidate.is_file():
            return candidate
    on_path = shutil.which(name)
    if on_path:
        return Path(on_path)
    if not strict:
        return llama_cpp / "build" / "bin" / name
    _fail("%s not found under %s or on PATH" % (name, llama_cpp))


def build_steps(
    model_dir: Path,
    out_dir: Path,
    quants: list[str],
    llama_cpp: Path,
    imatrix: Path | None = None,
    bench: bool = False,
    threads: int = 0,
    strict: bool = True,
) -> list[dict]:
    """The ordered commands that produce the artifacts."""
    base = Path(model_dir).name
    source = out_dir / ("%s-bf16.gguf" % base)
    steps = [
        {
            "step": "convert",
            "detail": "write a BF16 GGUF from the safetensors checkpoint",
            "output": str(source),
            "command": [
                sys.executable, str(llama_cpp / "convert_hf_to_gguf.py"),
                str(model_dir), "--outtype", "bf16", "--outfile", str(source),
            ],
        }
    ]
    for quant in quants:
        fmt = quant_format(quant)
        if fmt["name"] in ("F16", "BF16"):
            continue
        target = out_dir / ("%s-%s.gguf" % (base, fmt["name"]))
        command = [
            str(_exe(llama_cpp, "llama-quantize", strict)), str(source), str(target),
            fmt["name"],
        ]
        if fmt["imatrix"]:
            if imatrix is None:
                _fail("%s needs an importance matrix; pass --imatrix FILE" % fmt["name"])
            command += ["--imatrix", str(imatrix)]
        steps.append({
            "step": "quantize",
            "detail": fmt["note"],
            "quant": fmt["name"],
            "output": str(target),
            "command": command,
        })
    if bench:
        for step in steps:
            if step["step"] != "quantize":
                continue
            command = [
                str(_exe(llama_cpp, "llama-bench", strict)), "-m", step["output"],
                "-p", "128", "-n", "64", "-r", "3", "-o", "json",
            ]
            if threads:
                command += ["-t", str(threads)]
            steps.append({
                "step": "bench",
                "detail": "prompt and generation throughput on this machine",
                "quant": step["quant"],
                "output": step["output"],
                "command": command,
            })
    return steps


def serve_command(
    gguf: Path,
    host: str = "127.0.0.1",
    port: int = 8080,
    context: int = 8192,
    threads: int = 0,
    kv_cache: str | None = None,
    draft: Path | None = None,
    gpu_layers: int = 0,
) -> list[str]:
    """llama.cpp server command with an OpenAI-compatible endpoint."""
    exe = shutil.which("llama-server") or "llama-server"
    command = [exe, "-m", str(gguf), "-c", str(context), "--host", host,
               "--port", str(port)]
    if threads:
        command += ["-t", str(threads)]
    if gpu_layers:
        command += ["-ngl", str(gpu_layers)]
    if kv_cache:
        command += ["--cache-type-k", kv_cache, "--cache-type-v", kv_cache]
    if draft:
        command += ["-md", str(draft), "--draft-max", "8", "--draft-min", "1"]
    return command


def parse_bench(text: str) -> list[dict]:
    """Read `llama-bench -o json` output into one row per test."""
    try:
        rows = json.loads(text)
    except ValueError as exc:
        raise ValueError("llama-bench output is not JSON: %s" % exc)
    results = []
    for row in rows:
        n_prompt = int(row.get("n_prompt", 0))
        n_gen = int(row.get("n_gen", 0))
        test = "pp%d" % n_prompt if n_prompt else "tg%d" % n_gen
        results.append({
            "test": test,
            "tokens_per_second": round(float(row.get("avg_ts", 0)), 2),
            "stddev": round(float(row.get("stddev_ts", 0)), 2),
            "threads": int(row.get("n_threads", 0)),
            "kv_cache": "%s/%s" % (row.get("type_k", "f16"), row.get("type_v", "f16")),
        })
    return results


def _run(step: dict) -> None:
    print("$ " + " ".join(step["command"]), flush=True)
    completed = subprocess.run(step["command"], capture_output=True, text=True)
    if completed.returncode != 0:
        tail = (completed.stderr or completed.stdout or "").strip().splitlines()[-12:]
        _fail("%s failed (%d):\n%s" % (step["step"], completed.returncode, "\n".join(tail)))
    step["stdout"] = completed.stdout


def _manifest(model_dir: Path, out_dir: Path, params: int, quants: list[str],
              steps: list[dict], publish_repo: str | None) -> dict:
    artifacts = []
    for quant in quants:
        fmt = quant_format(quant)
        path = out_dir / ("%s-%s.gguf" % (model_dir.name, fmt["name"]))
        artifacts.append({
            "quant": fmt["name"],
            "file": str(path),
            "present": path.is_file(),
            "bytes": path.stat().st_size if path.is_file() else estimate_bytes(params, quant),
            "size_is_estimate": not path.is_file(),
            "bits_per_weight": fmt["bits"],
            "note": fmt["note"],
        })
    bench = []
    for step in steps:
        if step["step"] == "bench" and step.get("stdout"):
            for row in parse_bench(step["stdout"]):
                bench.append(dict(row, quant=step["quant"]))
    smallest = min(artifacts, key=lambda item: item["bytes"])
    manifest = {
        "schema": MANIFEST_SCHEMA,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": str(model_dir),
        "params": params,
        "artifacts": artifacts,
        "bench": bench,
        "serve": " ".join(serve_command(Path(smallest["file"]))),
        "publish": [],
        "limits": list(LIMITS),
    }
    if publish_repo:
        manifest["publish"] = [
            "hf auth login",
            'hf upload %s %s --include "*.gguf" --include "MANIFEST.json"'
            % (publish_repo, out_dir),
        ]
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="export_gguf",
        description="Convert a VOIDASI safetensors checkpoint to quantized GGUF.",
    )
    parser.add_argument("--model", required=True,
                        help="local directory with config.json and *.safetensors")
    parser.add_argument("--out", default="gguf", help="output directory (default: gguf)")
    parser.add_argument("--quant", action="append", default=None,
                        help="quant type, repeatable (default: Q4_K_M)")
    parser.add_argument("--llama-cpp", default=os.environ.get("LLAMA_CPP_DIR", "llama.cpp"),
                        help="llama.cpp checkout (default: $LLAMA_CPP_DIR or ./llama.cpp)")
    parser.add_argument("--imatrix", default=None,
                        help="importance matrix for IQ* quants")
    parser.add_argument("--bench", action="store_true",
                        help="benchmark each artifact with llama-bench")
    parser.add_argument("--threads", type=int, default=0,
                        help="thread count for llama-bench (default: llama.cpp chooses)")
    parser.add_argument("--publish-repo", default=None,
                        help="Hugging Face repo id to print an upload command for")
    parser.add_argument("--plan", action="store_true",
                        help="print the plan and estimates, write nothing")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    model_dir = Path(args.model).expanduser()
    if not model_dir.is_dir():
        _fail("--model must be a local directory, got %s" % model_dir)
    if not (model_dir / "config.json").is_file():
        _fail("%s has no config.json" % model_dir)
    try:
        quants = [quant_format(name)["name"] for name in (args.quant or ["Q4_K_M"])]
    except ValueError as exc:
        _fail(str(exc))
    out_dir = Path(args.out).expanduser()
    llama_cpp = Path(args.llama_cpp).expanduser()
    imatrix = Path(args.imatrix).expanduser() if args.imatrix else None

    params = count_params(model_dir)
    steps = build_steps(model_dir, out_dir, quants, llama_cpp, imatrix,
                        args.bench, args.threads, strict=not args.plan)

    estimates = [
        {
            "quant": quant,
            "estimated_bytes": estimate_bytes(params, quant),
            "bits_per_weight": quant_format(quant)["bits"],
        }
        for quant in quants
    ]

    if args.plan:
        payload = {
            "source": str(model_dir),
            "params": params,
            "out": str(out_dir),
            "estimates": estimates,
            "steps": [{"step": s["step"], "detail": s["detail"],
                       "command": s["command"]} for s in steps],
            "limits": list(LIMITS),
        }
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print("source: %s (%s parameters)" % (model_dir, format(params, ",")))
            for row in estimates:
                print("  %-8s %8.1f MB" % (row["quant"], row["estimated_bytes"] / 1e6))
            for step in payload["steps"]:
                print("$ " + " ".join(step["command"]))
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    for step in steps:
        _run(step)

    manifest = _manifest(model_dir, out_dir, params, quants, steps, args.publish_repo)
    path = out_dir / "MANIFEST.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    if args.json:
        print(json.dumps(manifest, indent=2))
    else:
        for item in manifest["artifacts"]:
            state = "" if item["present"] else " (estimate, file missing)"
            print("%-8s %8.1f MB%s" % (item["quant"], item["bytes"] / 1e6, state))
        for row in manifest["bench"]:
            print("%-6s %8.2f tok/s  threads=%d" % (row["test"], row["tokens_per_second"], row["threads"]))
        print("serve: " + manifest["serve"])
        print("manifest: %s" % path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
