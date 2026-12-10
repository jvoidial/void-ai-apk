"""Readiness checks for the local VOIDASI GPT stack.

The checks are read-only. They verify the source tree, configs, tokenizer, and
optional PyTorch model forward pass. They do not start a server, call a
provider, or touch credentials.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GPT_DIR = ROOT / "voidai-gpt"

REQUIRED_FILES = (
    "model.py",
    "tokenizer.py",
    "prepare.py",
    "train.py",
    "generate.py",
    "eval.py",
    "serve.py",
    "requirements.txt",
    "README.md",
)
CONFIG_FILES = ("tiny.json", "small.json", "base.json", "medium.json", "1b.json")
CONFIG_KEYS = ("vocab_size", "block_size", "n_layer", "n_head", "n_embd")

DISCLOSURE = (
    "Read-only readiness check. Passing means the local source, configs, "
    "tokenizer, and tiny forward pass work in this environment. It does not "
    "prove model quality, training quality, or production capacity."
)


def _check(name, ok, detail, skipped=False):
    return {
        "name": name,
        "ok": bool(ok),
        "skipped": bool(skipped),
        "detail": str(detail),
    }


def _torch_runtime(checks, smoke):
    if importlib.util.find_spec("torch") is None:
        checks.append(_check("torch", False, "not installed", skipped=True))
        return
    try:
        import torch
    except Exception as exc:
        checks.append(_check("torch", False, "import failed: %s" % exc))
        return
    checks.append(_check("torch", True, torch.__version__))
    if not smoke:
        checks.append(_check("runtime", True, "smoke skipped", skipped=True))
        return
    try:
        if str(GPT_DIR) not in sys.path:
            sys.path.insert(0, str(GPT_DIR))
        from tokenizer import ByteTokenizer

        tokenizer = ByteTokenizer()
        sample = "VOIDASI GPT readiness check."
        if tokenizer.decode(tokenizer.encode(sample)) != sample:
            raise RuntimeError("byte tokenizer round-trip failed")
        checks.append(_check("tokenizer", True, "byte round-trip"))

        from model import GPT, GPTConfig

        config = json.loads((GPT_DIR / "configs" / "tiny.json").read_text(encoding="utf-8"))
        model = GPT(GPTConfig(**config))
        tokens = torch.randint(0, int(config["vocab_size"]), (2, 16))
        logits, loss = model(tokens, tokens)
        if tuple(logits.shape) != (2, 16, int(config["vocab_size"])):
            raise RuntimeError("unexpected logits shape: %s" % (tuple(logits.shape),))
        if loss is None or not bool(torch.isfinite(loss).item()):
            raise RuntimeError("loss is not finite")
        checks.append(_check(
            "model",
            True,
            "%d parameters; logits %s; loss %.4f" % (
                sum(parameter.numel() for parameter in model.parameters()),
                tuple(logits.shape),
                float(loss.item()),
            ),
        ))
    except Exception as exc:
        checks.append(_check("runtime", False, "%s: %s" % (type(exc).__name__, exc)))


def check(require_torch=False, smoke=True) -> dict[str, Any]:
    checks = []
    for name in REQUIRED_FILES:
        path = GPT_DIR / name
        checks.append(_check("file:%s" % name, path.is_file(), path))
    sample = GPT_DIR / "data" / "sample.txt"
    checks.append(_check("data:sample", sample.is_file() and sample.stat().st_size > 100, sample))

    for name in CONFIG_FILES:
        path = GPT_DIR / "configs" / name
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            missing = [key for key in CONFIG_KEYS if key not in data]
            checks.append(_check("config:%s" % name, not missing, "missing %s" % missing if missing else "ok"))
        except Exception as exc:
            checks.append(_check("config:%s" % name, False, str(exc)))

    _torch_runtime(checks, smoke)
    if require_torch and any(item["name"] == "torch" and item["skipped"] for item in checks):
        checks.append(_check("require-torch", False, "torch is required but not installed"))
    ok = all(item["ok"] for item in checks if not item["skipped"])
    return {
        "ok": ok,
        "root": str(ROOT),
        "checks": checks,
        "disclosure": DISCLOSURE,
    }


def text(report=None) -> str:
    data = report if isinstance(report, dict) else check()
    lines = [
        "VOIDASI GPT READINESS",
        "- ok: %s" % ("yes" if data.get("ok") else "no"),
        "- root: %s" % data.get("root"),
        "- checks:",
    ]
    for item in data.get("checks") or []:
        state = "SKIP" if item["skipped"] else ("PASS" if item["ok"] else "FAIL")
        lines.append("  - %s %s: %s" % (state, item["name"], item["detail"]))
    lines.append("")
    lines.append(data.get("disclosure", DISCLOSURE))
    return "\n".join(lines)
