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
import urllib.parse
from pathlib import Path

APP_NAME = "voidai"
DEFAULT_MODEL = "gpt-4o-mini"
DEFAULT_BASE_URL = "https://api.openai.com/v1"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OPENROUTER_EU_BASE_URL = "https://eu.openrouter.ai/api/v1"
OPENROUTER_US_BASE_URL = "https://us.openrouter.ai/api/v1"
OPENROUTER_HOSTS = ("openrouter.ai", "eu.openrouter.ai", "us.openrouter.ai")
DEFAULT_ASTRA_URL = "https://voidai-gpt.jacoboliverrevellangel.workers.dev"
DEFAULT_ASTRA_MODEL = "voidai-gpt"
# Public Supabase project settings. The publishable key is a client key, not a
# service credential; the service-role key stays in the Worker.
DEFAULT_SUPABASE_URL = "https://wtyksmoqeehmbcqwedkc.supabase.co"
DEFAULT_SUPABASE_ANON_KEY = "sb_publishable_xlfATZ6QU2ATxhWrdkfKpQ_l3a0gF4P"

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
    "GEMINI_API_KEY", "TAVILY_API_KEY", "PROTEIN_DESIGN_KEY",
    "SUPABASE_SERVICE_ROLE_KEY", "SUPABASE_ANON_KEY",
    "VOIDAI_SERVER_TOKEN", "VOIDAI_BACKEND_TOKEN", "VOIDAI_TOKEN",
    "VOIDAI_API_KEY", "VOIDAI_WORKER_KEY", "VOIDAI_SUPABASE_TOKEN",
    "VOIDAI_KEY", "VOIDAI_ASTRA_KEY", "ASTRA_KEY",
    "VOIDAI_STT_TOKEN", "PHB_API_TOKEN", "GITHUB_TOKEN", "CF_SOURCE_TOKEN",
    "CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID", "HF_TOKEN",
    "REPLICATE_API_TOKEN", "DEEPSEEK_API_KEY", "MISTRAL_API_KEY",
    "ANTHROPIC_API_KEY", "SERPER_API_KEY",
    "OPENHANDS_CLOUD_API_KEY", "OPENHANDS_API_KEY",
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
    if path.parent.name == APP_NAME:
        try:
            os.chmod(path.parent, 0o700)
        except OSError:
            pass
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


def supabase_refresh_token() -> str:
    return config_value("supabase_refresh_token", "VOIDAI_SUPABASE_REFRESH_TOKEN")


def supabase_expires_at() -> int:
    raw = config_value("supabase_expires_at", "VOIDAI_SUPABASE_EXPIRES_AT")
    try:
        return int(raw)
    except (TypeError, ValueError):
        return 0


def supabase_account() -> str:
    return config_value("supabase_account", "VOIDAI_SUPABASE_ACCOUNT")


def supabase_url() -> str:
    return config_value(
        "supabase_url", "SUPABASE_URL", "VOIDAI_SUPABASE_URL",
        default=DEFAULT_SUPABASE_URL,
    ).rstrip("/")


def supabase_anon_key() -> str:
    return config_value(
        "supabase_anon_key", "SUPABASE_ANON_KEY", "VOIDAI_SUPABASE_ANON_KEY",
        default=DEFAULT_SUPABASE_ANON_KEY,
    )


def save_supabase_session(access_token="", refresh_token="", expires_at=0, account=""):
    """Persist a signed-in Supabase session in the 0600 user config."""
    data = load_config()
    data["supabase_token"] = access_token or ""
    data["supabase_refresh_token"] = refresh_token or ""
    data["supabase_expires_at"] = int(expires_at or 0)
    data["supabase_account"] = account or ""
    save_config(data)
    return session()


def clear_supabase_session():
    data = load_config()
    for key in ("supabase_token", "supabase_refresh_token", "supabase_expires_at", "supabase_account"):
        data.pop(key, None)
    save_config(data)


def session() -> dict:
    return {
        "access_token": supabase_token(),
        "refresh_token": supabase_refresh_token(),
        "expires_at": supabase_expires_at(),
        "account": supabase_account(),
    }


def astra_url() -> str:
    """Resolve the Astra Worker URL, falling back to the live deployment."""
    explicit = config_value("astra_url", "VOIDAI_ASTRA_URL", "ASTRA_URL", default="")
    return (explicit or worker_url() or DEFAULT_ASTRA_URL).rstrip("/")


def _is_huggingface_url(url: str) -> bool:
    host = str(url or "").split("://", 1)[-1].split("/", 1)[0].lower()
    return "huggingface" in host or host.endswith(".hf.space")


def astra_key() -> str:
    value = config_value("astra_key", "VOIDAI_ASTRA_KEY", "ASTRA_KEY", default="")
    if value:
        return value
    if _is_huggingface_url(astra_url()):
        return os.environ.get("HF_TOKEN", "")
    return ""


def astra_model() -> str:
    explicit = config_value(
        "astra_model", "VOIDAI_ASTRA_MODEL", "ASTRA_MODEL", default="",
    )
    if explicit:
        return explicit
    if _is_huggingface_url(astra_url()):
        return "voidai-astra"
    return DEFAULT_ASTRA_MODEL


def redact_data(value):
    """Recursively redact strings in JSON-like values."""
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, list):
        return [redact_data(item) for item in value]
    if isinstance(value, tuple):
        return tuple(redact_data(item) for item in value)
    if isinstance(value, dict):
        return {key: redact_data(item) for key, item in value.items()}
    return value


