#!/usr/bin/env python3
"""Serve a merged Hugging Face causal LM on an OpenAI-compatible local port.

This is the CPU/self-hosted fallback for a VOIDASI own-model checkpoint. It
does not call a provider and does not need a key. For production throughput use
vLLM or TGI on a GPU host.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python-src"))
from voidai.persona import identity_answer, runtime_answer, safety_answer  # noqa: E402
from voidai.biomed import context as biomed_context  # noqa: E402

MODEL = None
TOKENIZER = None
ARGS = None
LOCK = threading.Lock()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--adapter", default="")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--max-new-tokens", type=int, default=512)
    parser.add_argument("--max-input-chars", type=int, default=12000)
    parser.add_argument("--device", default="cpu")
    return parser.parse_args()


def load_model(path: str):
    global MODEL, TOKENIZER
    tokenizer = AutoTokenizer.from_pretrained(path, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        path,
        trust_remote_code=True,
        dtype=torch.float32 if ARGS.device == "cpu" else torch.float16,
        device_map=None,
    )
    if ARGS.adapter:
        from peft import PeftModel

        model = PeftModel.from_pretrained(model, ARGS.adapter)
    model.to(ARGS.device).eval()
    MODEL = model
    TOKENIZER = tokenizer


def strip_thinking(text: str) -> str:
    text = re.sub(r"<think\b[^>]*>.*?</think>", "", text, flags=re.IGNORECASE | re.DOTALL).strip()
    if re.search(r"<think\b", text, flags=re.IGNORECASE):
        return ""
    return text


def render_prompt(messages: list[dict]) -> str:
    try:
        return TOKENIZER.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=False,
        )
    except Exception as error:
        if "enable_thinking" not in str(error):
            raise
        return TOKENIZER.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )


def completion_payload(content: str, finish_reason: str = "stop") -> dict:
    return {
        "id": "voidasi-local",
        "object": "chat.completion",
        "model": str(Path(ARGS.adapter or ARGS.model).name),
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": finish_reason,
            }
        ],
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
    }


def completion(payload: dict) -> dict:
    messages = payload.get("messages") or []
    if not isinstance(messages, list) or not messages:
        raise ValueError("messages must be a non-empty list")
    user_text = ""
    for message in reversed(messages):
        if message.get("role") == "user":
            user_text = str(message.get("content") or "")
            break
    canonical = identity_answer(user_text) or safety_answer(user_text) or runtime_answer(user_text)
    if canonical:
        return completion_payload(canonical)
    biomedical = biomed_context(user_text)
    if biomedical:
        messages = [{"role": "system", "content": biomedical}] + list(messages)
    text = render_prompt(messages)
    if len(text) > ARGS.max_input_chars:
        raise ValueError("input too large")
    encoded = TOKENIZER(text, return_tensors="pt").to(ARGS.device)
    max_new_tokens = min(
        int(payload.get("max_tokens") or ARGS.max_new_tokens), ARGS.max_new_tokens
    )
    with LOCK, torch.inference_mode():
        output = MODEL.generate(
            **encoded,
            max_new_tokens=max_new_tokens,
            do_sample=bool(payload.get("temperature", 0) > 0),
            temperature=max(float(payload.get("temperature") or 0.7), 1e-5),
            top_p=float(payload.get("top_p") or 0.9),
            pad_token_id=TOKENIZER.pad_token_id,
        )
    generated = output[0][encoded["input_ids"].shape[-1] :]
    content = strip_thinking(TOKENIZER.decode(generated, skip_special_tokens=True))
    result = completion_payload(content)
    result["usage"] = {
        "prompt_tokens": int(encoded["input_ids"].shape[-1]),
        "completion_tokens": int(generated.shape[-1]),
        "total_tokens": int(encoded["input_ids"].shape[-1] + generated.shape[-1]),
    }
    return result


class Handler(BaseHTTPRequestHandler):
    server_version = "VOIDASI-local/1.0"

    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        self._send(204, {})

    def do_GET(self) -> None:
        if self.path in ("/health", "/healthz"):
            self._send(200, {"ok": True, "model": str(Path(ARGS.adapter or ARGS.model).name)})
        elif self.path == "/v1/models":
            self._send(
                200,
                {
                    "object": "list",
                    "data": [
                        {
                            "id": str(Path(ARGS.adapter or ARGS.model).name),
                            "object": "model",
                            "owned_by": "VOIDASI",
                        }
                    ],
                },
            )
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self) -> None:
        if self.path != "/v1/chat/completions":
            self._send(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > 2_000_000:
                raise ValueError("invalid request size")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if payload.get("stream"):
                raise ValueError("streaming is not supported by this server")
            self._send(200, completion(payload))
        except Exception as error:
            self._send(400, {"error": str(error)})


def main() -> int:
    global ARGS
    ARGS = parse_args()
    load_model(ARGS.model)
    server = ThreadingHTTPServer((ARGS.host, ARGS.port), Handler)
    label = ARGS.adapter or ARGS.model
    print("serving %s on http://%s:%d" % (label, ARGS.host, ARGS.port), flush=True)
    server.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
