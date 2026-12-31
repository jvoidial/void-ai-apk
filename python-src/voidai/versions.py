"""Every version string in the tree, and whether the tracks agree.

Two tracks exist and they are allowed to differ:

  package  - the Python package and its packaging metadata, which must match
             exactly;
  release  - the Android app, the release index, and the per-release manifests,
             which must match exactly, while the changelog may name the next
             unreleased version.

The worker carries its own version and is reported, not enforced.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent

PACKAGE = "package"
RELEASE = "release"
OTHER = "other"

SOURCES = (
    ("python", PACKAGE, "python-src/voidai/__init__.py", r'__version__\s*=\s*"([^"]+)"'),
    ("pyproject", PACKAGE, "pyproject.toml", r'(?m)^version\s*=\s*"([^"]+)"'),
    ("app", RELEASE, "android-app/app/build.gradle", r'versionName\s+"([^"]+)"'),
    ("app_code", RELEASE, "android-app/app/build.gradle", r'versionCode\s+(\d+)'),
    ("changelog", RELEASE, "CHANGELOG.md", r'(?m)^##\s+v?(\d+\.\d+\.\d+)'),
    ("releases", RELEASE, "hf-spaces/voidasi-bot/releases.json", None),
    ("space_bot", PACKAGE, "hf-spaces/voidasi-bot/index.html",
     r"VOIDASI BOT (\d+\.\d+\.\d+)"),
    ("space_gpt", PACKAGE, "hf-spaces/voidasi-gpt/index.html",
     r"VOIDASI GPT (\d+\.\d+\.\d+)"),
    ("space_system", PACKAGE, "hf-spaces/voidasi-system/system.json",
     r'"version":\s*"([^"]+)"'),
    ("worker", OTHER, "cloudflare-worker/worker.js", r"WORKER_VERSION\s*=\s*'([^']+)'"),
)

DISCLOSURE = (
    "A version audit, not a release. It reads strings in the tree and reports "
    "whether the tracks agree."
)


def _read(path):
    try:
        return (ROOT / path).read_text(encoding="utf-8")
    except OSError:
        return None


def _numbers(version):
    return tuple(int(part) for part in re.findall(r"\d+", version)[:3])


def _installed_version():
    try:
        from importlib.metadata import version as dist_version
        return dist_version("voidai")
    except Exception:
        return "(unknown)"


def _release_index():
    raw = _read("hf-spaces/voidasi-bot/releases.json")
    if raw is None:
        return None
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    latest = str(data.get("latest") or "").lstrip("v")
    return latest or None


def scan():
    """Every source, its version, and whether the file was found."""
    entries = []
    for label, track, path, pattern in SOURCES:
        if pattern is None:
            version = _release_index()
            found = version is not None
        else:
            raw = _read(path)
            found = raw is not None
            match = re.search(pattern, raw) if raw else None
            version = match.group(1) if match else None
        entries.append({
            "label": label,
            "track": track,
            "path": path,
            "version": version,
            "found": found,
        })
    return entries


def _by_label(entries):
    return {entry["label"]: entry["version"] for entry in entries}


def _one_ahead(app, index):
    """True when app is exactly index plus one patch release."""
    try:
        major, minor, patch = (int(part) for part in str(app).split(".")[:3])
        imajor, iminor, ipatch = (int(part) for part in str(index).split(".")[:3])
    except (TypeError, ValueError):
        return False
    return (major, minor, patch) == (imajor, iminor, ipatch + 1)


def audit():
    """Compare the tracks and report each rule as pass or fail."""
    entries = scan()
    if not any(entry["version"] for entry in entries):
        return {
            "ok": True,
            "consistent": True,
            "entries": [],
            "checks": [],
            "tracks": {},
            "note": "no source tree at %s; installed voidai %s has nothing to compare" % (
                ROOT, _installed_version()),
            "disclosure": DISCLOSURE,
        }
    values = _by_label(entries)
    checks = []

    def check(name, ok, detail):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    python_version = values.get("python")
    pyproject = values.get("pyproject")
    check(
        "package: __init__ matches pyproject",
        python_version is not None and python_version == pyproject,
        "%s vs %s" % (python_version, pyproject),
    )
    for label, note in (("space_bot", "BOT landing page"),
                        ("space_gpt", "GPT landing page"),
                        ("space_system", "System Space data")):
        check(
            "package: %s matches the package" % note,
            values.get(label) == python_version,
            "%s vs %s" % (values.get(label), python_version),
        )

    app = values.get("app")
    releases = values.get("releases")
    # The index is derived from a published release, so between the version bump
    # and the index commit it must lag by exactly one. The changelog naming the
    # new version is the evidence that the lag is a release in flight: a tag
    # cannot be used, because the CI job that creates it races this check.
    inflight = _one_ahead(app, releases) and values.get("changelog") == app
    check(
        "release: app matches the release index, or is one ahead of it in flight",
        app is not None and (app == releases or inflight),
        "%s vs %s%s" % (app, releases, " (release in flight)" if inflight else ""),
    )

    manifest = _read("hf-spaces/voidasi-bot/releases/v%s.json" % releases) if releases else None
    check(
        "release: index has a manifest",
        manifest is not None,
        "releases/v%s.json" % releases,
    )

    changelog = values.get("changelog")
    ahead = False
    detail = "%s vs app %s" % (changelog, app)
    if app and changelog:
        app_parts, log_parts = _numbers(app), _numbers(changelog)
        same = app_parts == log_parts
        one_ahead = (
            log_parts[0] == app_parts[0]
            and log_parts[1] == app_parts[1]
            and log_parts[2] == app_parts[2] + 1
        )
        ahead = same or one_ahead
    check("release: changelog is the app version or one ahead", ahead, detail)

    code = values.get("app_code")
    check(
        "release: versionCode is an integer",
        bool(code) and str(code).isdigit(),
        str(code),
    )

    tracks = {}
    for entry in entries:
        if entry["label"] == "app_code":
            continue  # a monotonic counter, not a version
        tracks.setdefault(entry["track"], set()).add(entry["version"])
    consistent = all(item["ok"] for item in checks)
    return {
        "ok": True,
        "consistent": consistent,
        "entries": entries,
        "checks": checks,
        "tracks": {name: sorted(value, key=str) for name, value in tracks.items()},
        "disclosure": DISCLOSURE,
    }


def text(data=None):
    data = data if isinstance(data, dict) else audit()
    lines = ["VERSION AUDIT (strings in the tree, not a release)"]
    for entry in data["entries"]:
        lines.append("  %-10s %-8s %-14s %s" % (
            entry["label"], entry["track"], entry["version"] or "(missing)", entry["path"],
        ))
    if data["tracks"]:
        lines.append("- tracks:")
        for name, values in data["tracks"].items():
            lines.append("  %-8s %s" % (name, ", ".join(value or "(missing)" for value in values)))
    if data["checks"]:
        lines.append("- checks:")
        for item in data["checks"]:
            lines.append("  %s %s (%s)" % (
                "PASS" if item["ok"] else "FAIL", item["name"], item["detail"]))
    if data.get("note"):
        lines.append("- " + data["note"])
    lines.append("- " + ("all checks pass" if data["consistent"] else "drift found"))
    lines.append("- boundary: " + DISCLOSURE)
    return "\n".join(lines)


def command(arg="", user=None):
    action = str(arg or "").strip().lower()
    if action in ("", "audit", "status", "show"):
        return text(audit())
    if action == "explain":
        return "\n".join([
            "VERSIONS",
            "- the package track is the Python package and pyproject metadata, which must match.",
            "- the release track is the Android versionName, the release index, and the "
            "per-release manifest, which must match; the changelog may name the next "
            "unreleased version.",
            "- the worker version is independent and reported, not enforced.",
            "- boundary: " + DISCLOSURE,
        ])
    return "Unknown versions command. Use audit or explain."
