"""Zero-dependency OpenAI-compatible chat client.

Works with OpenAI, OpenRouter, Groq, LM Studio, Ollama's OpenAI shim, or any
endpoint that implements POST /chat/completions. Only the standard library is
used so the CLI runs on a bare Python install.
"""

import json
import random
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from . import config, netsec, premium

VALID_ROLES = ("system", "user", "assistant")
REASONING_PREFIXES = ("o1", "o3", "o4", "gpt-5")
MAX_MESSAGE_CHARS = 60000
MAX_TOTAL_CHARS = 180000
MAX_RESPONSE_BYTES = 32 * 1024 * 1024
RETRYABLE_STATUS = (408, 425, 429, 500, 502, 503, 504, 529)


class LLMError(RuntimeError):
    def __init__(self, message, status=None, body=None):
        super().__init__(config.redact(message))
        self.status = status
        self.body = config.redact(body)


def _retry_after_seconds(headers):
    raw = headers.get("Retry-After") if headers else None
    if not raw:
        return 0.0
    try:
        return min(5.0, max(0.0, float(raw)))
    except (TypeError, ValueError):
        pass
    try:
        when = parsedate_to_datetime(str(raw))
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        return min(5.0, max(0.0, (when - datetime.now(timezone.utc)).total_seconds()))
    except (TypeError, ValueError):
        return 0.0


def _retry_delay(attempt, retry_after=0.0):
    base = min(3.0, 0.35 * (2 ** max(0, attempt)))
    return min(5.0, max(base + random.uniform(0, 0.15), retry_after or 0.0))


def _is_reasoning_model(model):
    name = str(model or "").rsplit("/", 1)[-1].lower()
    return name.startswith(REASONING_PREFIXES)


def _content_text(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return _content_text(value.get("text") or value.get("content"))
    if isinstance(value, list):
        parts = []
        for part in value:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict):
                text = part.get("text")
                if isinstance(text, str):
                    parts.append(text)
                elif isinstance(part.get("content"), str):
                    parts.append(part["content"])
        return "\n".join(part for part in parts if part)
    return str(value)


def _chat_payload(model, messages, max_tokens, temperature, reasoning=True, provider=None,
                  reasoning_effort=None, response_format=None, tools=None,
                  tool_choice=None, verbosity=None):
    payload = {"model": model, "messages": _clean_messages(messages)}
    if reasoning and _is_reasoning_model(model):
        payload["max_completion_tokens"] = int(max_tokens)
    else:
        payload["max_tokens"] = int(max_tokens)
        payload["temperature"] = float(temperature if temperature is not None else 0.6)
    if provider:
        payload["provider"] = dict(provider)
    if reasoning_effort is not None:
        payload["reasoning_effort"] = str(reasoning_effort)
    if response_format is not None:
        payload["response_format"] = response_format
    if tools is not None:
        payload["tools"] = tools
    if tool_choice is not None:
        payload["tool_choice"] = tool_choice
    if verbosity is not None:
        payload["verbosity"] = verbosity
    return payload


def _clean_messages(messages):
    if isinstance(messages, tuple):
        messages = list(messages)
    if not isinstance(messages, list) or not messages:
        raise ValueError("messages must be a non-empty list")
    cleaned = []
    for message in messages:
        if not isinstance(message, dict):
            raise ValueError("each message must be an object")
        role = message.get("role")
        if role not in VALID_ROLES:
            raise ValueError("invalid role: %r" % (role,))
        content = message.get("content")
        if content is None:
            continue
        cleaned.append({"role": role, "content": str(content)})
    if not cleaned:
        raise ValueError("messages contained no content")
    return cleaned


def _clip_middle(text, limit):
    if limit <= 0:
        return ""
    if len(text) <= limit:
        return text
    head = int(limit * 0.6)
    tail = int(limit * 0.35)
    marker = "\n\n...[%d chars trimmed]...\n\n" % (len(text) - head - tail)
    over = (head + tail + len(marker)) - limit
    if over > 0:
        head = max(0, head - over)
    return text[:head] + marker + text[-tail:]


