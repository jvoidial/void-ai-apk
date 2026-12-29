"""Audit a GitHub release against its signed manifest.

The release job publishes a manifest listing every asset and its SHA-256. This
module answers the only question that matters after a release: does what is
published match what was signed, and is anything missing.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from urllib.request import Request, urlopen

API = "https://api.github.com"
APP_TAG = re.compile(r"^v\d+\.\d+\.\d+$")

MANIFEST_NAME = "release-manifest.json"
SIG_NAME = "release-manifest.json.mldsa65.sig"
USER_AGENT = "voidai-cli"
REPO_ENV = "VOIDAI_GITHUB_REPO"


def resolve_token() -> str:
    for name in ("GITHUB_TOKEN", "GH_TOKEN"):
        if os.environ.get(name):
            return os.environ[name]
    try:
        from . import github_auth
        return github_auth.load_token()
    except Exception:
        return ""


def repo_from_remote(url: str) -> str:
    """Turn a git remote URL into owner/name, or return an empty string."""
    text = (url or "").strip()
    if not text:
        return ""
    if text.startswith("git@") and ":" in text:
        text = text.split(":", 1)[1]
    elif "://" in text:
        text = text.split("://", 1)[1]
        text = text.split("/", 1)[1] if "/" in text else ""
    text = text.split("?", 1)[0].rstrip("/")
    if text.endswith(".git"):
        text = text[:-4]
    parts = [part for part in text.split("/") if part]
    if len(parts) < 2:
        return ""
    return "%s/%s" % (parts[-2], parts[-1])


def detect_repo() -> str:
    configured = os.environ.get(REPO_ENV, "").strip()
    if configured:
        return configured
    try:
        completed = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            capture_output=True, text=True, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    if completed.returncode != 0:
        return ""
    return repo_from_remote(completed.stdout)


def compare(manifest: dict, assets: list[dict]) -> dict:
    """Diff a manifest against published assets without touching the network."""
    expected = {entry["name"]: entry.get("sha256", "") for entry in manifest.get("files", [])}
    published = {
        asset["name"]: (asset.get("digest") or "").replace("sha256:", "")
        for asset in assets
    }

    missing = sorted(name for name in expected if name not in published)
    extras = sorted(name for name in published if name not in expected)
    mismatched = sorted(
        name for name, sha in expected.items()
        if name in published and published[name] and published[name] != sha
    )
    unchecked = sorted(
        name for name in expected
        if name in published and not published[name]
    )

    signed = SIG_NAME in published
    ok = not missing and not mismatched and not unchecked and signed
    return {
        "expected": len(expected),
        "present": len(set(expected) & set(published)),
        "missing": missing,
        "extras": extras,
        "mismatched": mismatched,
        "unchecked": unchecked,
        "signed": signed,
        "ok": ok,
        "verdict": "ok" if ok else "mismatch",
    }


def _get(url: str, token: str, binary: bool = False):
    headers = {
        "Accept": "application/octet-stream" if binary else "application/vnd.github+json",
        "User-Agent": USER_AGENT,
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = "Bearer %s" % token
    with urlopen(Request(url, headers=headers), timeout=60) as response:
        payload = response.read()
    return payload if binary else json.loads(payload)


def newest_tag(repo: str, token: str = "") -> str:
    """Newest published tag, whichever lane published it last."""
    token = token or resolve_token()
    release = _get("%s/repos/%s/releases/latest" % (API, repo), token)
    return release.get("tag_name", "")


def latest_tag(repo: str, token: str = "", limit: int = 100) -> str:
    """Newest published app release; lane tags such as gguf-0.6b-v1 are skipped."""
    token = token or resolve_token()
    for item in list_releases(repo, token, limit):
        if not item["draft"] and APP_TAG.match(item["tag"]):
            return item["tag"]
    return newest_tag(repo, token)


def list_releases(repo: str, token: str = "", limit: int = 10) -> list[dict]:
    """Every release with its draft flag, newest first."""
    data = _get("%s/repos/%s/releases?per_page=%d" % (API, repo, limit), token)
    return [
        {
            "tag": item.get("tag_name", ""),
            "draft": bool(item.get("draft")),
            "prerelease": bool(item.get("prerelease")),
            "assets": len(item.get("assets") or []),
        }
        for item in data
        if item.get("tag_name")
    ]


def list_tags(repo: str, token: str = "", limit: int = 10) -> list[str]:
    """Published (non-draft) tags, newest first."""
    return [item["tag"] for item in list_releases(repo, token, limit) if not item["draft"]]


def audit(repo: str, tag: str, token: str = "") -> dict:
    token = token or resolve_token()
    release = _get("%s/repos/%s/releases/tags/%s" % (API, repo, tag), token)
    raw_assets = release.get("assets", [])
    assets = [
        {"name": item.get("name", ""), "digest": item.get("digest") or "", "size": item.get("size")}
        for item in raw_assets
    ]

    entry = next((item for item in raw_assets if item.get("name") == MANIFEST_NAME), None)
    if entry is None:
        return {
            "repo": repo, "tag": tag, "assets": len(assets), "ok": False,
            "verdict": "unsigned", "reason": "no %s" % MANIFEST_NAME,
        }

    manifest = json.loads(_get(entry["url"], token, binary=True))
    result = compare(manifest, assets)
    result.update({
        "repo": repo,
        "tag": tag,
        "assets": len(assets),
        "signed_at": manifest.get("created_at", ""),
    })
    return result


def text_audit(result: dict) -> str:
    lines = [
        "RELEASE AUDIT",
        "repo:       %s" % result.get("repo", ""),
        "tag:        %s" % result.get("tag", ""),
        "assets:     %s" % result.get("assets", 0),
    ]
    if result.get("error"):
        lines.append("error:      %s" % result["error"])
        return "\n".join(lines)
    if "expected" not in result:
        lines.append("verdict:    %s (%s)" % (
            str(result.get("verdict") or "unsigned").upper(), result.get("reason", "")))
        return "\n".join(lines)

    lines += [
        "manifest:   %d files" % result["expected"],
        "present:    %d" % result["present"],
        "mismatched: %d" % len(result["mismatched"]),
        "missing:    %d" % len(result["missing"]),
        "signature:  %s" % ("present" if result["signed"] else "MISSING"),
        "verdict:    %s" % ("release matches its manifest" if result["ok"] else "release does not match"),
    ]
    for name in result["missing"][:10]:
        lines.append("  missing:    %s" % name)
    for name in result["mismatched"][:10]:
        lines.append("  mismatched: %s" % name)
    return "\n".join(lines)


def audit_all(repo: str, token: str = "", limit: int = 10) -> list[dict]:
    token = token or resolve_token()
    results = []
    for release in list_releases(repo, token, limit):
        tag = release["tag"]
        if release["draft"]:
            results.append({
                "repo": repo, "tag": tag, "ok": False, "verdict": "draft",
                "reason": "draft release, not published",
            })
            continue
        try:
            results.append(audit(repo, tag, token))
        except Exception as exc:
            results.append({
                "repo": repo, "tag": tag, "ok": False,
                "verdict": "error", "error": str(exc),
            })
    return results


def text_audit_all(results: list[dict]) -> str:
    if not results:
        return "RELEASE AUDIT\nno releases found"
    lines = ["RELEASE AUDIT", "checked: %d releases" % len(results), ""]
    for result in results:
        tag = result.get("tag", "")
        if result.get("error"):
            lines.append("%-12s FAILED   %s" % (tag, result["error"]))
            continue
        if result.get("verdict") in ("unsigned", "draft"):
            lines.append("%-12s %-8s %d assets, %s" % (
                tag, result["verdict"].upper(), result.get("assets", 0),
                result.get("reason", "")))
            continue
        status = "ok" if result.get("ok") else "FAILED"
        lines.append("%-12s %-8s %d/%d files, %d mismatched, %d missing" % (
            tag, status, result["present"], result["expected"],
            len(result["mismatched"]), len(result["missing"])))
    clean = sum(1 for result in results if result.get("ok"))
    lines.append("")
    lines.append("verdict: %d of %d releases match their manifests" % (clean, len(results)))
    counts = {}
    for result in results:
        if result.get("ok"):
            continue
        counts[result.get("verdict") or "error"] = counts.get(result.get("verdict") or "error", 0) + 1
    if counts:
        lines.append("not audited: %s" % ", ".join(
            "%d %s" % (count, kind) for kind, count in sorted(counts.items())))
    return "\n".join(lines)
