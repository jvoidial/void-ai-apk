#!/usr/bin/env python3
"""OpenAI-compatible CPU server for VOIDASI GPT 0.6B.

This is the Hugging Face Spaces deployment path for the public preview model.
It serves the merged `VOIDASI/voidasi-gpt-0.6b` checkpoint with the standard
library HTTP server. Torch and Transformers are imported only when the model is
loaded, so health checks and request validation stay cheap.
"""

from __future__ import annotations

import argparse
import hmac
import json
import os
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODEL_ID = os.environ.get("MODEL_ID", "VOIDASI/voidasi-gpt-0.6b")
SERVED_NAME = os.environ.get("SERVED_NAME", "voidasi-gpt-0.6b")
MAX_NEW_TOKENS = max(1, min(int(os.environ.get("MAX_NEW_TOKENS", "64")), 2048))
MAX_INPUT_TOKENS = max(128, min(int(os.environ.get("MAX_INPUT_TOKENS", "4096")), 32768))
MAX_BODY_BYTES = max(1024, min(int(os.environ.get("MAX_BODY_BYTES", "1048576")), 8 * 1048576))
SPACE_TOKEN = os.environ.get("SPACE_TOKEN", "")
DEFAULT_TEMPERATURE = float(os.environ.get("DEFAULT_TEMPERATURE", "0.6"))
TORCH_THREADS = max(1, int(os.environ.get("TORCH_THREADS", "4")))


def message_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and isinstance(item.get("text"), str):
                parts.append(item["text"])
        return "\n".join(parts)
    return ""


def normalize_messages(payload: dict) -> list[dict]:
    raw = payload.get("messages")
    if not isinstance(raw, list) or not raw:
        raise ValueError("messages must be a non-empty list")
    messages = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        role = str(item.get("role") or "").strip().lower()
        if role not in ("system", "user", "assistant"):
            continue
        text = message_text(item.get("content")).strip()
        if not text:
            continue
        messages.append({"role": role, "content": text})
    if not any(item["role"] == "user" for item in messages):
        raise ValueError("messages must include a user turn")
    if not messages:
        raise ValueError("messages is empty")
    return messages


def request_max_tokens(payload: dict) -> int:
    value = payload.get("max_completion_tokens", payload.get("max_tokens", 256))
    try:
        return max(1, min(int(value), MAX_NEW_TOKENS))
    except (TypeError, ValueError):
        return min(256, MAX_NEW_TOKENS)


def completion_payload(text: str, model: str = SERVED_NAME, prompt_tokens: int = 0,
                       completion_tokens: int = 0) -> dict:
    return {
        "id": "chatcmpl-" + uuid.uuid4().hex,
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [{
            "index": 0,
            "message": {"role": "assistant", "content": text},
            "finish_reason": "stop",
        }],
        "usage": {
            "prompt_tokens": int(prompt_tokens),
            "completion_tokens": int(completion_tokens),
            "total_tokens": int(prompt_tokens) + int(completion_tokens),
        },
    }


class Engine:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.model = None
        self.tokenizer = None

    @property
    def loaded(self) -> bool:
        return self.model is not None and self.tokenizer is not None

    def load(self):
        with self.lock:
            if self.loaded:
                return
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer

            torch.set_num_threads(TORCH_THREADS)
            tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, trust_remote_code=False)
            model = AutoModelForCausalLM.from_pretrained(
                MODEL_ID,
                torch_dtype=torch.float32,
                low_cpu_mem_usage=True,
                trust_remote_code=False,
            )
            model.eval()
            self.tokenizer = tokenizer
            self.model = model

    def generate(self, messages: list[dict], max_tokens: int, temperature: float) -> tuple[str, int, int]:
        self.load()
        import torch

        tokenizer = self.tokenizer
        model = self.model
        try:
            prompt = tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True, enable_thinking=False
            )
        except TypeError:
            prompt = tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
        encoded = tokenizer(
            prompt, return_tensors="pt", truncation=True, max_length=MAX_INPUT_TOKENS
        )
        prompt_tokens = int(encoded["input_ids"].shape[-1])
        kwargs = {
            "max_new_tokens": max(1, min(int(max_tokens), MAX_NEW_TOKENS)),
            "do_sample": temperature > 0,
            "temperature": max(0.0, min(float(temperature), 2.0)),
            "top_p": 0.9,
            "repetition_penalty": 1.05,
            "pad_token_id": tokenizer.eos_token_id,
        }
        with torch.inference_mode():
            output = model.generate(**encoded, **kwargs)
        generated = output[0][prompt_tokens:]
        text = tokenizer.decode(generated, skip_special_tokens=True).strip()
        return text, prompt_tokens, int(generated.shape[-1])


