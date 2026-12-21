"""Desktop-specific settings stored beside the existing VOIDAI config."""

from voidai import config

from .hotkey import DEFAULT_HOTKEY


DEFAULT_WORKER_URL = "https://void-ai-proxy.jacoboliverrevellangel.workers.dev"

DEFAULTS = {
    "hotkey": DEFAULT_HOTKEY,
    "mode": "fast",
    "bot_mode": "fast",
    "always_on_top": True,
    "width": 540,
    "height": 660,
}


def _desktop_block(data):
    block = data.get("desktop") if isinstance(data, dict) else None
    return dict(block) if isinstance(block, dict) else {}


def load():
    data = config.load_config()
    merged = dict(DEFAULTS)
    merged.update(_desktop_block(data))
    return merged


def save(values):
    data = config.load_config()
    block = _desktop_block(data)
    block.update(values)
    data["desktop"] = block
    config.save_config(data)
    return load()


def save_connection(worker_url=None, gate_key=None, supabase_token=None, model=None):
    """Update connection fields. ``None`` keeps the current value; ``""`` clears."""
    data = config.load_config()
    for key, value in (
        ("worker_url", worker_url),
        ("gate_key", gate_key),
        ("supabase_token", supabase_token),
        ("model", model),
    ):
        if value is None:
            continue
        if value == "":
            data.pop(key, None)
        else:
            data[key] = value
    config.save_config(data)
    return connection()


def connection():
    return {
        "worker_url": config.worker_url() or DEFAULT_WORKER_URL,
        "gate_key": config.worker_key(),
        "supabase_token": config.supabase_token(),
        "model": config.model(),
    }


def session():
    return config.session()


def save_session(values):
    return config.save_supabase_session(
        access_token=values.get("access_token") or "",
        refresh_token=values.get("refresh_token") or "",
        expires_at=values.get("expires_at") or 0,
        account=values.get("account") or "",
    )


def clear_session():
    config.clear_supabase_session()


def status():
    values = connection()
    account = config.session()
    return {
        "worker_url": config.redact(values["worker_url"] or ""),
        "gate_key_set": bool(values["gate_key"]),
        "supabase_token_set": bool(values["supabase_token"]),
        "signed_in": bool(account["access_token"]),
        "account": account["account"],
        "model": values["model"],
    }
