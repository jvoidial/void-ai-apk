"""Per-user notes for the aggregate scan.

Notes let a user add information about temples, portals, manuscripts, books,
magic traditions, science, mathematics, coding, consciousness, and
superintelligence over time. They are local, bounded, and redacted. They are
not a live database, a verified field report, or a claim that a place is magic.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from typing import Any, Iterable

from . import config

VERSION = "1.0"
MAX_NOTES = 500
MAX_TITLE = 120
MAX_BODY = 1200
MAX_PLACE = 120
MAX_SOURCE = 240
MAX_TAGS = 8
MAX_TAG = 32
MAX_CONTEXT_NOTES = 5

CATEGORIES = (
    "temple", "portal", "manuscript", "book", "magic", "science", "math",
    "coding", "consciousness", "superintelligence", "geometry", "resonance",
    "other",
)

DISCLOSURE = (
    "Local user notes for the aggregate scan. Notes are bounded and redacted, "
    "stored under VOIDAI_HOME/users/<id>/. They are not live search, not a "
    "verified field report, and not evidence of magic, a portal, a secret key, "
    "consciousness, or superintelligence."
)

_SAFE_ID = re.compile(r"[^a-zA-Z0-9._-]+")


class ScanNoteError(ValueError):
    """Raised when a scan note is invalid."""


def _path(user=None):
    return config.user_dir(user) / "scan_notes.json"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _clean(value: Any, limit: int) -> str:
    text = config.redact(str(value or "")).strip()
    return text[:limit]


def _reject_secret(original: Any, field: str) -> None:
    raw = str(original or "").strip()
    if raw and config.redact(raw) != raw:
        raise ScanNoteError("%s contains credential-shaped text; remove secrets before saving" % field)


def _category(value: Any) -> str:
    name = str(value or "other").strip().lower()
    return name if name in CATEGORIES else "other"


def _tags(values: Iterable[Any] | None) -> list[str]:
    tags: list[str] = []
    for value in values or ():
        tag = _clean(value, MAX_TAG).lower()
        if tag and tag not in tags:
            tags.append(tag)
        if len(tags) >= MAX_TAGS:
            break
    return tags


def _normalize_note(item: Any) -> dict[str, Any] | None:
    if not isinstance(item, dict):
        return None
    title = _clean(item.get("title"), MAX_TITLE)
    body = _clean(item.get("body"), MAX_BODY)
    if not title or not body:
        return None
    return {
        "id": _clean(item.get("id"), 80) or _new_id(title, body),
        "title": title,
        "body": body,
        "category": _category(item.get("category")),
        "place": _clean(item.get("place"), MAX_PLACE),
        "source": _clean(item.get("source"), MAX_SOURCE),
        "tags": _tags(item.get("tags")),
        "created_at": _clean(item.get("created_at"), 40) or _now(),
        "updated_at": _clean(item.get("updated_at"), 40) or _clean(item.get("created_at"), 40) or _now(),
    }


def _load(user=None) -> dict[str, Any]:
    try:
        with open(_path(user), "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        data = {}
    notes = []
    if isinstance(data, dict) and isinstance(data.get("notes"), list):
        for item in data["notes"][:MAX_NOTES]:
            normalized = _normalize_note(item)
            if normalized:
                notes.append(normalized)
    return {"version": VERSION, "notes": notes}


def _save(user, data: dict[str, Any]) -> None:
    path = _path(user)
    path.parent.mkdir(parents=True, exist_ok=True)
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


def _new_id(title: str, body: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    digest = hashlib.sha256((title + "\n" + body).encode("utf-8")).hexdigest()[:8]
    return "note-%s-%s" % (stamp, digest)


def add(
    title: str,
    body: str,
    *,
    category: str = "other",
    place: str = "",
    source: str = "",
    tags: Iterable[Any] | None = None,
    user=None,
) -> dict[str, Any]:
    raw_title = str(title or "").strip()
    raw_body = str(body or "").strip()
    if not raw_title:
        raise ScanNoteError("title is required")
    if not raw_body:
        raise ScanNoteError("body is required")
    _reject_secret(raw_title, "title")
    _reject_secret(raw_body, "body")
    raw_place = str(place or "").strip()
    raw_source = str(source or "").strip()
    _reject_secret(raw_place, "place")
    _reject_secret(raw_source, "source")
    clean_title = _clean(raw_title, MAX_TITLE)
    clean_body = _clean(raw_body, MAX_BODY)
    clean_place = _clean(raw_place, MAX_PLACE)
    clean_source = _clean(raw_source, MAX_SOURCE)
    data = _load(user)
    note = {
        "id": _new_id(clean_title, clean_body),
        "title": clean_title,
        "body": clean_body,
        "category": _category(category),
        "place": clean_place,
        "source": clean_source,
        "tags": _tags(tags),
        "created_at": _now(),
        "updated_at": _now(),
    }
    data["notes"].append(note)
    data["notes"] = data["notes"][-MAX_NOTES:]
    _save(user, data)
    return {"ok": True, "note": note, "count": len(data["notes"]), "disclosure": DISCLOSURE}


def list_notes(
    *,
    category: str = "",
    query: str = "",
    limit: int = 50,
    user=None,
) -> dict[str, Any]:
    data = _load(user)
    needle = str(query or "").strip().lower()
    category_name = str(category or "").strip().lower()
    rows = []
    for note in reversed(data["notes"]):
        if category_name and note["category"] != category_name:
            continue
        haystack = " ".join([
            note["title"], note["body"], note["place"], note["source"],
            " ".join(note["tags"]), note["category"],
        ]).lower()
        if needle and needle not in haystack:
            continue
        rows.append(note)
        if len(rows) >= max(1, min(200, int(limit or 50))):
            break
    return {"ok": True, "count": len(rows), "notes": rows, "disclosure": DISCLOSURE}


def remove(note_id: str, user=None) -> dict[str, Any]:
    needle = str(note_id or "").strip()
    if not needle:
        raise ScanNoteError("note id is required")
    data = _load(user)
    kept = [note for note in data["notes"] if note["id"] != needle]
    if len(kept) == len(data["notes"]):
        return {"ok": False, "removed": None, "count": len(kept), "error": "note not found"}
    data["notes"] = kept
    _save(user, data)
    return {"ok": True, "removed": needle, "count": len(kept), "disclosure": DISCLOSURE}


def summary(user=None) -> dict[str, Any]:
    data = _load(user)
    counts = {name: 0 for name in CATEGORIES}
    for note in data["notes"]:
        counts[note["category"]] = counts.get(note["category"], 0) + 1
    return {
        "ok": True,
        "count": len(data["notes"]),
        "categories": counts,
        "latest": data["notes"][-1] if data["notes"] else None,
        "disclosure": DISCLOSURE,
    }


def context(text: str, user=None, limit: int = MAX_CONTEXT_NOTES) -> str:
    needle = str(text or "").strip().lower()
    if not needle:
        return ""
    triggers = (
        "note", "notes", "remember", "add info", "add information", "manuscript",
        "book", "magic", "science", "math", "coding", "consciousness",
        "superintelligence", "temple", "portal", "place", "scan",
    )
    if not any(word in needle for word in triggers):
        return ""
    result = list_notes(query=needle, limit=limit, user=user)
    if not result["notes"]:
        for token in re.findall(r"[a-z0-9]+", needle):
            if len(token) < 3 or token in triggers:
                continue
            result = list_notes(query=token, limit=limit, user=user)
            if result["notes"]:
                break
    data = summary(user)
    lines = ["[SCAN NOTES] local user notes: %d total" % data["count"]]
    for note in result["notes"]:
        lines.append(
            "- %s [%s] %s%s"
            % (
                note["title"], note["category"], note["body"][:180],
                (" @ " + note["place"]) if note["place"] else "",
            )
        )
    if not result["notes"]:
        lines.append("- no matching notes; use `voidai scan notes add` or `/scan note TITLE | BODY`")
    lines.append("Notes are local and bounded; not a verified field report or a magic/portal claim.")
    return "\n".join(lines)


def text(query: str = "", user=None) -> str:
    result = list_notes(query=query, user=user, limit=100)
    data = summary(user)
    lines = [
        "VOIDAI SCAN NOTES",
        "- total: %d" % data["count"],
        "- categories: %s" % ", ".join(
            "%s=%d" % (name, count) for name, count in data["categories"].items() if count
        ),
        "",
    ]
    if not result["notes"]:
        lines.append("No notes yet.")
    for note in result["notes"]:
        lines.append("- %s [%s] %s" % (note["title"], note["category"], note["body"][:300]))
        if note["place"]:
            lines.append("  place: %s" % note["place"])
        if note["source"]:
            lines.append("  source: %s" % note["source"])
        if note["tags"]:
            lines.append("  tags: %s" % ", ".join(note["tags"]))
        lines.append("  id: %s  updated: %s" % (note["id"], note["updated_at"]))
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)


def audit(user=None) -> dict[str, Any]:
    data = _load(user)
    invalid = []
    if len(data["notes"]) > MAX_NOTES:
        invalid.append("too-many-notes")
    ids = [note["id"] for note in data["notes"]]
    if len(ids) != len(set(ids)):
        invalid.append("duplicate-id")
    for note in data["notes"]:
        if len(note["title"]) > MAX_TITLE or len(note["body"]) > MAX_BODY:
            invalid.append(note["id"])
        if note["category"] not in CATEGORIES:
            invalid.append(note["id"])
        if config.redact(note["title"]) != note["title"] or config.redact(note["body"]) != note["body"]:
            invalid.append(note["id"])
    return {
        "ok": not invalid,
        "count": len(data["notes"]),
        "max": MAX_NOTES,
        "invalid": invalid,
        "disclosure": DISCLOSURE,
    }