ENGINE = Engine()


class Handler(BaseHTTPRequestHandler):
    server_version = "VoidasiSpace/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args):
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)

    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type, X-VOID-KEY")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status: int, message: str, kind: str = "invalid_request_error") -> None:
        self._send(status, {"error": {"message": message, "type": kind}})

    def _authorized(self) -> bool:
        if not SPACE_TOKEN:
            return True
        header = self.headers.get("Authorization", "")
        token = header[7:].strip() if header.lower().startswith("bearer ") else ""
        token = token or self.headers.get("X-VOID-KEY", "").strip()
        return bool(token) and hmac.compare_digest(token, SPACE_TOKEN)

    def _read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise ValueError("invalid Content-Length")
        if length <= 0:
            raise ValueError("request body is empty")
        if length > MAX_BODY_BYTES:
            raise ValueError("request body is too large")
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError("request body must be JSON")
        if not isinstance(payload, dict):
            raise ValueError("request body must be a JSON object")
        return payload

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type, X-VOID-KEY")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self):
        if self.path.split("?", 1)[0] in ("/health", "/healthz"):
            self._send(200, {
                "status": "ok",
                "model": SERVED_NAME,
                "model_id": MODEL_ID,
                "loaded": ENGINE.loaded,
                "device": "cpu",
            })
            return
        if self.path.split("?", 1)[0] in ("/v1/models", "/models"):
            self._send(200, {
                "object": "list",
                "data": [{"id": SERVED_NAME, "object": "model", "owned_by": "VOIDASI"}],
            })
            return
        self._error(404, "not found", "not_found_error")

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path not in ("/v1/chat/completions", "/api/generate"):
            self._error(404, "not found", "not_found_error")
            return
        if not self._authorized():
            self._error(401, "invalid or missing token", "authentication_error")
            return
        try:
            payload = self._read_json()
            if path == "/api/generate":
                prompt = payload.get("prompt")
                if not isinstance(prompt, str) or not prompt.strip():
                    raise ValueError("prompt must be a non-empty string")
                payload = {"messages": [{"role": "user", "content": prompt}], **payload}
            messages = normalize_messages(payload)
            if payload.get("stream"):
                raise ValueError("streaming is not supported; send stream=false")
            max_tokens = request_max_tokens(payload)
            temperature = payload.get("temperature", DEFAULT_TEMPERATURE)
            try:
                temperature = float(temperature)
            except (TypeError, ValueError):
                temperature = DEFAULT_TEMPERATURE
            text, prompt_tokens, completion_tokens = ENGINE.generate(
                messages, max_tokens, temperature
            )
            if path == "/api/generate":
                self._send(200, {
                    "response": text,
                    "model": SERVED_NAME,
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                })
            else:
                self._send(200, completion_payload(
                    text, prompt_tokens=prompt_tokens, completion_tokens=completion_tokens
                ))
        except ValueError as exc:
            self._error(400, str(exc))
        except Exception as exc:
            print("generation error: %s" % exc, flush=True)
            self._error(500, "generation failed", "server_error")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=os.environ.get("HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "7860")))
    parser.add_argument("--no-warm", action="store_true", help="skip the background model load")
    args = parser.parse_args(argv)

    if not args.no_warm:
        threading.Thread(target=ENGINE.load, name="model-load", daemon=True).start()
    server = Server((args.host, args.port), Handler)
    print("serving %s on http://%s:%d" % (SERVED_NAME, args.host, args.port), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