def fit_messages(messages, budget=MAX_TOTAL_CHARS, max_message_chars=MAX_MESSAGE_CHARS):
    """Clamp a conversation to a provider-safe size without losing the latest turn.

    System messages are kept first, the newest turn is always preserved, and
    older turns are dropped whole. A single oversized message is clipped from
    the middle so the start and end remain readable.
    """
    cleaned = _clean_messages(messages)
    clamped = []
    for message in cleaned:
        clamped.append({
            "role": message["role"],
            "content": _clip_middle(message["content"], max_message_chars),
        })
    if sum(len(item["content"]) for item in clamped) <= budget:
        return clamped

    systems = [item for item in clamped if item["role"] == "system"]
    conversation = [item for item in clamped if item["role"] != "system"]
    kept = conversation[-1:] if conversation else []
    used = sum(len(item["content"]) for item in systems + kept)

    if used > budget:
        room = max(200, budget - sum(len(item["content"]) for item in kept))
        systems = [
            {"role": "system", "content": _clip_middle(item["content"], room)}
            for item in systems[:1]
        ]
        used = sum(len(item["content"]) for item in systems + kept)
        if used > budget and kept:
            last = kept[-1]
            room = max(200, budget - sum(len(item["content"]) for item in systems))
            kept = [{"role": last["role"], "content": _clip_middle(last["content"], room)}]
            used = sum(len(item["content"]) for item in systems + kept)

    for message in reversed(conversation[:-1]):
        size = len(message["content"])
        if used + size > budget:
            break
        kept.insert(0, message)
        used += size
    return systems + kept