def is_secret_key(name) -> bool:
    """Return True for config keys that must never be printed."""
    lower = str(name or "").lower()
    return lower.endswith("_key") or "token" in lower or "secret" in lower or lower in (
        "password", "passwd",
    )


def redact(value) -> str:
    """Remove credential-shaped text before it reaches logs or clients."""
    text = "" if value is None else str(value)
    for name in _SECRET_ENV_NAMES:
        secret = os.environ.get(name)
        if secret and len(secret) >= 8:
            text = text.replace(secret, "[redacted]")
    for key, secret in load_config().items():
        if is_secret_key(key) and isinstance(secret, str) and len(secret) >= 8:
            text = text.replace(secret, "[redacted]")
    text = re.sub(r"(https?://)[^/\s:@]+:[^/\s@]+@", r"\1[redacted]@", text,
                  flags=re.IGNORECASE)
    text = re.sub(
        r"([?&](?:key|api[_-]?key|apikey|token|access[_-]?token|secret|password|auth)=)[^&\s]+",
        r"\1[redacted]", text, flags=re.IGNORECASE,
    )
    text = re.sub(r"(Bearer\s+)[A-Za-z0-9._~+\/-]{8,}",
                  r"\1[redacted]", text, flags=re.IGNORECASE)
    text = re.sub(r"(Basic\s+)[A-Za-z0-9+/=]{8,}",
                  r"\1[redacted]", text, flags=re.IGNORECASE)
    text = re.sub(r"((?:X-VOID-KEY|X-API-Key|API-Key|X-Auth-Token)\s*:\s*)\S+",
                  r"\1[redacted]", text, flags=re.IGNORECASE)
    text = re.sub(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b",
                  "[redacted-jwt]", text)
    text = re.sub(r"\b(?:sk|rk|pk)-[A-Za-z0-9_-]{16,}\b", "[redacted-key]", text)
    text = re.sub(r"\b(?:gsk|hf|r8|glpat|xai|pplx|sbp|cf|dop_v1)[_-][A-Za-z0-9_-]{12,}\b",
                  "[redacted-key]", text)
    text = re.sub(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b", "[redacted-token]", text)
    text = re.sub(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b", "[redacted-token]", text)
    text = re.sub(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b", "[redacted-token]", text)
    text = re.sub(r"\bAKIA[0-9A-Z]{16}\b", "[redacted-key]", text)
    text = re.sub(r"\bAIza[0-9A-Za-z_-]{30,}\b", "[redacted-key]", text)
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
    raw = str(value or "").strip()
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
    try:
        os.chmod(path, 0o700)
    except OSError:
        pass
    return path


def memory_dir(user=None) -> Path:
    path = user_dir(user) / "memory"
    path.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(path, 0o700)
    except OSError:
        pass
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


def openrouter_region() -> str:
    """Return the configured OpenRouter residency: global, eu, or us."""
    raw = (os.environ.get("OPENROUTER_REGION") or "global").strip().lower()
    return raw if raw in ("global", "eu", "us") else "global"


def openrouter_base_url() -> str:
    """Resolve the OpenRouter base URL for the configured residency."""
    region = openrouter_region()
    if region == "eu":
        return (os.environ.get("OPENROUTER_EU_BASE_URL") or OPENROUTER_EU_BASE_URL).rstrip("/")
    if region == "us":
        return (os.environ.get("OPENROUTER_US_BASE_URL") or OPENROUTER_US_BASE_URL).rstrip("/")
    return (os.environ.get("OPENROUTER_BASE_URL") or OPENROUTER_BASE_URL).rstrip("/")


def is_openrouter_url(value) -> bool:
    host = (urllib.parse.urlparse(str(value or "")).hostname or "").lower()
    return host in OPENROUTER_HOSTS


def openrouter_provider_policy() -> dict:
    """Return the per-request OpenRouter data policy.

    ZDR and data-collection denial are the defaults. Set
    ``OPENROUTER_DATA_COLLECTION=allow`` or ``OPENROUTER_ZDR=off`` only when the
    workload is known not to contain personal or sensitive data.
    """
    data = (os.environ.get("OPENROUTER_DATA_COLLECTION") or "deny").strip().lower()
    policy = {"data_collection": "allow" if data == "allow" else "deny"}
    zdr = (os.environ.get("OPENROUTER_ZDR") or "on").strip().lower()
    if zdr not in ("off", "false", "0", "no"):
        policy["zdr"] = True
    return policy


def base_url() -> str:
    explicit = _env("OPENAI_BASE_URL", "VOIDAI_BASE_URL")
    if explicit:
        return explicit.rstrip("/")
    if os.environ.get("OPENROUTER_API_KEY") and not os.environ.get("OPENAI_API_KEY"):
        return openrouter_base_url()
    return DEFAULT_BASE_URL


def model() -> str:
    default = "openai/gpt-4o-mini" if is_openrouter_url(base_url()) else DEFAULT_MODEL
    return config_value("model", "OPENAI_MODEL", "VOIDAI_MODEL", "OPENROUTER_MODEL", default=default)


def server_token() -> str:
    return _env("VOIDAI_SERVER_TOKEN", default="")


def backend_token() -> str:
    return _env("VOIDAI_BACKEND_TOKEN", default="")
