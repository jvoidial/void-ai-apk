"""VOIDASI production chat client for a CPU Hugging Face Space."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

USER_AGENT = "VOIDASI/1.0 (+https://github.com/jvoidial/void-ai-apk)"

PROVIDERS = (
    {
        "name": "groq",
        "base": "https://api.groq.com/openai/v1",
        "env": "GROQ_API_KEY",
        "models": ("openai/gpt-oss-120b", "openai/gpt-oss-20b", "llama-3.1-8b-instant"),
    },
    {
        "name": "openrouter",
        "base": "https://openrouter.ai/api/v1",
        "env": "OPENROUTER_API_KEY",
        "models": (
            "google/gemma-4-31b-it:free",
            "google/gemma-4-26b-a4b-it:free",
            "nvidia/nemotron-3-ultra-550b-a55b:free",
            "z-ai/glm-5.3:free",
        ),
    },
)


def _post(url: str, key: str, payload: dict, timeout: int = 180) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
            "HTTP-Referer": "https://github.com/jvoidial/void-ai-apk",
            "X-Title": "VOIDASI",
            "Authorization": "Bearer " + key,
        },
        method="POST",
    )
    last = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")[:500]
            last = RuntimeError("HTTP %s: %s" % (exc.code, body))
            if exc.code == 429 or 500 <= exc.code < 600:
                time.sleep(min(5 * (attempt + 1), 20))
                continue
            raise last from exc
    raise last


def _reply(payload: dict) -> str:
    message = (payload.get("choices", [{}])[0].get("message", {}) or {})
    content = message.get("content")
    if isinstance(content, list):
        content = "".join(str(part.get("text", "")) for part in content if isinstance(part, dict))
    return str(content or message.get("reasoning") or message.get("reasoning_content") or "").strip()


def _messages(history, message: str) -> list[dict]:
    system = {
        "role": "system",
        "content": (
            "You are VOIDASI GPT. Answer directly, specifically, and completely. "
            "Do not use canned refusals. State uncertainty when it is real."
        ),
    }
    output = [system]
    for item in history or []:
        if isinstance(item, dict):
            role = item.get("role")
            content = item.get("content")
            if role in {"user", "assistant"} and content:
                output.append({"role": role, "content": str(content)})
        elif isinstance(item, (list, tuple)) and len(item) == 2 and item[0]:
            output.append({"role": "user", "content": str(item[0])})
            if item[1]:
                output.append({"role": "assistant", "content": str(item[1])})
    output.append({"role": "user", "content": message})
    return output


def chat(message: str, history, model: str = "") -> str:
    if not str(message or "").strip():
        return "Type a prompt."
    selected = str(model or "").strip()
    errors = []
    providers = PROVIDERS
    if selected:
        groq_override = os.environ.get("GROQ_MODEL", "").strip()
        openrouter_override = os.environ.get("OPENROUTER_MODEL", "").strip()
        providers = tuple(
            provider for provider in PROVIDERS
            if selected in provider["models"]
            or (provider["name"] == "groq" and selected == groq_override)
            or (provider["name"] == "openrouter" and selected == openrouter_override)
        )
    for provider in providers:
        key = os.environ.get(provider["env"], "").strip()
        if not key:
            continue
        override_name = "GROQ_MODEL" if provider["name"] == "groq" else "OPENROUTER_MODEL"
        provider_override = os.environ.get(override_name, "").strip()
        candidates = list(provider["models"])
        if selected and selected in candidates:
            candidates = [selected] + [item for item in candidates if item != selected]
        elif selected and (
            (provider["name"] == "groq" and selected == provider_override)
            or (provider["name"] == "openrouter" and selected == provider_override)
        ):
            candidates = [selected] + candidates
        elif not selected and provider_override:
            candidates = [provider_override] + [item for item in candidates if item != provider_override]
        for model_id in candidates:
            payload = {
                "model": model_id,
                "messages": _messages(history, message),
                "temperature": 0,
                "max_tokens": 1024,
                "stream": False,
            }
            try:
                answer = _reply(_post(provider["base"] + "/chat/completions", key, payload))
            except Exception as exc:
                errors.append("%s/%s: %s" % (provider["name"], model_id, exc))
                continue
            if answer:
                return answer
            errors.append("%s/%s: empty reply" % (provider["name"], model_id))
    if errors:
        return "No provider answered. Check the Space secrets and rate limits.\n\n" + "\n".join(errors[-3:])
    return "No provider key is configured. Add GROQ_API_KEY or OPENROUTER_API_KEY as a Space secret."


def build_demo():
    import gradio as gr

    model_choices = []
    for provider in PROVIDERS:
        if not os.environ.get(provider["env"], "").strip():
            continue
        for model_id in provider["models"]:
            if model_id not in model_choices:
                model_choices.append(model_id)
    for override_name in ("GROQ_MODEL", "OPENROUTER_MODEL"):
        override_model = os.environ.get(override_name, "").strip()
        provider_name = "groq" if override_name == "GROQ_MODEL" else "openrouter"
        provider = next(
            (item for item in PROVIDERS if item["name"] == provider_name),
            None,
        )
        if provider and not os.environ.get(provider["env"], "").strip():
            continue
        if override_model and override_model not in model_choices:
            model_choices.append(override_model)
    default_model = os.environ.get("GROQ_MODEL", "").strip()
    if not default_model:
        default_model = os.environ.get("OPENROUTER_MODEL", "").strip()
    if default_model not in model_choices:
        default_model = model_choices[0]
    model_input = gr.Dropdown(
        choices=model_choices,
        value=default_model,
        label="Model",
        info="Select a hosted model. Provider credentials are configured by the Space owner.",
    )
    return gr.ChatInterface(
        fn=chat,
        title="VOIDASI Production",
        description=(
            "Hosted VOIDASI client. It uses a free Groq or OpenRouter model. "
            "This is not the VOIDASI fine-tune and not local inference."
        ),
        examples=["Explain quicksort plainly.", "Write a Python retry decorator."],
        additional_inputs=[model_input],
    )


if __name__ == "__main__":
    build_demo().launch(server_name="0.0.0.0", server_port=7860)
