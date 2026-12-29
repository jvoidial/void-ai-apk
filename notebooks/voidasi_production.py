#!/usr/bin/env python3
"""VOIDASI production notebook that runs in a terminal.

One file, eight cells, no Colab and no browser. Each cell is a function, the
runner keeps its results in a state file, and every cell can run alone:

    python3 notebooks/voidasi_production.py --list
    python3 notebooks/voidasi_production.py --cell env
    python3 notebooks/voidasi_production.py --all --dry-run
    python3 notebooks/voidasi_production.py --all --publish \
        --model VOIDASI/voidasi-gpt-0.6b --quant Q4_K_M

It is the same pipeline as `docs/GGUF_LANE.md`: check the machine, install what
is missing, get llama.cpp, convert, quantize, evaluate, publish, serve, report.
`--dry-run` prints every command and changes nothing, which is what CI uses to
check the plan before spending a runner.

The order is fixed because each cell feeds the next: convert writes the BF16
file that quantize reads, and publish reads the manifest that quantize and
evaluate wrote.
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
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPORT = ROOT / "scripts" / "export_gguf.py"
DEFAULT_MODEL = "VOIDASI/voidasi-gpt-0.6b"
DEFAULT_QUANT = "Q4_K_M"
STATE_FILE = "state.json"
REPORT_FILE = "report.json"


def say(text: str) -> None:
    print(text, flush=True)


def run(command, dry=False, cwd=None, check=False):
    """Print a command, then run it unless this is a dry run."""
    say("$ " + " ".join(str(part) for part in command))
    if dry:
        return 0
    result = subprocess.run([str(part) for part in command], cwd=cwd)
    if check and result.returncode != 0:
        raise SystemExit("command failed with %d: %s"
                         % (result.returncode, " ".join(map(str, command))))
    return result.returncode


def which(name: str):
    return shutil.which(name)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def state_dir(args) -> Path:
    path = Path(args.state)
    path.mkdir(parents=True, exist_ok=True)
    return path


def load_state(args) -> dict:
    path = state_dir(args) / STATE_FILE
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def save_state(args, state: dict) -> None:
    (state_dir(args) / STATE_FILE).write_text(json.dumps(state, indent=2), encoding="utf-8")


def out_dir(args) -> Path:
    path = Path(args.out)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _module(name: str) -> bool:
    import importlib.util

    return importlib.util.find_spec(name) is not None


def cell_env(ctx: dict, args) -> dict:
    """What this machine is, before installing anything."""
    free = shutil.disk_usage(out_dir(args)).free / 1e9
    try:
        pages = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    except (AttributeError, ValueError, OSError):
        pages = 0
    info = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpus": os.cpu_count() or 1,
        "ram_gb": round(pages / 1e9, 1),
        "disk_free_gb": round(free, 1),
        "has_cmake": bool(which("cmake")),
        "has_llama_quantize": bool(which("llama-quantize")),
        "has_hf_token": bool(os.environ.get("HF_TOKEN")),
        "has_gguf_module": _module("gguf"),
        "has_transformers": _module("transformers"),
    }
    say(json.dumps(info, indent=2))
    if info["disk_free_gb"] < 4:
        say("warning: less than 4 GB free; a 0.6B conversion needs about 1.6 GB")
    return {"env": info}


def cell_deps(ctx: dict, args) -> dict:
    """Install the Python packages the conversion needs."""
    wanted = []
    if not _module("gguf"):
        wanted.append("gguf>=0.10")
    if not _module("huggingface_hub"):
        wanted.append("huggingface_hub>=0.30")
    if not _module("transformers"):
        wanted.append("transformers>=4.51")
    if not _module("torch"):
        wanted.append("torch")
    if not wanted:
        say("nothing to install")
        return {"deps": []}
    for package in wanted:
        run([sys.executable, "-m", "pip", "install", "-q", package], dry=args.dry_run)
    return {"deps": wanted}


def cell_engine(ctx: dict, args) -> dict:
    """Find llama.cpp, or build it once into the state directory."""
    if args.llama_cpp:
        found = Path(args.llama_cpp)
    else:
        found = Path(ctx.get("engine", {}).get("root") or "")
    quantize = found / "build" / "bin" / "llama-quantize" if str(found) else None
    if quantize and quantize.is_file():
        say("using %s" % quantize)
        return {"engine": {"root": str(found), "quantize": str(quantize)}}
    if which("llama-quantize") and not args.llama_cpp:
        say("using llama-quantize from PATH")
        return {"engine": {"root": "", "quantize": which("llama-quantize")}}

    root = state_dir(args) / "llama.cpp"
    say("building llama.cpp in %s, about five minutes on four cores" % root)
    if not root.is_dir():
        run(["git", "clone", "--depth", "1",
             "https://github.com/ggml-org/llama.cpp", str(root)],
            dry=args.dry_run, check=not args.dry_run)
    run(["cmake", "-B", str(root / "build"), "-S", str(root), "-DLLAMA_CURL=OFF"],
        dry=args.dry_run, check=not args.dry_run)
    run(["cmake", "--build", str(root / "build"), "-j", str(args.threads),
         "--target", "llama-quantize", "llama-cli", "llama-bench", "llama-server"],
        dry=args.dry_run, check=not args.dry_run)
    return {"engine": {"root": str(root),
                       "quantize": str(root / "build" / "bin" / "llama-quantize")}}


def cell_convert(ctx: dict, args) -> dict:
    """Merged checkpoint to GGUF, through the repository script."""
    engine = ctx.get("engine", {}).get("root") or args.llama_cpp or ""
    command = [sys.executable, str(EXPORT), "--model", args.model, "--out", str(out_dir(args)),
               "--quant", args.quant, "--llama-cpp", engine, "--threads", str(args.threads)]
    if args.bench:
        command.append("--bench")
    if args.imatrix:
        command += ["--imatrix", args.imatrix]
    if args.publish:
        command += ["--publish-repo", args.repo]
    code = run(command, dry=args.dry_run)
    if code != 0 and not args.dry_run:
        raise SystemExit("conversion failed; run with --dry-run to inspect the plan")
    manifest = out_dir(args) / "MANIFEST.json"
    return {"convert": {"manifest": str(manifest), "quant": args.quant, "model": args.model}}


def cell_evaluate(ctx: dict, args) -> dict:
    """Perplexity of the quant against the BF16 file, when the tools exist."""
    perplexity = None
    root = ctx.get("engine", {}).get("root")
    if root:
        candidate = Path(root) / "build" / "bin" / "llama-perplexity"
        if candidate.is_file():
            perplexity = candidate
    if perplexity is None:
        say("llama-perplexity is not built; skipping the quality check")
        return {"evaluate": {"skipped": "no llama-perplexity binary"}}
    if not args.corpus:
        say("no --corpus file; skipping the quality check")
        return {"evaluate": {"skipped": "no calibration text"}}
    results = {}
    for name in (args.quant, "BF16"):
        path = out_dir(args) / ("%s-%s.gguf" % (Path(args.model).name, name))
        if not path.is_file():
            continue
        output = subprocess.run(
            [str(perplexity), "-m", str(path), "-f", args.corpus, "-c", "512",
             "--chunks", str(args.chunks), "-t", str(args.threads)],
            capture_output=True, text=True,
        ).stdout
        for line in output.splitlines():
            if "Final estimate" in line:
                results[name] = float(line.rsplit("=", 1)[-1].split("+/-")[0])
    say(json.dumps(results, indent=2))
    return {"evaluate": results}


def cell_publish(ctx: dict, args) -> dict:
    """Push the artifacts and a model card, then verify the remote hashes."""
    if not args.publish:
        say("publishing is off; pass --publish to upload")
        return {"publish": {"skipped": "not requested"}}
    manifest_path = Path(ctx.get("convert", {}).get("manifest",
                                                  out_dir(args) / "MANIFEST.json"))
    if not manifest_path.is_file():
        raise SystemExit("no MANIFEST.json in %s; run the convert cell first" % out_dir(args))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    rejected = {item["quant"] for item in manifest.get("rejected", [])}
    if args.quant in rejected:
        raise SystemExit("refusing to publish %s: the manifest marks it rejected" % args.quant)

    files = sorted(out_dir(args).glob("*.gguf"))
    if not files:
        raise SystemExit("no .gguf files in %s" % out_dir(args))
    (out_dir(args) / "README.md").write_text(render_card(manifest, files), encoding="utf-8")
    sums = "".join("%s  %s\n" % (sha256(path), path.name) for path in files)
    (out_dir(args) / "SHA256SUMS").write_text(sums, encoding="utf-8")

    if args.dry_run:
        say("would upload %d files to %s" % (len(files) + 3, args.repo))
        return {"publish": {"skipped": "dry run"}}

    token = os.environ.get("HF_TOKEN", "")
    if not token:
        raise SystemExit("HF_TOKEN is required for --publish")
    from huggingface_hub import HfApi

    api = HfApi(token=token)
    api.create_repo(args.repo, repo_type="model", exist_ok=True)
    api.upload_folder(folder_path=str(out_dir(args)), repo_id=args.repo, repo_type="model",
                      allow_patterns=["*.gguf", "MANIFEST.json", "README.md", "SHA256SUMS"],
                      commit_message="Publish %s from the terminal notebook" % args.quant)
    remote = api.model_info(args.repo, files_metadata=True)
    published = {item.rfilename: getattr(item.lfs, "sha256", None) for item in remote.siblings}
    checked = {path.name: published.get(path.name) == sha256(path) for path in files}
    say(json.dumps(checked, indent=2))
    return {"publish": {"repo": args.repo, "verified": checked}}


def render_card(manifest: dict, files) -> str:
    """A model card built from measured numbers, never from adjectives."""
    lines = [
        "---",
        "license: apache-2.0",
        "library_name: llama.cpp",
        "tags:",
        "  - gguf",
        "  - llama.cpp",
        "  - voidasi",
        "---",
        "",
        "# %s GGUF" % Path(manifest.get("source", "voidasi")).name,
        "",
        "Quantized builds published by `notebooks/voidasi_production.py`.",
        "",
        "## Files",
        "",
        "| File | Bytes | SHA-256 |",
        "| --- | ---: | --- |",
    ]
    for path in files:
        lines.append("| `%s` | %d | `%s` |" % (path.name, path.stat().st_size, sha256(path)))
    quality = manifest.get("quality", {}).get("results", {})
    if quality:
        lines += ["", "## Quality", "", "Perplexity, lower is better.", "",
                  "| Build | Perplexity |", "| --- | ---: |"]
        for name, value in quality.items():
            lines.append("| %s | %.2f |" % (name, value))
    bench = manifest.get("bench", [])
    if bench:
        lines += ["", "## Throughput", "", "| Quant | Test | Tokens/s |",
                  "| --- | --- | ---: |"]
        for row in bench:
            lines.append("| %s | %s | %.2f |" % (row.get("quant"), row.get("test"),
                                                 row.get("tokens_per_second", 0.0)))
    rejected = manifest.get("rejected", [])
    if rejected:
        lines += ["", "## Rejected quants", ""]
        for item in rejected:
            lines.append("- **%s**: %s" % (item.get("quant"), item.get("reason")))
    lines += ["", "## Limits", "",
              "- A 0.6B preview stays a 0.6B preview at any quant.",
              "- Quality was measured by perplexity, not by task accuracy.", ""]
    return "\n".join(lines)


def cell_serve(ctx: dict, args) -> dict:
    """The command that turns the artifact into an OpenAI-compatible endpoint."""
    root = ctx.get("engine", {}).get("root")
    server = Path(root) / "build" / "bin" / "llama-server" if root else which("llama-server")
    if not server:
        say("llama-server is not built; run the engine cell first")
        return {"serve": {"skipped": "no llama-server"}}
    model = out_dir(args) / ("%s-%s.gguf" % (Path(args.model).name, args.quant))
    command = [str(server), "-m", str(model), "-c", str(args.context),
               "--host", args.host, "--port", str(args.port)]
    say("start it with:")
    say("  " + " ".join(command))
    say("then:")
    say('  curl -s http://%s:%d/v1/chat/completions -H "Content-Type: application/json" '
        '-d \'{"messages":[{"role":"user","content":"Say hello."}],"max_tokens":32}\''
        % (args.host, args.port))
    if args.start_server and not args.dry_run:
        run(command, dry=False)
    return {"serve": {"command": command, "port": args.port}}


def cell_report(ctx: dict, args) -> dict:
    """Write the run summary and print it."""
    report = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model": args.model,
        "quant": args.quant,
        "out": str(out_dir(args)),
        "cells": {name: ctx.get(name) for name in ORDER if name in ctx},
    }
    path = state_dir(args) / REPORT_FILE
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    say("report: %s" % path)
    for name in ORDER:
        if name in ctx:
            say("  %-9s %s" % (name, json.dumps(ctx[name])[:120]))
    return {"report": str(path)}


CELLS = {
    "env": cell_env,
    "deps": cell_deps,
    "engine": cell_engine,
    "convert": cell_convert,
    "evaluate": cell_evaluate,
    "publish": cell_publish,
    "serve": cell_serve,
    "report": cell_report,
}
ORDER = ["env", "deps", "engine", "convert", "evaluate", "publish", "serve", "report"]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="voidasi-notebook",
        description="VOIDASI production notebook: eight cells, one terminal.",
    )
    parser.add_argument("--list", action="store_true", help="show the cells and stop")
    parser.add_argument("--cell", help="run one cell by name")
    parser.add_argument("--all", action="store_true", help="run every cell in order")
    parser.add_argument("--from", dest="start", help="first cell to run")
    parser.add_argument("--to", dest="stop", help="last cell to run")
    parser.add_argument("--dry-run", action="store_true", help="print commands, change nothing")
    parser.add_argument("--state", default=".notebook", help="state directory")
    parser.add_argument("--out", default="gguf", help="artifact directory")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--quant", default=DEFAULT_QUANT)
    parser.add_argument("--repo", default="VOIDASI/voidasi-gpt-0.6b-gguf")
    parser.add_argument("--publish", action="store_true", help="upload to --repo")
    parser.add_argument("--bench", action="store_true", help="benchmark during convert")
    parser.add_argument("--imatrix", help="importance matrix for IQ quants")
    parser.add_argument("--corpus", help="plain text for the perplexity check")
    parser.add_argument("--chunks", type=int, default=30)
    parser.add_argument("--llama-cpp", help="existing llama.cpp checkout")
    parser.add_argument("--threads", type=int, default=max(1, os.cpu_count() or 2))
    parser.add_argument("--context", type=int, default=8192)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--start-server", action="store_true", help="serve in the foreground")
    args = parser.parse_args(argv)

    if args.list:
        for index, name in enumerate(ORDER, 1):
            say("%d. %-9s %s" % (index, name, (CELLS[name].__doc__ or "").splitlines()[0]))
        return 0

    if args.cell:
        if args.cell not in CELLS:
            raise SystemExit("unknown cell %r; known: %s" % (args.cell, ", ".join(ORDER)))
        selected = [args.cell]
    elif args.all or args.start or args.stop:
        first = ORDER.index(args.start) if args.start else 0
        last = ORDER.index(args.stop) if args.stop else len(ORDER) - 1
        if first > last:
            raise SystemExit("--from comes after --to")
        selected = ORDER[first:last + 1]
    else:
        raise SystemExit("pass --list, --cell NAME, or --all")

    state = load_state(args)
    for name in selected:
        say("")
        say("=== %s: %s" % (name, (CELLS[name].__doc__ or "").splitlines()[0]))
        started = time.time()
        state.update(CELLS[name](state, args))
        say("--- %s finished in %.1fs" % (name, time.time() - started))
        save_state(args, state)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

