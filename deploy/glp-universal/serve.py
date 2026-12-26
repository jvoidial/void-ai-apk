#!/usr/bin/env python3
"""OpenAI-compatible GLP server for any Hugging Face causal LM.

vLLM plus the weightless plugin is the fast path. This server is the universal
fallback: it loads a normal transformers checkpoint and installs the same
projective residual hook in ``deploy``. It is slower, but it does not need a
vLLM architecture adapter and it runs on any decoder the model class exposes.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import glp  # noqa: E402

_THINK_RE = re.compile(r"<think\b[^>]*>.*?</think\s*>", re.IGNORECASE | re.DOTALL)


def strip_thinking(text):
    value = _THINK_RE.sub("", str(text)).strip()
    if re.match(r"\s*<think\b", value, re.IGNORECASE):
        return ""
    return value


def find_layers(model):
    candidates = [
        "model.layers",
        "model.model.layers",
        "model.model.language_model.layers",
        "model.language_model.layers",
        "model.transformer.h",
        "model.gpt_neox.layers",
        "model.decoder.layers",
    ]
    for path in candidates:
        node = model
        for part in path.split("."):
            node = getattr(node, part, None)
            if node is None:
                break
        if node is not None and hasattr(node, "__len__") and len(node):
            return list(node), path
    for name, child in getattr(model, "named_children", lambda: [])():
        if hasattr(child, "layers") and hasattr(child.layers, "__len__") and len(child.layers):
            return list(child.layers), name + ".layers"
        if hasattr(child, "h") and hasattr(child.h, "__len__") and len(child.h):
            return list(child.h), name + ".h"
    raise RuntimeError("could not find decoder layers on this model")


def attach_projection(torch, layers, directions, alpha, clamp):
    handles = []
    tensors = {
        layer: [torch.tensor(row, dtype=torch.float32) for row in rows]
        for layer, rows in directions.items()
    }

    def make_hook(layer):
        rows = tensors[layer]

        def hook(_module, _inputs, output):
            is_tuple = isinstance(output, tuple)
            is_list = isinstance(output, list)
            hidden = output[0] if (is_tuple or is_list) else output
            direction = [row.to(device=hidden.device) for row in rows]
            current = hidden.float()
            delta = torch.zeros_like(current)
            for row in direction:
                coeff = (current * row).sum(dim=-1, keepdim=True)
                if clamp == "relu":
                    coeff = coeff.clamp(min=0.0)
                delta = delta + coeff * row
            changed = (current - float(alpha) * delta).to(dtype=hidden.dtype)
            if is_tuple:
                return (changed,) + tuple(output[1:])
            if is_list:
                return [changed] + list(output[1:])
            return changed

        return hook

    for layer in directions:
        handles.append(layers[layer].register_forward_hook(make_hook(layer)))
    return handles


class Chat:
    def __init__(self, model, tokenizer, lock, default_max_new, device):
        self.model = model
        self.tokenizer = tokenizer
        self.lock = lock
        self.default_max_new = default_max_new
        self.device = device

    def _prompt(self, messages):
        if getattr(self.tokenizer, "chat_template", None):
            try:
                return self.tokenizer.apply_chat_template(
                    messages, tokenize=False, add_generation_prompt=True,
                    enable_thinking=False,
                )
            except TypeError:
                return self.tokenizer.apply_chat_template(
                    messages, tokenize=False, add_generation_prompt=True
                )
        return "\n\n".join(
            "%s: %s" % (item["role"], item["content"]) for item in messages
        ) + "\nassistant:"

    def complete(self, messages, max_new_tokens, temperature):
        prompt = self._prompt(messages)
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)
        params = {"max_new_tokens": max_new_tokens, "do_sample": temperature > 0}
        if temperature > 0:
            params["temperature"] = temperature
        import torch

        with self.lock, torch.no_grad():
            output = self.model.generate(**inputs, **params)
        prompt_len = inputs["input_ids"].shape[1]
        return strip_thinking(self.tokenizer.decode(
            output[0][prompt_len:], skip_special_tokens=True
        ))


def handler_factory(chat, model_name, report, args):
    class Handler(BaseHTTPRequestHandler):
        server_version = "VOIDAI-GLP/1"

        def _cors(self):
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")

        def _json(self, status, payload):
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self._cors()
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self):
            self.send_response(204)
            self._cors()
            self.end_headers()

        def do_GET(self):
            if self.path in ("/health", "/v1/health"):
                return self._json(200, {
                    "ok": True,
                    "model": model_name,
                    "engine": "transformers+glp",
                    "steering": {
                        "mode": report["mode"],
                        "layers": report["layer_count"],
                        "alpha": report["alpha_default"],
                    },
                })
            if self.path in ("/v1/models", "/models"):
                return self._json(200, {
                    "object": "list",
                    "data": [{"id": model_name, "object": "model", "owned_by": "voidasi"}],
                })
            return self._json(404, {"error": {"message": "not found"}})

        def do_POST(self):
            if self.path not in ("/v1/chat/completions", "/chat/completions"):
                return self._json(404, {"error": {"message": "not found"}})
            try:
                length = int(self.headers.get("Content-Length") or 0)
                if length <= 0 or length > 2_000_000:
                    raise ValueError("request body size is invalid")
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                messages = payload.get("messages")
                if not isinstance(messages, list) or not messages:
                    raise ValueError("messages must be a non-empty list")
                clean = []
                for item in messages[-40:]:
                    if not isinstance(item, dict):
                        continue
                    role = item.get("role")
                    content = item.get("content")
                    if role not in ("system", "user", "assistant") or not isinstance(content, str):
                        continue
                    clean.append({"role": role, "content": content[:12000]})
                if not clean:
                    raise ValueError("messages carried no text")
                requested = payload.get("max_tokens") or payload.get("max_completion_tokens")
                max_new = int(requested or chat.default_max_new)
                max_new = max(1, min(max_new, args.max_new_tokens))
                temperature = float(payload.get("temperature", 0.0) or 0.0)
                temperature = max(0.0, min(temperature, 2.0))
                text = chat.complete(clean, max_new, temperature)
            except Exception as exc:
                return self._json(400, {"error": {"message": str(exc)}})
            return self._json(200, {
                "id": "chatcmpl-glp",
                "object": "chat.completion",
                "model": model_name,
                "choices": [{
                    "index": 0,
                    "message": {"role": "assistant", "content": text},
                    "finish_reason": "stop",
                }],
                "usage": {},
            })

        def log_message(self, fmt, *values):
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % values))

    return Handler


def check(args):
    report, _directions = glp.load_directions(args.vector)
    model = glp.probe_model(args.model, revision=args.revision)
    match = glp.match_vector(report, model)
    print(glp.text_report(report))
    print(json.dumps({"model": model, "match": match}, indent=2, sort_keys=True))
    return 0 if match["ok"] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="Serve any Hugging Face causal LM with a GLP vector.")
    parser.add_argument("--model", required=True)
    parser.add_argument("--vector", required=True)
    parser.add_argument("--alpha", type=float, default=None)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--dtype", default="bfloat16", choices=("bfloat16", "float16", "float32"))
    parser.add_argument("--device", default="auto")
    parser.add_argument("--revision", default="")
    parser.add_argument("--max-new-tokens", type=int, default=512)
    parser.add_argument("--trust-remote-code", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)

    if args.check:
        return check(args)

    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as exc:
        print("error: this server needs torch and transformers: %s" % exc, file=sys.stderr)
        return 2

    report, directions = glp.load_directions(args.vector)
    alpha = report["alpha_default"] if args.alpha is None else args.alpha
    if alpha < 0:
        print("error: --alpha must be non-negative", file=sys.stderr)
        return 2

    if args.device == "auto":
        device_map = "auto" if torch.cuda.is_available() else None
        target_device = "cpu" if device_map is None else None
    else:
        device_map = None
        target_device = args.device
    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        device_map=device_map,
        torch_dtype=getattr(torch, args.dtype),
        revision=args.revision or None,
        trust_remote_code=args.trust_remote_code,
    )
    if target_device:
        model = model.to(target_device)
    model.eval()
    tokenizer = AutoTokenizer.from_pretrained(
        args.model, revision=args.revision or None,
        trust_remote_code=args.trust_remote_code,
    )
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    layers, _path = find_layers(model)
    if max(directions) >= len(layers):
        print("error: vector layer %s is outside model depth %s" % (
            max(directions), len(layers)), file=sys.stderr)
        return 2
    handles = attach_projection(torch, layers, directions, alpha, report["clamp"])
    device = next(model.parameters()).device
    chat = Chat(model, tokenizer, threading.Lock(), args.max_new_tokens, device)
    server = ThreadingHTTPServer(
        (args.host, args.port),
        handler_factory(chat, args.model, report, args),
    )
    print("GLP server: %s layers=%s alpha=%s vector=%s" % (
        args.model, report["layer_count"], alpha, args.vector))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        for handle in handles:
            handle.remove()
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
