"""VOIDAI HTTP server (standard library only).

Run:
    python -m voidai.server
    VOIDAI_HOST=0.0.0.0 VOIDAI_PORT=3000 python -m voidai.server

Endpoints:
    GET  /health
    GET  /api/agents
    GET  /api/memory?user=<id>
    GET  /api/history?user=<id>
    GET  /api/astra/status
    GET  /v1/models
    GET  /scan?topic=<text>  aggregate bounded knowledge scan
    GET  /packs?q=<text>     local math, CS, science, paper, patent, and boundary packs
    GET  /papers?q=<text>&source=openalex|arxiv|pubmed|crossref  live paper metadata
    GET  /live?q=<text>&verify=1&recent=1    live leads with optional DOI checks
    GET  /research?q=<text>&live=1           route open questions to sources and evidence tests
    GET  /doi?doi=<doi>      DOI status: retraction and open access
    GET  /patents?q=<text>   local patent catalog plus optional USPTO ODP
    GET  /science?q=<text>   science and academic reference catalog
    GET  /claims?q=<text>    pseudoscience and rejected-claim boundary catalog
    GET  /scan/notes?query=&category=  local scan notes
    POST /scan/notes    {"action":"add|list|remove|audit", ...}
    POST /api/chat      {"message", "user_id"?, "session_id"?, "mode"?, "history"?}
    POST /api/astra/chat {"message" or "messages", "mode"?}
    POST /v1/chat/completions  OpenAI-compatible chat
    POST /api/tool      {"tool_name", "args"?}
    GET  /web/<path>    static files from VOIDAI_WEB_DIR (optional)
"""

import hmac
import json
import os
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import astra, chat, config, doi, knowledge_packs, live, phb, research_router, scan as knowledge_scan, scan_notes, scholarship
from .llm import LLMClient, LLMError
from .memory_mesh import summary as memory_summary
from .sdk import VoidAIClient, VoidAIError

PKG_DIR = Path(__file__).resolve().parent
AGENTS_DIR = Path(os.environ.get("VOIDAI_AGENTS_DIR") or (PKG_DIR / "agents"))
TOOLS_DIR = Path(os.environ.get("VOIDAI_TOOLS_DIR") or (PKG_DIR / "tools"))
WEB_DIR = Path(os.environ.get("VOIDAI_WEB_DIR") or (PKG_DIR / "web"))
MAX_BODY = 2 * 1024 * 1024
TOOL_TIMEOUT = 60
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}
ALLOWED_LLM_HOSTS = {
    "api.openai.com", "api.groq.com", "openrouter.ai",
    "eu.openrouter.ai", "us.openrouter.ai",
    "generativelanguage.googleapis.com", "api.deepseek.com",
}


def safe_base_url(value):
    """Only accept trusted provider endpoints or loopback model servers."""
    if not value:
        return None
    parsed = urlparse(str(value))
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in ("http", "https") or not host:
        return None
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        return None
    if host in LOOPBACK_HOSTS or host.endswith(".local"):
        return str(value).rstrip("/")
    allowed = set(ALLOWED_LLM_HOSTS)
    try:
        astra_host = (urlparse(config.astra_url()).hostname or "").lower()
        if astra_host:
            allowed.add(astra_host)
    except ValueError:
        pass
    if parsed.scheme == "https" and host in allowed:
        return str(value).rstrip("/")
    return None


def load_agents():
    agents = {}
    if not AGENTS_DIR.is_dir():
        return agents
    for path in sorted(AGENTS_DIR.glob("*.json")):
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, dict):
                agents[path.stem] = data
        except (OSError, ValueError):
            continue
    return agents


