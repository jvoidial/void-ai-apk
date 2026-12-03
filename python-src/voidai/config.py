"""Portable configuration for VOIDAI.

Everything resolves from environment variables with sensible defaults, so the
same code runs on a laptop, a server, or Termux. No files are created at import
time.
"""

import getpass
import hashlib
import json
import os
import re
from pathlib import Path

APP_NAME = "voidai"
DEFAULT_MODEL = "gpt-4o-mini"
DEFAULT_BASE_URL = "https://api.openai.com/v1"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

_SAFE_USER = re.compile(r"[^A-Za-z0-9._-]+")
_SAFE_KIND = re.compile(r"[^a-z0-9_-]+")


def _env(*names, default=None):
    for name in names:
        value = os.environ.get(name)
        if value:
            return value
    return default


_SECRET_ENV_NAMES = (
    "OPENAI_API_KEY", "VOIDAI_GPT_KEY", "OPENROUTER_API_KEY", "GROQ_API_KEY",
    "XAI_API_KEY", "GROK_API_KEY", "VOIDAI_GROK_KEY",
    "GEMINI_API_KEY", "TAVILY_API_KEY", "PROTEIN_DESIGN_KEY",
    "SUPABASE_SERVICE_ROLE_KEY", "SUPABASE_ANON_KEY",
    "VOIDAI_SERVER_TOKEN", "VOIDAI_BACKEND_TOKEN", "VOIDAI_TOKEN",
    "VOIDAI_API_KEY", "VOIDAI_WORKER_KEY", "VOIDAI_SUPABASE_TOKEN",
)


def config_path() -> Path:
    """Return the user-level CLI/SDK config path without creating it."""
    raw = os.environ.get("VOIDAI_CONFIG")
    if raw:
        return Path(raw).expanduser()
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg).expanduser() if xdg else (Path.home() / ".config")
    return base / APP_NAME / "config.json"


def load_config() -> dict:
    """Read the user-level config. Missing or invalid files are ignored."""
    try:
        with open(config_path(), "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_config(data: dict) -> Path:
    """Write the user config atomically with owner-only permissions."""
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
        handle.write("\n")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    tmp.replace(path)
    return path


def config_value(name, *env_names, default=""):
    """Resolve a config key from the environment, then the user config."""
    value = _env(*env_names)
    if value:
        return value
    value = load_config().get(name)
    return str(value) if value else default


def worker_url() -> str:
    return config_value("worker_url", "VOIDAI_WORKER_URL")


def worker_key() -> str:
    return config_value("gate_key", "VOIDAI_WORKER_KEY")


def supabase_token() -> str:
    return config_value("supabase_token", "VOIDAI_SUPABASE_TOKEN")


def redact(value) -> str:
    """Remove credential-shaped text before it reaches logs or clients."""
    text = "" if value is None else str(value)
    for name in _SECRET_ENV_NAMES:
        secret = os.environ.get(name)
        if secret and len(secret) >= 8:
            text = text.replace(secret, "[redacted]")
    for key in ("gate_key", "supabase_token", "grok_key"):
        secret = load_config().get(key)
        if isinstance(secret, str) and len(secret) >= 8:
            text = text.replace(secret, "[redacted]")
    text = re.sub(r"([?&](?:key|api_key|apikey|token|access_token)=)[^&\s]+",
                  r"\1[redacted]", text, flags=re.IGNORECASE)
    text = re.sub(r"(Bearer\s+)[A-Za-z0-9._~+\/-]{8,}",
                  r"\1[redacted]", text, flags=re.IGNORECASE)
    text = re.sub(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b",
                  "[redacted-jwt]", text)
    return text


def home() -> Path:
    """Return the writable VOIDAI data directory (created on demand)."""
    raw = os.environ.get("VOIDAI_HOME")
    if raw:
        path = Path(raw).expanduser()
    else:
        xdg = os.environ.get("XDG_DATA_HOME")
        path = (Path(xdg).expanduser() / APP_NAME) if xdg else (Path.home() / ".local" / "share" / APP_NAME)
    path.mkdir(parents=True, exist_ok=True)
    return path


def sanitize_user(value=None) -> str:
    """Turn any user identifier into a filesystem-safe, stable directory name."""
    raw = (value or "").strip()
    if not raw:
        raw = os.environ.get("VOIDAI_USER", "").strip() or getpass.getuser() or "anonymous"
    cleaned = _SAFE_USER.sub("-", raw).strip("-._")[:64]
    if cleaned:
        return cleaned
    return "user-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:8]


def default_user() -> str:
    raw = os.environ.get("VOIDAI_USER") or config_value("user", default="")
    return sanitize_user(raw)


def default_mode() -> str:
    return config_value("mode", "VOIDAI_MODE", default="fast")


def safe_kind(value: str) -> str:
    kind = _SAFE_KIND.sub("-", (value or "").strip().lower()).strip("-")
    return kind or "general"


def user_dir(user=None) -> Path:
    path = home() / "users" / sanitize_user(user)
    path.mkdir(parents=True, exist_ok=True)
    return path


def memory_dir(user=None) -> Path:
    path = user_dir(user) / "memory"
    path.mkdir(parents=True, exist_ok=True)
    return path


def history_path(user=None) -> Path:
    return user_dir(user) / "history.json"


def state_path(user=None) -> Path:
    return user_dir(user) / "phb_state.json"


def api_key() -> str:
    return _env(
        "OPENAI_API_KEY",
        "VOIDAI_GPT_KEY",
        "VOIDAI_API_KEY",
        "OPENROUTER_API_KEY",
        default="",
    )


def base_url() -> str:
    explicit = _env("OPENAI_BASE_URL", "VOIDAI_BASE_URL")
    if explicit:
        return explicit.rstrip("/")
    if os.environ.get("OPENROUTER_API_KEY") and not os.environ.get("OPENAI_API_KEY"):
        return OPENROUTER_BASE_URL
    return DEFAULT_BASE_URL


def model() -> str:
    return config_value("model", "OPENAI_MODEL", "VOIDAI_MODEL", default=DEFAULT_MODEL)


def grok_key() -> str:
    return _env("XAI_API_KEY", "GROK_API_KEY", "VOIDAI_GROK_KEY", default="") or config_value("grok_key", default="")


def grok_base_url() -> str:
    return config_value("grok_base_url", "XAI_BASE_URL", "VOIDAI_GROK_BASE_URL",
                        default="https://api.x.ai/v1")


def grok_model() -> str:
    return config_value("grok_model", "XAI_MODEL", "VOIDAI_GROK_MODEL", default="grok-4")


def server_token() -> str:
    return _env("VOIDAI_SERVER_TOKEN", default="")


def backend_token() -> str:
    return _env("VOIDAI_BACKEND_TOKEN", default="")
