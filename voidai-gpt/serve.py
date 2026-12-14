"""OpenAI-compatible server for VOIDAI GPT.

This is intentionally stdlib-only so it runs anywhere PyTorch runs. It exposes
GET /health, GET /v1/models, and POST /v1/chat/completions. The Cloudflare
Worker can use it through OWN_MODEL_URL.
"""

from __future__ import annotations

import argparse
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import torch

from model import GPT, GPTConfig
from tokenizer import ByteTokenizer, load_tokenizer


class Engine:
    def __init__(self, ckpt: str, device: str, tokenizer_path: str | None, model_name: str):
        checkpoint = torch.load(ckpt, map_location=device, weights_only=True)
        self.model = GPT(GPTConfig(**checkpoint["config"]))
        self.model.load_state_dict(checkpoint["model"])
        self.model.to(device).eval()
        self.tokenizer = load_tokenizer(tokenizer_path) if tokenizer_path else ByteTokenizer()
        self.device = device
        self.model_name = model_name
        self.lock = threading.Lock()

    def render(self, messages):
        parts = []
        for message in messages:
            role = str(message.get("role") or "user")
            content = message.get("content")
            if isinstance(content, list):
                content = " ".join(
                    str(part.get("text", "")) for part in content if isinstance(part, dict)
                )
            parts.append(f"<|{role}|>\n{content or ''}\n")
        parts.append("<|assistant|>\n")
        return "".join(parts)

    def chat(self, messages, max_tokens=256, temperature=0.8, top_k=40, top_p=0.95):
        prompt = self.render(messages)
        ids = self.tokenizer.encode(prompt)
        idx = torch.tensor([ids], dtype=torch.long, device=self.device)
        with self.lock, torch.no_grad():
            out = self.model.generate(
                idx,
                max_new_tokens=max_tokens,
                temperature=temperature,
                top_k=top_k,
                top_p=top_p,
            )
        text = self.tokenizer.decode(out[0].tolist())
        if text.startswith(prompt):
            text = text[len(prompt):]
        for marker in ("<|user|>", "<|system|>", "<|assistant|>"):
            if marker in text:
                text = text.split(marker, 1)[0]
        return text.strip()


def make_handler(engine: Engine, api_key: str | None, max_body: int):
    class Handler(BaseHTTPRequestHandler):
        server_version = "VOIDAI-GPT/1.0"

        def _send(self, status, payload):
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self):
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.end_headers()

        def do_GET(self):
            if self.path == "/health":
                return self._send(200, {"status": "ok", "model": engine.model_name})
            if self.path == "/v1/models":
                return self._send(200, {
                    "object": "list",
                    "data": [{"id": engine.model_name, "object": "model", "owned_by": "voidai"}],
                })
            return self._send(404, {"error": {"message": "not found"}})

        def do_POST(self):
            if self.path != "/v1/chat/completions":
                return self._send(404, {"error": {"message": "not found"}})
            if api_key:
                auth = self.headers.get("Authorization", "")
                if auth != "Bearer " + api_key:
                    return self._send(401, {"error": {"message": "unauthorized"}})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > max_body:
                    return self._send(400, {"error": {"message": "invalid body size"}})
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                messages = payload.get("messages") or []
                if not isinstance(messages, list) or not messages:
                    return self._send(400, {"error": {"message": "messages is required"}})
                max_tokens = max(1, min(int(payload.get("max_tokens") or 256), 2048))
                temperature = float(payload.get("temperature") or 0.8)
                text = engine.chat(messages, max_tokens, temperature)
                return self._send(200, {
                    "id": "chatcmpl-voidai-" + str(int(time.time() * 1000)),
                    "object": "chat.completion",
                    "created": int(time.time()),
                    "model": engine.model_name,
                    "choices": [{
                        "index": 0,
                        "message": {"role": "assistant", "content": text},
                        "finish_reason": "stop",
                    }],
                    "usage": {
                        "prompt_tokens": sum(len(str(m.get("content") or "")) for m in messages) // 4,
                        "completion_tokens": len(text) // 4,
                        "total_tokens": (sum(len(str(m.get("content") or "")) for m in messages) + len(text)) // 4,
                    },
                })
            except Exception as exc:
                return self._send(500, {"error": {"message": str(exc)}})

        def log_message(self, fmt, *args):
            print("%s - %s" % (self.address_string(), fmt % args))

    return Handler


def main():
    parser = argparse.ArgumentParser(description="Serve VOIDAI GPT as an OpenAI-compatible API")
    parser.add_argument("--ckpt", required=True)
    parser.add_argument("--tokenizer", default=None)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--model-name", default="voidai-gpt")
    parser.add_argument("--api-key", default=None)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--max-body", type=int, default=1024 * 1024)
    args = parser.parse_args()

    device = args.device
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    engine = Engine(args.ckpt, device, args.tokenizer, args.model_name)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(engine, args.api_key, args.max_body))
    print(f"serving {args.model_name} on http://{args.host}:{args.port} ({device})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