def run_tool(name, args=None):
    if not name or not isinstance(name, str) or not name.replace("-", "").replace("_", "").isalnum():
        return {"error": "invalid tool name"}
    script = TOOLS_DIR / (name + ".py")
    if not script.is_file():
        return {"error": "unknown tool: %s" % name}
    try:
        proc = subprocess.run(
            [sys.executable, str(script)],
            input=json.dumps(args or {}),
            capture_output=True,
            text=True,
            timeout=TOOL_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return {"error": "tool timed out"}
    except OSError as exc:
        return {"error": "tool failed to start: %s" % exc}
    if proc.returncode != 0:
        detail = (proc.stderr or "tool exited with %d" % proc.returncode).strip()[:500]
        return {"error": config.redact(detail)}
    try:
        return json.loads(proc.stdout or "{}")
    except ValueError:
        return {"error": "tool returned non-JSON", "stdout": config.redact((proc.stdout or "")[:500])}


def _openai_response(model, text, mode, provider):
    return {
        "id": "chatcmpl-" + uuid.uuid4().hex[:24],
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [{
            "index": 0,
            "message": {"role": "assistant", "content": text},
            "finish_reason": "stop",
        }],
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
        "voidai": {
            "persona": "VOIDAI Astra",
            "mode": mode,
            "provider": provider,
        },
    }


def _chat_messages(body):
    messages = body.get("messages")
    if messages is None:
        message = body.get("message") or body.get("prompt")
        if isinstance(message, str) and message.strip():
            messages = [{"role": "user", "content": message}]
    if not isinstance(messages, list) or not messages:
        raise ValueError("messages is required")
    cleaned = []
    for item in messages:
        if not isinstance(item, dict):
            raise ValueError("each message must be an object")
        role = item.get("role")
        if role not in ("system", "user", "assistant"):
            raise ValueError("invalid role: %r" % (role,))
        content = item.get("content")
        if content is None:
            continue
        if isinstance(content, list):
            content = " ".join(
                str(part.get("text", "")) for part in content if isinstance(part, dict)
            )
        if str(content).strip():
            cleaned.append({"role": role, "content": str(content)})
    if not cleaned:
        raise ValueError("messages contained no content")
    return cleaned


def _models_payload():
    ids = ["voidai-astra", "voidai-gpt", config.astra_model(), config.model()]
    seen = set()
    data = []
    for model in ids:
        if model and model not in seen:
            seen.add(model)
            data.append({"id": model, "object": "model", "owned_by": "voidai"})
    return {"object": "list", "data": data}


def _safe_child(base, relative):
    try:
        target = (base / relative).resolve()
        base_resolved = base.resolve()
    except OSError:
        return None
    if target == base_resolved or base_resolved in target.parents:
        return target
    return None


class VoidAIHandler(BaseHTTPRequestHandler):
    server_version = "VOIDAI/0.2"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        try:
            message = fmt % args
        except Exception:
            message = fmt
        stamp = datetime.now(timezone.utc).strftime("%H:%M:%S")
        sys.stderr.write("[%s] %s\n" % (stamp, config.redact(message)))

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-API-KEY, X-OPENROUTER-KEY, X-VOID-KEY, X-VOIDAI-USER, X-VOIDAI-TOKEN")

    def _send(self, code, payload, content_type="application/json"):
        if isinstance(payload, (dict, list)):
            body = json.dumps(payload).encode("utf-8")
        elif isinstance(payload, bytes):
            body = payload
        else:
            body = str(payload).encode("utf-8")
        self.send_response(code)
        if code >= 400:
            self.close_connection = True
        self._cors()
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _read_json(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise ValueError("invalid Content-Length")
        if length <= 0:
            raise ValueError("empty body")
        if length > MAX_BODY:
            raise ValueError("body too large")
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            raise ValueError("invalid json")
        if not isinstance(data, dict):
            raise ValueError("body must be a JSON object")
        return data

    def _api_key(self):
        auth = self.headers.get("Authorization") or ""
        if auth.lower().startswith("bearer "):
            token = auth[7:].strip()
            server_token = config.server_token()
            if server_token and hmac.compare_digest(token.encode("utf-8"), server_token.encode("utf-8")):
                return config.api_key()
            if token:
                return token
        for name in ("X-API-KEY", "X-OPENROUTER-KEY", "X-VOID-KEY"):
            value = self.headers.get(name)
            if value:
                return value.strip()
        return config.api_key()

    def _user(self, body=None):
        header = self.headers.get("X-VOIDAI-USER")
        if header:
            return config.sanitize_user(header)
        if isinstance(body, dict):
            value = body.get("user_id") or body.get("session_id")
            if value:
                return config.sanitize_user(value)
        return config.default_user()

    def _client(self, body=None, model=None):
        key = self._api_key()
        base = safe_base_url((body or {}).get("base_url"))
        model = model or (body or {}).get("model_name") or (body or {}).get("model")
        if model is not None and not isinstance(model, str):
            model = None
        return LLMClient(api_key=key, base_url=base, model=model)

    def _authorized(self):
        token = config.server_token()
        if not token:
            return True
        auth = self.headers.get("Authorization") or ""
        if auth.lower().startswith("bearer ") and hmac.compare_digest(auth[7:].strip().encode("utf-8"), token.encode("utf-8")):
            return True
        return hmac.compare_digest((self.headers.get("X-VOIDAI-TOKEN") or "").strip().encode("utf-8"), token.encode("utf-8"))

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path != "/health" and not self._authorized():
            return self._send(401, {"error": "unauthorized"})
        if parsed.path == "/health":
            try:
                client = self._client()
            except (LLMError, ValueError) as exc:
                return self._send(500, {"status": "error", "error": config.redact(str(exc))})
            return self._send(200, {
                "status": "ok",
                "persona": phb.PERSONA,
                "llm": client.describe(),
                "modes": sorted(phb.MODES),
            })
        if parsed.path == "/v1/models":
            return self._send(200, _models_payload())
        if parsed.path in ("/scan", "/api/scan"):
            query = parse_qs(parsed.query)
            topic = (query.get("topic") or query.get("q") or [""])[0]
            uid = self._user()
            return self._send(200, {
                "ok": True,
                "scan": knowledge_scan.scan(uid),
                "context": knowledge_scan.context(topic, user=uid) if topic else "",
            })
        if parsed.path in ("/packs", "/api/packs"):
            query = parse_qs(parsed.query)
            text = (query.get("q") or query.get("query") or [""])[0].strip()
            if text.lower() == "audit":
                return self._send(200, knowledge_packs.audit())
            if not text:
                return self._send(200, knowledge_packs.coverage())
            try:
                raw_limit = (query.get("limit") or ["6"])[0] or "6"
                try:
                    limit = max(1, min(20, int(raw_limit)))
                except ValueError:
                    limit = 6
                return self._send(200, knowledge_packs.search(
                    text,
                    limit=limit,
                    pack=(query.get("pack") or [""])[0] or None,
                ))
            except knowledge_packs.KnowledgePackError as exc:
                return self._send(400, {"ok": False, "error": config.redact(str(exc))})
        if parsed.path in ("/papers", "/api/papers"):
            query = parse_qs(parsed.query)
            text = (query.get("q") or query.get("query") or [""])[0].strip()
            source = (query.get("source") or ["openalex"])[0]
            try:
                raw_limit = (query.get("limit") or ["5"])[0] or "5"
                try:
                    limit = max(1, min(10, int(raw_limit)))
                except ValueError:
                    limit = 5
                return self._send(200, scholarship.search_papers(text, limit=limit, source=source))
            except scholarship.ScholarshipError as exc:
                return self._send(400, {"ok": False, "error": config.redact(str(exc))})
        if parsed.path in ("/doi", "/api/doi"):
            query = parse_qs(parsed.query)
            value = (query.get("doi") or query.get("q") or [""])[0].strip()
            try:
                raw_timeout = (query.get("timeout") or [str(live.DEFAULT_TIMEOUT)])[0]
                return self._send(200, doi.verify(value, timeout=int(raw_timeout)))
            except (doi.DoiError, ValueError) as exc:
                return self._send(400, {"ok": False, "error": config.redact(str(exc))})
        if parsed.path in ("/live", "/api/live"):
            query = parse_qs(parsed.query)
            text = (query.get("q") or query.get("query") or [""])[0].strip()
            try:
                raw_limit = (query.get("limit") or [str(live.DEFAULT_LIMIT)])[0]
                raw_timeout = (query.get("timeout") or [str(live.DEFAULT_TIMEOUT)])[0]
                flags = ("1", "true", "yes", "on")
                return self._send(200, live.search(
                    text,
                    limit=int(raw_limit),
                    providers=(query.get("providers") or [None])[0],
                    timeout=int(raw_timeout),
                    verify=(query.get("verify") or ["0"])[0].lower() in flags,
                    sort="recent" if (query.get("recent") or ["0"])[0].lower() in flags else "relevance",
                ))
            except (live.LiveError, ValueError) as exc:
                return self._send(400, {"ok": False, "error": config.redact(str(exc))})
        if parsed.path in ("/research", "/api/research"):
            query = parse_qs(parsed.query)
            text = (query.get("q") or query.get("query") or [""])[0].strip()
            try:
                raw_limit = (query.get("limit") or ["5"])[0]
                raw_per_entry = (query.get("per_entry") or ["2"])[0]
                raw_timeout = (query.get("timeout") or [str(live.DEFAULT_TIMEOUT)])[0]
                flags = ("1", "true", "yes", "on")
                mode = (query.get("mode") or [None])[0]
                if (query.get("live") or ["0"])[0].lower() in flags:
                    return self._send(200, research_router.live_route(
                        text,
                        limit=max(1, min(10, int(raw_limit))),
                        per_entry=max(1, min(5, int(raw_per_entry))),
                        providers=(query.get("providers") or [None])[0],
                        timeout=int(raw_timeout),
                        verify=(query.get("verify") or ["0"])[0].lower() in flags,
                        mode=mode,
                    ))
                return self._send(200, research_router.route(
                    text, limit=max(1, min(10, int(raw_limit))), mode=mode,
                ))
            except (ValueError, RuntimeError) as exc:
                return self._send(400, {"ok": False, "error": config.redact(str(exc))})
        if parsed.path in ("/patents", "/api/patents"):
            query = parse_qs(parsed.query)
            text = (query.get("q") or query.get("query") or [""])[0].strip()
            try:
                raw_limit = (query.get("limit") or ["5"])[0] or "5"
                try:
                    limit = max(1, min(10, int(raw_limit)))
                except ValueError:
                    limit = 5
                return self._send(200, scholarship.search_patents(text, limit=limit))
            except scholarship.ScholarshipError as exc:
                return self._send(400, {"ok": False, "error": config.redact(str(exc))})
        if parsed.path in ("/science", "/api/science"):
            query = parse_qs(parsed.query)
            text = (query.get("q") or query.get("query") or [""])[0].strip()
            try:
                return self._send(200, scholarship.search_science(text))
            except scholarship.ScholarshipError as exc:
                return self._send(400, {"ok": False, "error": config.redact(str(exc))})
        if parsed.path in ("/claims", "/api/claims"):
            query = parse_qs(parsed.query)
            text = (query.get("q") or query.get("query") or [""])[0].strip()
            try:
                return self._send(200, scholarship.search_pseudoscience(text))
            except scholarship.ScholarshipError as exc:
                return self._send(400, {"ok": False, "error": config.redact(str(exc))})
        if parsed.path in ("/scan/notes", "/api/scan/notes"):
            query = parse_qs(parsed.query)
            uid = self._user()
            return self._send(200, scan_notes.list_notes(
                query=(query.get("query") or query.get("q") or [""])[0],
                category=(query.get("category") or [""])[0],
                limit=int((query.get("limit") or ["50"])[0] or 50),
                user=uid,
            ))
        if parsed.path == "/api/astra/status":
            try:
                client = VoidAIClient.from_astra()
                health = client.astra.status()
            except (VoidAIError, ValueError) as exc:
                return self._send(502, {"error": config.redact(str(exc))})
            return self._send(200, {
                "ok": True,
                "astra": astra.describe(),
                "protocol": client.protocol,
                "health": health,
            })
        if parsed.path == "/api/agents":
            return self._send(200, {"agents": load_agents()})
        if parsed.path == "/api/memory":
            query = parse_qs(parsed.query)
            uid = config.sanitize_user((query.get("user") or query.get("agent_id") or [None])[0])
            return self._send(200, {
                "user": uid,
                "memory": memory_summary(uid),
                "phb": phb.load_state(uid),
            })
        if parsed.path == "/api/history":
            query = parse_qs(parsed.query)
            uid = config.sanitize_user((query.get("user") or query.get("session_id") or [None])[0])
            messages = []
            try:
                with open(config.history_path(uid), "r", encoding="utf-8") as handle:
                    loaded = json.load(handle)
                if isinstance(loaded, list):
                    messages = [
                        {"role": item["role"], "content": str(item["content"])}
                        for item in loaded
                        if isinstance(item, dict)
                        and item.get("role") in ("user", "assistant")
                        and item.get("content")
                    ][-2 * chat.MAX_HISTORY:]
            except (OSError, ValueError):
                messages = []
            return self._send(200, {"user": uid, "history": messages})
        if parsed.path.startswith("/web/"):
            if not WEB_DIR.is_dir():
                return self._send(404, {"error": "web directory not configured"})
            target = _safe_child(WEB_DIR, parsed.path[len("/web/"):])
            if not target or not target.is_file():
                return self._send(404, {"error": "not found"})
            content_type = "text/html; charset=utf-8" if target.suffix in (".html", ".htm") else "text/plain; charset=utf-8"
            return self._send(200, target.read_bytes(), content_type)
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        parsed = urlparse(self.path)
        if not self._authorized():
            return self._send(401, {"error": "unauthorized"})
        try:
            body = self._read_json()
        except ValueError as exc:
            return self._send(400, {"error": str(exc)})

        if parsed.path == "/api/chat":
            return self._chat(body)
        if parsed.path == "/v1/chat/completions":
            return self._openai_chat(body)
        if parsed.path == "/api/astra/chat":
            return self._astra_chat(body)
        if parsed.path in ("/scan/notes", "/api/scan/notes"):
            uid = self._user(body)
            action = str(body.get("action") or "list").strip().lower()
            try:
                if action == "add":
                    return self._send(200, scan_notes.add(
                        body.get("title") or "", body.get("body") or "",
                        category=body.get("category") or "other",
                        place=body.get("place") or "",
                        source=body.get("source") or "",
                        tags=body.get("tags") or (),
                        user=uid,
                    ))
                if action == "remove":
                    result = scan_notes.remove(body.get("id") or body.get("note_id") or "", user=uid)
                    return self._send(200 if result["ok"] else 404, result)
                if action == "audit":
                    return self._send(200, scan_notes.audit(user=uid))
                return self._send(200, scan_notes.list_notes(
                    query=body.get("query") or "",
                    category=body.get("category") or "",
                    limit=int(body.get("limit") or 50),
                    user=uid,
                ))
            except (scan_notes.ScanNoteError, TypeError, ValueError) as exc:
                return self._send(400, {"error": config.redact(str(exc))})
        if parsed.path == "/api/tool":
            name = body.get("tool_name") or body.get("tool")
            return self._send(200, {"tool": name, "result": run_tool(name, body.get("args") or body.get("input"))})
        return self._send(404, {"error": "not found"})

    def _openai_chat(self, body):
        if body.get("stream"):
            return self._send(400, {"error": "streaming is not supported"})
        try:
            messages = _chat_messages(body)
            mode = phb.normalize_mode(body.get("mode") or "fast")
            max_tokens = max(1, min(8192, int(body.get("max_tokens") or body.get("max_completion_tokens") or 1024)))
            temperature = max(0.0, min(2.0, float(body.get("temperature", 0.6))))
        except (TypeError, ValueError) as exc:
            return self._send(400, {"error": str(exc)})
        model = body.get("model") or config.model()
        if not isinstance(model, str):
            return self._send(400, {"error": "model must be a string"})
        base_value = body.get("base_url")
        base = safe_base_url(base_value) if base_value else None
        if base_value and not base:
            return self._send(400, {"error": "base_url not allowed"})
        try:
            if astra.is_astra_model(model) and not base:
                client = VoidAIClient.from_astra()
                result = client.astra.chat(
                    messages, mode=mode, user_id=self._user(body),
                    max_tokens=max_tokens, temperature=temperature,
                )
                text = result.text
                model = result.model or model
                provider = "voidai-astra-worker" if client.protocol == "worker" else "huggingface-openai"
            else:
                client = self._client(body, model=model)
                prepared = messages
                if astra.is_astra_model(model) and not any(
                    item.get("role") == "system" for item in messages
                ):
                    prepared = [{"role": "system", "content": astra.system_prompt(mode)}] + messages
                text = client.chat(prepared, max_tokens=max_tokens, temperature=temperature)
                provider = "openai-compatible"
        except (VoidAIError, LLMError) as exc:
            return self._send(502, {"error": config.redact(str(exc))})
        except ValueError as exc:
            return self._send(400, {"error": config.redact(str(exc))})
        return self._send(200, _openai_response(model, text, mode, provider))

    def _astra_chat(self, body):
        try:
            messages = _chat_messages(body)
            mode = phb.normalize_mode(body.get("mode") or "companion")
        except ValueError as exc:
            return self._send(400, {"error": str(exc)})
        try:
            result = VoidAIClient.from_astra().astra.chat(
                messages, mode=mode, user_id=self._user(body),
            )
        except (VoidAIError, ValueError) as exc:
            return self._send(502, {"error": config.redact(str(exc))})
        return self._send(200, {
            "response": config.redact(result.text),
            "mode": result.mode or mode,
            "model": result.model,
            "sources": config.redact_data(result.sources),
        })

    def _chat(self, body):
        message = body.get("message") or body.get("prompt")
        if not isinstance(message, str) or not message.strip():
            return self._send(400, {"error": "message is required"})
        uid = self._user(body)
        session = config.sanitize_user(body.get("session_id") or uid)
        try:
            mode = phb.normalize_mode(body.get("mode") or "fast")
        except ValueError as exc:
            return self._send(400, {"error": str(exc)})
        history = body.get("history")
        if history is not None and not isinstance(history, list):
            return self._send(400, {"error": "history must be a list"})

        if body.get("base_url") and not safe_base_url(body.get("base_url")):
            return self._send(400, {"error": "base_url not allowed"})

        try:
            client = self._client(body)
        except (LLMError, ValueError) as exc:
            return self._send(400, {"error": config.redact(str(exc))})
        agent_id = body.get("agent_id")
        if agent_id is not None and not isinstance(agent_id, str):
            return self._send(400, {"error": "agent_id must be a string"})
        try:
            if agent_id:
                agent = load_agents().get(agent_id)
                if not agent:
                    return self._send(404, {"error": "unknown agent: %s" % agent_id})
                messages = [{"role": "system", "content": agent.get("system_prompt", "")}]
                for item in (history or [])[-chat.MAX_HISTORY:]:
                    if isinstance(item, dict) and item.get("role") in ("user", "assistant") and item.get("content"):
                        messages.append({"role": item["role"], "content": str(item["content"])})
                messages.append({"role": "user", "content": message})
                reply = client.chat(messages, max_tokens=4096, temperature=0.6)
            else:
                reply = chat.answer(
                    session_id=session,
                    user_text=message,
                    user_id=uid,
                    history=history,
                    mode=mode,
                    client=client,
                )
        except ValueError as exc:
            return self._send(400, {"error": config.redact(str(exc))})
        except LLMError as exc:
            return self._send(502, {"error": config.redact(str(exc))})
        except Exception as exc:  # keep the server alive, do not leak internals
            self.log_message("chat failed: %s", config.redact(str(exc)))
            return self._send(500, {"error": "internal error"})
        payload = {
            "response": reply,
            "user_id": uid,
            "session_id": session,
            "mode": mode,
            "model": client.model,
        }
        if isinstance(history, list):
            payload["history"] = history[-2 * chat.MAX_HISTORY:]
        return self._send(200, payload)


def create_server(host=None, port=None):
    host = host or os.environ.get("VOIDAI_HOST", "127.0.0.1")
    if host not in ("127.0.0.1", "localhost", "::1") and not config.server_token():
        raise RuntimeError("VOIDAI_SERVER_TOKEN is required when binding beyond loopback")
    port = int(port if port is not None else os.environ.get("VOIDAI_PORT", "3000"))
    server = ThreadingHTTPServer((host, port), VoidAIHandler)
    server.daemon_threads = True
    return server


def main():
    server = create_server()
    host, port = server.server_address[:2]
    print("VOIDAI server on http://%s:%s (persona=%s)" % (host, port, phb.PERSONA))
    print("Agents: %s" % (", ".join(sorted(load_agents())) or "none"))
    print("User home: %s" % config.home())
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nshutting down")
    finally:
        server.server_close()
    return 0


run = main

if __name__ == "__main__":
    raise SystemExit(main())
