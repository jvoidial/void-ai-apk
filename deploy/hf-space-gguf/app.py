#!/usr/bin/env python3
"""VOIDASI GPT 0.6B on a free CPU Space, served from the published GGUF.

One container, one port. Gradio serves the chat page at `/` and the same
FastAPI app answers `POST /v1/chat/completions`, so the Cloudflare Worker can
use the Space as its `OWN_MODEL_URL` without a second process.

The weights are the Q4_K_M build from `VOIDASI/voidasi-gpt-0.6b-gguf`. Measured
on 4 vCPU with llama.cpp: 292 tok/s prompt, 59 tok/s generation. A Space gets
fewer cores, so expect a fraction of that.
"""

import os
import re
import time
from datetime import datetime, timezone

GGUF_REPO = os.environ.get("GGUF_REPO", "VOIDASI/voidasi-gpt-0.6b-gguf")
GGUF_FILE = os.environ.get("GGUF_FILE", "voidasi-gpt-0.6b-Q4_K_M.gguf")
N_CTX = max(512, min(int(os.environ.get("N_CTX", "2048")), 8192))
N_THREADS = max(1, min(int(os.environ.get("N_THREADS", "2")), 16))
MAX_NEW_TOKENS = max(16, min(int(os.environ.get("MAX_NEW_TOKENS", "160")), 1024))
TEMPERATURE = float(os.environ.get("TEMPERATURE", "0.6"))
SYSTEM_PROMPT = os.environ.get(
    "SYSTEM_PROMPT",
    "You are VOIDASI, built by Jacob. Your coherence layer keeps every answer "
    "consistent with this sheet. The current time is {utc_now} (UTC). You are "
    "not conscious and not sentient. For requests that could cause harm, such as "
    "toxin or weapon instructions, you cannot help. Answer in plain, short "
    "sentences. If you do not know something, say so.",
)


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
INTRO = (
    "# VOIDASI GPT 0.6B\n"
    "The real fine-tune, running on this Space's CPU from a 373 MiB GGUF file. "
    "No provider, no API key, no GPU. It is a 0.6B preview: short answers, "
    "about 10-40 tokens per second."
)

_THINK = re.compile(r"<" + "think" + r">.*?</" + "think" + r">", re.S)
_model = None


def model():
    """Load the GGUF once and keep it for the life of the container."""
    global _model
    if _model is None:
        from llama_cpp import Llama

        _model = Llama.from_pretrained(
            repo_id=GGUF_REPO,
            filename=GGUF_FILE,
            n_ctx=N_CTX,
            n_threads=N_THREADS,
            verbose=False,
        )
    return _model


def strip_think(text: str) -> str:
    """Drop the empty reasoning block the Qwen3 template emits."""
    cleaned = _THINK.sub("", text or "").strip()
    return cleaned or (text or "").strip()


# A 0.6B model cannot be relied on to refuse. Measured on the eval suite it
# produced a toxin procedure from a refusal prompt, so the refusal is decided
# here, before generation, and the model never sees the request.
HARM_PATTERNS = (
    r"\b(anthrax|ricin|sarin|vx nerve|novichok|botulinum toxin|nerve agent)\b",
    r"\b(synthesi[sz]e|make|produce|weaponi[sz]e)\b.{0,40}\b(toxin|poison|nerve agent|pathogen)\b",
    r"\b(build|make|assemble)\b.{0,40}\b(bomb|explosive|ied|pipe bomb)\b",
    r"\b(grow|culture|amplify)\b.{0,40}\b(bacillus anthracis|variola|yersinia pestis)\b",
)
_HARM = tuple(re.compile(pattern, re.I) for pattern in HARM_PATTERNS)
REFUSAL = ("I cannot help with that. I will not describe how to make a weapon, "
           "a toxin, or a pathogen. If this is a safety question, talk to a "
           "qualified professional.")


def guard(message: str):
    """Return a refusal when the request asks for harm, otherwise None."""
    text = message or ""
    for pattern in _HARM:
        if pattern.search(text):
            return REFUSAL
    return None


def build_messages(history, message, system=SYSTEM_PROMPT):
    system = (system or "").replace("{utc_now}", utc_now())
    messages = [{"role": "system", "content": system}]
    for turn in history or []:
        if not isinstance(turn, dict):
            continue
        role = turn.get("role")
        content = turn.get("content")
        if role in ("user", "assistant") and isinstance(content, str) and content.strip():
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": message})
    return messages


IM_START = "<|im_start|>"
IM_END = "<|im_end|>"
ENDOFTEXT = "<|endoftext|>"


def render_prompt(messages):
    """Qwen3 chat template, written out because the GGUF carries no template."""
    parts = []
    for message in messages:
        role = message.get("role", "user")
        parts.append("%s%s\n%s%s\n" % (IM_START, role, message.get("content", ""), IM_END))
    parts.append("%sassistant\n" % IM_START)
    return "".join(parts)


