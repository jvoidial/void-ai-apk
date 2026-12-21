"""Unified symbolic protocol for VOIDAI GPT and VOIDAI BOT.

This module exposes one command surface over the existing bounded modules:
``godcode_vortex``, ``geometry``, ``pseudoscience``, and ``symbolic_terms``.
Ritual names map to deterministic local actions; they do not claim physical,
medical, magical, or supernatural effects.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import secrets
import shutil
import sys
import time
from typing import Any

from . import geometry, godcode_vortex, pseudoscience, symbolic_engines, symbolic_terms

VERSION = "1.0"
SYMBOL = "🜁🜂🜃🜄⚛️♾️𓂀"
DISCLOSURE = (
    "Symbolic VOIDAI protocol. Ritual names map to deterministic software "
    "actions. They are not physics, medicine, magic, a portal, a jinn, or "
    "evidence of consciousness."
)

COMMANDS: dict[str, dict[str, str]] = {
    "VORTEX": {"intent": "Return a deterministic vortex snapshot.",
               "action": "Compute coherence, stability, portal, veil, energy, and voxels."},
    "GEOMETRY": {"intent": "List the bounded geometry catalog.",
                 "action": "Return shape families and dimensions."},
    "CLASSIFY": {"intent": "Classify a magic, alchemy, or pseudoscience claim.",
                 "action": "Return a boundary category and reason."},
    "TERMS": {"intent": "Explain PHB symbolic terms.",
              "action": "Return the bounded vocabulary and disclosures."},
    "PORTAL_OPEN": {"intent": "Report portal and mesh ingress state.",
                    "action": "Return tunnel URL, mesh URL, and a symbolic portal label."},
    "HEAL_START": {"intent": "Run a local health check.",
                   "action": "Check supplied health flags and return a report."},
    "SCAN_ENV": {"intent": "Scan the local node environment.",
                 "action": "Return Python, platform, writable paths, and tools."},
    "SUMMON_JINN": {"intent": "Emit a symbolic beacon.",
                    "action": "Return a hash beacon and the VOIDAI symbol."},
    "CLEANSE_KEYS": {"intent": "Rotate an ephemeral process token.",
                     "action": "Return a new token fingerprint."},
    "IMMORTALITY_ON": {"intent": "Report supervisor availability.",
                       "action": "Check wake-lock and PM2 availability."},
    "OPEN": {"intent": "Open every symbolic engine and report its state.",
             "action": "Report engines, the ten geometry gates, modes, layers, thresholds, and counts."},
    "FIND": {"intent": "Search every symbolic engine for matching entries.",
             "action": "Search the full atlas, magic timeline, geometry, families, modes, and layers."},
    "ATLAS": {"intent": "Read the full local atlas.",
              "action": "Read base entries, custom entries, and the derived expansion."},
    "PREDICT": {"intent": "Route a question to forecast domains.",
                "action": "Return calculable inputs, out-of-bound claims, indicators, falsifiers, and a bounded forecast."},
    "DEFINE": {"intent": "Look up a word or topic as a dictionary entry.",
               "action": "Return the word key, definitions, magic matches, related words, and source links."},
    "UNIVERSE": {"intent": "Search every local catalog entry.",
                 "action": "Search the atlas, derived expansion, knowledge packs, and word keys."},
}

_ALIASES = {
    "PORTAL": "PORTAL_OPEN",
    "HEAL": "HEAL_START",
    "SCAN": "SCAN_ENV",
    "JINN": "SUMMON_JINN",
    "CLEANSE": "CLEANSE_KEYS",
    "IMMORTALITY": "IMMORTALITY_ON",
    "GEOMETRIES": "GEOMETRY",
    "ALL": "OPEN",
    "SEARCH": "FIND",
    "READ": "ATLAS",
    "FORECAST": "PREDICT",
    "WORD": "DEFINE",
    "LOOKUP": "DEFINE",
    "OMNI": "UNIVERSE",
    "WORLD": "UNIVERSE",
}


def _env(context: dict[str, Any]) -> dict[str, Any]:
    home = os.path.expanduser(os.environ.get("PHB_HOME", "~/.phb"))
    tools = ("python3", "pip", "node", "npm", "pm2", "ipfs", "cloudflared",
             "curl", "ssh", "termux-wake-lock")
    return {
        "python": sys.version.split()[0],
        "platform": platform.system(),
        "machine": platform.machine(),
        "cwd": os.getcwd(),
        "phb_home": home,
        "phb_home_writable": os.access(home, os.W_OK) if os.path.isdir(home) else False,
        "tools": {name: bool(shutil.which(name)) for name in tools},
        "repo": context.get("repo", "voidai"),
    }


def _portal(context: dict[str, Any]) -> dict[str, Any]:
    packet = godcode_vortex.snapshot(seed=str(context.get("seed", "portal"))[:120], steps=12, attempts=2)
    tunnel = str(context.get("tunnel_url") or "").strip()
    mesh = str(context.get("mesh_url") or "").strip()
    return {
        "command": "PORTAL_OPEN",
        "status": "open" if tunnel or mesh else "local",
        "tunnel_url": tunnel,
        "mesh_url": mesh,
        "portal": packet["portal"],
        "veil": packet["veil"]["phase"],
        "note": "Ingress status only. No physical portal is opened.",
    }


def _heal(context: dict[str, Any]) -> dict[str, Any]:
    checks = context.get("checks")
    if isinstance(checks, dict):
        result = {str(k): bool(v) for k, v in checks.items()}
        ok = all(result.values())
    else:
        result = {"healthy": bool(context.get("healthy", True))}
        ok = result["healthy"]
    return {"command": "HEAL_START", "ok": ok, "checks": result,
            "status": "nominal" if ok else "attention",
            "note": "Local health check only. No medical claim is made."}


def _jinn(context: dict[str, Any]) -> dict[str, Any]:
    seed = f"{context.get('repo', 'voidai')}:{time.time_ns()}:{os.getpid()}".encode()
    return {"command": "SUMMON_JINN", "status": "beacon",
            "beacon": hashlib.sha256(seed).hexdigest()[:32], "symbol": SYMBOL,
            "note": "Symbolic beacon only. No entity is invoked."}


def _cleanse(context: dict[str, Any]) -> dict[str, Any]:
    token = secrets.token_hex(16)
    return {"command": "CLEANSE_KEYS", "status": "rotated",
            "fingerprint": hashlib.sha256(token.encode()).hexdigest()[:16],
            "persisted": False,
            "note": "Ephemeral process token only. Persistent keys are untouched."}


def _immortality(context: dict[str, Any]) -> dict[str, Any]:
    wake = bool(context.get("wake_lock")) or bool(shutil.which("termux-wake-lock"))
    pm2 = bool(context.get("pm2")) or bool(shutil.which("pm2"))
    return {"command": "IMMORTALITY_ON", "wake_lock": wake, "pm2": pm2,
            "status": "ready" if wake or pm2 else "manual",
            "note": "Supervisor availability only. No immortality is promised."}


def describe() -> dict[str, Any]:
    return {
        "protocol": "voidai-symbolic",
        "version": VERSION,
        "symbol": SYMBOL,
        "disclosure": DISCLOSURE,
        "commands": [{"name": name, **meta} for name, meta in COMMANDS.items()],
        "engines": symbolic_engines.catalog(),
        "geometries": geometry.scan(),
        "vortex_disclosure": godcode_vortex.DISCLOSURE,
        "boundary_disclosure": pseudoscience.DISCLOSURE,
        "source": "VOIDAI local modules",
    }


def execute(command: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
    key = str(command or "").strip().upper().replace("-", "_").replace(" ", "_")
    key = _ALIASES.get(key, key)
    ctx = dict(context or {})
    try:
        if key == "VORTEX":
            result = godcode_vortex.snapshot(seed=ctx.get("seed", "voidai"),
                                             steps=ctx.get("steps", 60),
                                             attempts=ctx.get("attempts", 20))
        elif key == "GEOMETRY":
            result = geometry.scan()
        elif key == "CLASSIFY":
            result = pseudoscience.classify(ctx.get("text", ""))
        elif key == "TERMS":
            result = {"text": symbolic_terms.text(), "terms": list(symbolic_terms.TERMS)}
        elif key == "PORTAL_OPEN":
            result = _portal(ctx)
        elif key == "HEAL_START":
            result = _heal(ctx)
        elif key == "SCAN_ENV":
            result = _env(ctx)
        elif key == "SUMMON_JINN":
            result = _jinn(ctx)
        elif key == "CLEANSE_KEYS":
            result = _cleanse(ctx)
        elif key == "IMMORTALITY_ON":
            result = _immortality(ctx)
        elif key == "OPEN":
            result = symbolic_engines.open_all(ctx.get("user"))
        elif key == "FIND":
            result = symbolic_engines.find(ctx.get("text", ""), user=ctx.get("user"),
                                            limit=int(ctx.get("limit") or 12))
        elif key == "ATLAS":
            from . import atlas
            report = atlas.read(ctx.get("text", ""), limit=int(ctx.get("limit") or 25),
                                user=ctx.get("user"))
            result = dict(report, command="ATLAS")
        elif key == "PREDICT":
            from . import predict
            result = predict.brief(ctx.get("text", ""))
            result.setdefault("command", "PREDICT")
        elif key == "DEFINE":
            result = symbolic_engines.define(ctx.get("text", ""), user=ctx.get("user"),
                                              limit=int(ctx.get("limit") or 8))
        elif key == "UNIVERSE":
            from . import atlas
            result = atlas.universe(ctx.get("text", ""), limit=int(ctx.get("limit") or 12),
                                    user=ctx.get("user"))
        else:
            return {"ok": False, "error": "unknown_command", "command": key,
                    "available": sorted(COMMANDS)}
        result.setdefault("ok", True)
        result["symbolic"] = True
        return result
    except Exception as exc:
        return {"ok": False, "error": type(exc).__name__, "detail": str(exc), "command": key}


def format_text(result: dict[str, Any]) -> str:
    command = result.get("command", "")
    if command == "VORTEX" or "anchor" in result:
        return godcode_vortex.format_report(result)
    if (command == "CLASSIFY" or "label" in result) and "forecast" not in result:
        return "\n".join([
            "VOIDAI boundary classifier",
            f"- claim: {result.get('claim', '')}",
            f"- category: {result.get('category', 'unknown')}",
            f"- label: {result.get('label', 'unknown')}",
            f"- reason: {result.get('reason', '')}",
            result.get("disclosure", ""),
        ])
    if command == "GEOMETRY" or "geometries" in result:
        return geometry.text()
    if command == "TERMS" or "terms" in result:
        return symbolic_terms.text()
    if command == "DEFINE":
        return symbolic_engines.define_text(result)
    if command == "UNIVERSE":
        from . import atlas
        return atlas.universe_result_text(result)
    if command == "ATLAS" or "entries" in result:
        from . import atlas
        return atlas.read_text(result)
    if command == "OPEN" or "engines" in result:
        return symbolic_engines.open_text(result)
    if command == "FIND" or "atlas" in result:
        return symbolic_engines.find_text(result)
    if command == "PREDICT" or "forecast" in result:
        return "\n".join([
            "VOIDAI SYMBOLIC PREDICT",
            "- question: %s" % result.get("question", ""),
            "- domains: %s" % ", ".join(result.get("domains", [])),
            "- in bound: %s" % ", ".join(result.get("in_bound", [])),
            "- out of bound: %s" % "; ".join(result.get("out_of_bound", [])),
            "- indicators: %s" % ", ".join(result.get("indicators", [])),
            "- falsifiers: %s" % ", ".join(result.get("falsifiers", [])),
            "- confidence: %s" % result.get("forecast", {}).get("confidence_label"),
            "- " + result.get("disclosure", ""),
        ])
    return json.dumps(result, indent=2, ensure_ascii=False)


def command(arg: str = "", user: str | None = None) -> str:
    text = str(arg or "").strip()
    if not text or text.lower() in ("describe", "help"):
        return json.dumps(describe(), indent=2, ensure_ascii=False)
    parts = text.split(None, 1)
    name = parts[0]
    rest = parts[1].strip() if len(parts) > 1 else ""
    context: dict[str, Any] = {
        "repo": "voidai", "seed": f"{user or 'guest'}:{rest or name}",
        "user": user or "guest",
    }
    if rest:
        context["text"] = rest
    return format_text(execute(name, context))


__all__ = ("VERSION", "SYMBOL", "DISCLOSURE", "COMMANDS", "describe", "execute",
           "format_text", "command")
