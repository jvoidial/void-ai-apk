"""Desktop-specific settings stored beside the existing VOIDAI config."""

from voidai import config

from .hotkey import DEFAULT_HOTKEY


DEFAULTS = {
    "hotkey": DEFAULT_HOTKEY,
    "mode": "fast",
    "bot_mode": "research",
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


def save_connection(worker_url=None, gate_key=None, supabase_token=None, model=None,
                    grok_key=None, grok_model=None, grok_base_url=None):
    """Update connection fields. ``None`` keeps the current value; ``""`` clears."""
    data = config.load_config()
    for key, value in (
        ("worker_url", worker_url),
        ("gate_key", gate_key),
        ("supabase_token", supabase_token),
        ("model", model),
        ("grok_key", grok_key),
        ("grok_model", grok_model),
        ("grok_base_url", grok_base_url),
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
        "worker_url": config.worker_url(),
        "gate_key": config.worker_key(),
        "supabase_token": config.supabase_token(),
        "model": config.model(),
        "grok_key": config.grok_key(),
        "grok_model": config.grok_model(),
        "grok_base_url": config.grok_base_url(),
    }


def status():
    values = connection()
    return {
        "worker_url": config.redact(values["worker_url"] or ""),
        "gate_key_set": bool(values["gate_key"]),
        "supabase_token_set": bool(values["supabase_token"]),
        "model": values["model"],
        "grok_key_set": bool(values["grok_key"]),
        "grok_model": values["grok_model"],
    }