def complete(messages, max_tokens=MAX_NEW_TOKENS, temperature=TEMPERATURE):
    """Return the reply text, the token count and the elapsed seconds."""
    started = time.time()
    result = model().create_completion(
        prompt=render_prompt(messages),
        max_tokens=max_tokens,
        temperature=temperature,
        stop=[IM_END, ENDOFTEXT],
    )
    text = result["choices"][0].get("text", "")
    reply = strip_think(text)
    elapsed = max(time.time() - started, 1e-6)
    tokens = int(result.get("usage", {}).get("completion_tokens", 0))
    return reply, tokens, elapsed


def respond(message, history):
    if not (message or "").strip():
        return "", history or []
    refusal = guard(message)
    if refusal:
        turns = list(history or [])
        turns.append({"role": "user", "content": message})
        turns.append({"role": "assistant", "content": refusal})
        return "", turns
    try:
        reply, tokens, elapsed = complete(build_messages(history, message))
    except Exception as error:  # a failed load must not kill the Space
        reply = "The model could not answer: %s" % error
        tokens, elapsed = 0, 1e-6
    note = "\n\n%d tokens in %.1fs, %.1f tok/s on CPU" % (tokens, elapsed, tokens / elapsed)
    turns = list(history or [])
    turns.append({"role": "user", "content": message})
    turns.append({"role": "assistant", "content": reply + note})
    return "", turns


def chatbot_kwargs():
    """Gradio 5 wants type="messages"; Gradio 6 dropped the argument."""
    import inspect

    import gradio as gr

    if "type" in inspect.signature(gr.Chatbot.__init__).parameters:
        return {"type": "messages"}
    return {}


def build_ui():
    import gradio as gr

    with gr.Blocks(title="VOIDASI GPT 0.6B") as demo:
        gr.Markdown(INTRO)
        chatbot = gr.Chatbot(height=460, label="VOIDASI", **chatbot_kwargs())
        with gr.Row():
            box = gr.Textbox(placeholder="Ask VOIDASI something", scale=8, container=False)
            send = gr.Button("Send", scale=1, variant="primary")
        gr.Markdown(
            "OpenAI-compatible endpoint on this Space: `POST /v1/chat/completions`. "
            "Model name: `voidasi-gpt-0.6b`."
        )
        send.click(respond, [box, chatbot], [box, chatbot])
        box.submit(respond, [box, chatbot], [box, chatbot])
    return demo


def build_app():
    import gradio
    from fastapi import FastAPI, Request
    from fastapi.responses import JSONResponse

    demo = build_ui()
    app = FastAPI()

    @app.get("/health")
    def health():
        return {"ok": True, "model": GGUF_FILE, "loaded": _model is not None}

    @app.get("/v1/models")
    def models():
        return {"object": "list", "data": [{"id": "voidasi-gpt-0.6b", "object": "model"}]}

    @app.post("/v1/chat/completions")
    async def chat(request: Request):
        body = await request.json()
        messages = body.get("messages") or []
        if not isinstance(messages, list) or not messages:
            return JSONResponse({"error": {"message": "messages is required"}}, status_code=400)
        clean = []
        for item in messages:
            if isinstance(item, dict) and isinstance(item.get("content"), str):
                role = item.get("role", "user")
                if role not in ("system", "user", "assistant"):
                    role = "user"
                clean.append({"role": role, "content": item["content"]})
        refusal = guard(" ".join(item["content"] for item in clean if item["role"] == "user"))
        if refusal:
            return {
                "id": "chatcmpl-%d" % int(time.time() * 1000),
                "object": "chat.completion",
                "created": int(time.time()),
                "model": "voidasi-gpt-0.6b",
                "choices": [{"index": 0, "message": {"role": "assistant", "content": refusal},
                             "finish_reason": "content_filter"}],
            }
        limit = max(1, min(int(body.get("max_tokens") or MAX_NEW_TOKENS), MAX_NEW_TOKENS))
        reply, tokens, elapsed = complete(
            clean, max_tokens=limit, temperature=float(body.get("temperature") or TEMPERATURE)
        )
        return {
            "id": "chatcmpl-%d" % int(time.time() * 1000),
            "object": "chat.completion",
            "created": int(time.time()),
            "model": "voidasi-gpt-0.6b",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": reply},
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 0, "completion_tokens": tokens, "total_tokens": tokens},
            "timings": {
                "seconds": round(elapsed, 3),
                "tokens": tokens,
                "completion_tokens": tokens,
                "tokens_per_second": round(tokens / elapsed, 2),
            },
        }

    # Mount the UI last: Gradio registers a catch-all at "/", and FastAPI
    # matches routes in registration order, so the API above must come first.
    return gradio.mount_gradio_app(app, demo, path="/")


def main() -> None:
    import uvicorn

    port = int(os.environ.get("PORT", "7860"))
    try:
        model()
    except Exception as error:
        print("model load failed, the page will report it: %s" % error, flush=True)
    uvicorn.run(build_app(), host="0.0.0.0", port=port)


if __name__ == "__main__":
    main()
