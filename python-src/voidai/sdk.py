"""Standard-library client for the VOIDAI Worker and OpenAI-compatible APIs."""

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

from . import __version__, config
from .llm import _clean_messages


class VoidAIError(RuntimeError):
    def __init__(self, message, status=None, body=None):
        super().__init__(config.redact(message))
        self.status = status
        self.body = config.redact(body)


@dataclass
class ChatResult:
    text: str
    mode: str = ""
    model: str = ""
    sources: list = field(default_factory=list)
    raw: dict = field(default_factory=dict)


class VoidAIClient:
    """Small client for VOIDAI's Worker protocol or any OpenAI-compatible API.

    Worker mode sends ``X-VOID-KEY`` and optionally a Supabase access token.
    OpenAI mode sends a bearer key and appends ``/chat/completions`` when the
    base URL does not already include it.
    """

    def __init__(self, base_url=None, api_key=None, gate_key=None, model=None,
                 timeout=60, max_retries=1, headers=None, protocol=None):
        self.base_url = (base_url or config.base_url()).rstrip("/")
        self.gate_key = gate_key
        self.api_key = api_key
        self.model = model or config.model()
        self.timeout = timeout
        self.max_retries = max(0, int(max_retries))
        self.extra_headers = dict(headers or {})
        host = urllib.parse.urlparse(self.base_url).hostname or ""
        self.protocol = protocol or (
            "worker" if gate_key or host.endswith(".workers.dev") else "openai"
        )

    def _chat_url(self):
        if self.protocol == "worker":
            return self.base_url
        if self.base_url.endswith("/chat/completions"):
            return self.base_url
        return self.base_url + "/chat/completions"

    def _headers(self, json_body=False):
        headers = {
            "Accept": "application/json",
            "User-Agent": "VOIDAI-SDK/" + __version__,
        }
        if json_body:
            headers["Content-Type"] = "application/json"
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key
        if self.gate_key:
            headers["X-VOID-KEY"] = self.gate_key
        headers.update(self.extra_headers)
        return headers

    def _request(self, method, url, payload=None, timeout=None):
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(
            url, data=body, headers=self._headers(payload is not None), method=method
        )
        attempt = 0
        while True:
            try:
                with urllib.request.urlopen(
                    request, timeout=timeout if timeout is not None else self.timeout
                ) as response:
                    raw = response.read().decode("utf-8", "replace")
                return json.loads(raw) if raw.strip() else {}
            except urllib.error.HTTPError as exc:
                raw = exc.read().decode("utf-8", "replace") if exc.fp else ""
                if exc.code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                    attempt += 1
                    time.sleep(0.5 * attempt)
                    continue
                raise VoidAIError(
                    self._error_message(exc.code, raw), status=exc.code, body=raw
                )
            except urllib.error.URLError as exc:
                raise VoidAIError("Cannot reach %s: %s" % (url, exc.reason))
            except TimeoutError:
                raise VoidAIError("Request to %s timed out" % url)

    @staticmethod
    def _error_message(status, raw):
        message = ""
        try:
            data = json.loads(raw) if raw and raw.strip() else {}
        except ValueError:
            data = {}
        error = data.get("error") if isinstance(data, dict) else None
        if isinstance(error, dict):
            message = error.get("message") or ""
        elif isinstance(error, str):
            message = error
        if not message:
            message = (raw or "").strip()[:300]
        return "HTTP %s%s" % (status, (": " + message) if message else "")

    def chat(self, messages, mode=None, user_id=None, max_tokens=4096,
             temperature=0.6, model=None, timeout=None):
        if isinstance(messages, str):
            messages = [{"role": "user", "content": messages}]
        payload = {
            "model": model or self.model,
            "messages": _clean_messages(messages),
            "max_tokens": int(max_tokens),
            "temperature": float(temperature),
        }
        if mode:
            payload["mode"] = mode
        if user_id:
            payload["user_id"] = user_id
        data = self._request("POST", self._chat_url(), payload, timeout=timeout)
        choices = data.get("choices") if isinstance(data, dict) else None
        if not choices:
            error = data.get("error") if isinstance(data, dict) else data
            detail = error.get("message") if isinstance(error, dict) else error
            raise VoidAIError("No choices in response: %s" % (detail,))
        content = (choices[0].get("message") or {}).get("content")
        if content is None:
            raise VoidAIError("Response contained no message content")
        return ChatResult(
            text=str(content),
            mode=str(data.get("mode") or mode or ""),
            model=str(data.get("model_used") or data.get("model") or payload["model"]),
            sources=list(data.get("sources") or []),
            raw=data,
        )

    def health(self, timeout=None):
        if self.protocol != "worker":
            raise VoidAIError("health() is only available for Worker protocol")
        data = self._request("GET", self.base_url + "/health", timeout=timeout)
        if not isinstance(data, dict):
            raise VoidAIError("Health response was not a JSON object")
        return data