class LLMClient:
    def __init__(self, api_key=None, base_url=None, model=None, timeout=60,
                 max_retries=1, extra_headers=None):
        if api_key is not None and not isinstance(api_key, str):
            raise LLMError("api key must be a string")
        if model is not None and not isinstance(model, str):
            raise LLMError("model must be a string")
        self.api_key = api_key if api_key is not None else config.api_key()
        try:
            self.base_url = netsec.validate_base_url(base_url or config.base_url())
        except ValueError as exc:
            raise LLMError(str(exc))
        self.model = model or config.model()
        self.timeout = timeout
        self.max_retries = max(0, int(max_retries))
        self.extra_headers = dict(extra_headers or {})

    def endpoint(self):
        if self.base_url.endswith("/chat/completions"):
            return self.base_url
        return self.base_url + "/chat/completions"

    def _local_endpoint(self):
        host = urllib.parse.urlparse(self.base_url).hostname or ""
        return host in ("localhost", "127.0.0.1", "::1") or host.endswith(".local")

    def configured(self):
        return bool(self.api_key) or self._local_endpoint()

    def describe(self):
        return {
            "base_url": config.redact(self.base_url),
            "model": self.model,
            "key_set": self.configured(),
        }

    def chat(self, messages, model=None, max_tokens=4096, temperature=0.6, timeout=None,
             reasoning_effort=None, response_format=None, tools=None,
             tool_choice=None, verbosity=None, budget=None, max_message_chars=None):
        if not self.configured():
            raise LLMError(
                "No API key configured. Set OPENAI_API_KEY (or VOIDAI_GPT_KEY), "
                "or point --base-url at a local model server."
            )
        selected_model = model or self.model
        if premium.enabled() and premium.is_premium_model(selected_model):
            if budget is None:
                budget = premium.max_input_chars()
            if max_message_chars is None:
                max_message_chars = premium.max_input_chars()
        fit_kwargs = {}
        if budget is not None:
            fit_kwargs["budget"] = int(budget)
        if max_message_chars is not None:
            fit_kwargs["max_message_chars"] = int(max_message_chars)
        payload = _chat_payload(
            selected_model, fit_messages(messages, **fit_kwargs), max_tokens, temperature,
            reasoning=True,
            provider=config.openrouter_provider_policy() if config.is_openrouter_url(self.base_url) else None,
            reasoning_effort=reasoning_effort,
            response_format=response_format,
            tools=tools,
            tool_choice=tool_choice,
            verbosity=verbosity,
        )
        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key
        headers.update(self.extra_headers)
        request = urllib.request.Request(self.endpoint(), data=body, headers=headers, method="POST")
        timeout = timeout if timeout is not None else self.timeout

        opener = urllib.request.build_opener(netsec.NoRedirectHandler())
        attempt = 0
        while True:
            try:
                with opener.open(request, timeout=timeout) as response:
                    status = getattr(response, "status", 200)
                    data = response.read(MAX_RESPONSE_BYTES + 1)
                    if len(data) > MAX_RESPONSE_BYTES:
                        raise LLMError(
                            "Model response exceeds %d bytes" % MAX_RESPONSE_BYTES,
                            status=status,
                        )
                    raw = data.decode("utf-8", "replace")
                if status in (204, 205) or not raw.strip():
                    if attempt < self.max_retries:
                        attempt += 1
                        time.sleep(_retry_delay(attempt, _retry_after_seconds(response.headers)))
                        continue
                    raise LLMError(
                        "Empty response from model endpoint (HTTP %s)" % status,
                        status=status,
                    )
                try:
                    return self._extract(raw)
                except LLMError as exc:
                    if "no choices" in str(exc).lower() and attempt < self.max_retries:
                        attempt += 1
                        time.sleep(_retry_delay(attempt, _retry_after_seconds(response.headers)))
                        continue
                    raise
            except urllib.error.HTTPError as exc:
                data = exc.read(MAX_RESPONSE_BYTES + 1) if exc.fp else b""
                raw = data[:MAX_RESPONSE_BYTES].decode("utf-8", "replace")
                if exc.code in RETRYABLE_STATUS and attempt < self.max_retries:
                    attempt += 1
                    time.sleep(_retry_delay(attempt, _retry_after_seconds(exc.headers)))
                    continue
                raise LLMError(self._error_message(exc.code, raw), status=exc.code, body=raw)
            except urllib.error.URLError as exc:
                raise LLMError("Cannot reach %s: %s" % (self.endpoint(), exc.reason))
            except TimeoutError:
                raise LLMError("Request to %s timed out" % self.endpoint())

    def complete(self, prompt, system=None, **kwargs):
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        return self.chat(messages, **kwargs)

    @staticmethod
    def _error_message(status, raw):
        message = ""
        try:
            data = json.loads(raw) if raw and raw.strip() else None
        except ValueError:
            data = None
        if isinstance(data, dict):
            error = data.get("error")
            if isinstance(error, dict):
                message = error.get("message") or ""
            elif isinstance(error, str):
                message = error
            if not message:
                message = data.get("message") or ""
        if not message:
            message = (raw or "").strip()[:300]
        return "HTTP %s%s" % (status, (": " + message) if message else "")

    @staticmethod
    def _extract(raw):
        if not raw or not raw.strip():
            raise LLMError("Empty response from model endpoint")
        try:
            data = json.loads(raw)
        except ValueError:
            raise LLMError("Model endpoint returned non-JSON: " + raw.strip()[:200])
        if not isinstance(data, dict):
            raise LLMError("Model endpoint returned an unexpected response")
        choices = data.get("choices")
        if isinstance(choices, list) and choices:
            choice = choices[0] if isinstance(choices[0], dict) else {}
            message = choice.get("message")
            content = _content_text(message.get("content")) if isinstance(message, dict) else ""
            if not content:
                content = _content_text(choice.get("text"))
        else:
            content = _content_text(data.get("output_text"))
        if not content:
            error = data.get("error")
            detail = error.get("message") if isinstance(error, dict) else (error or data)
            raise LLMError("No choices in response: %s" % str(detail)[:300])
        return content
