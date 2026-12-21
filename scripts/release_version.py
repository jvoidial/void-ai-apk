#!/usr/bin/env python3
"""Validate and report the VOIDAI release version across build surfaces."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

APP_VERSION = re.compile(r'versionName\s+"([^"]+)"')
VERSION_CODE = re.compile(r"versionCode\s+(\d+)")
IOS_VERSION = re.compile(r'MARKETING_VERSION:\s*"([^"]+)"')
IOS_CODE = re.compile(r'CURRENT_PROJECT_VERSION:\s*"(\d+)"')
DESKTOP_VERSION = re.compile(r'__version__\s*=\s*"([^"]+)"')
SDK_VERSION = re.compile(r'(?m)^version\s*=\s*"([^"]+)"')
README_VERSION = re.compile(r"Latest tagged release:\s*v(\d+\.\d+\.\d+)")


def _read(root: Path, relative: str) -> str:
    return (root / relative).read_text(encoding="utf-8")


def _one(pattern: re.Pattern[str], text: str, label: str) -> str:
    matches = pattern.findall(text)
    if len(matches) != 1:
        raise ValueError("%s: expected one value, found %d" % (label, len(matches)))
    return matches[0]


def _same(values: list[str], label: str) -> str:
    unique = sorted(set(values))
    if len(unique) != 1:
        raise ValueError("%s values disagree: %s" % (label, ", ".join(unique)))
    return unique[0]


def report(root: Path = ROOT) -> dict:
    app_text = _read(root, "android-app/app/build.gradle")
    bot_text = _read(root, "android-app/bot-app/build.gradle")
    ios_text = _read(root, "ios-app/project.yml")
    desktop_text = _read(root, "python-src/voidai_desktop/__init__.py")
    pyproject_text = _read(root, "pyproject.toml")
    readme_text = _read(root, "README.md")

    app_version = _one(APP_VERSION, app_text, "android-app/app versionName")
    bot_version = _one(APP_VERSION, bot_text, "android-app/bot-app versionName")
    app_code = _one(VERSION_CODE, app_text, "android-app/app versionCode")
    bot_code = _one(VERSION_CODE, bot_text, "android-app/bot-app versionCode")
    ios_versions = IOS_VERSION.findall(ios_text)
    ios_codes = IOS_CODE.findall(ios_text)
    desktop_version = _one(DESKTOP_VERSION, desktop_text, "desktop __version__")
    sdk_version = _one(SDK_VERSION, pyproject_text, "pyproject version")
    readme_version = _one(README_VERSION, readme_text, "README latest release")

    errors = []
    try:
        release_version = _same([app_version, bot_version, desktop_version, readme_version], "app version")
    except ValueError as exc:
        errors.append(str(exc))
        release_version = app_version
    try:
        release_code = _same([app_code, bot_code] + ios_codes, "version code")
    except ValueError as exc:
        errors.append(str(exc))
        release_code = app_code
    try:
        _same(ios_versions, "iOS marketing version")
    except ValueError as exc:
        errors.append(str(exc))
    if ios_versions and release_version not in ios_versions:
        errors.append("iOS marketing version %s does not match app version %s" % (
            ", ".join(sorted(set(ios_versions))), release_version))
    if ios_versions and len(ios_versions) < 2:
        errors.append("iOS project.yml: expected at least two MARKETING_VERSION entries")

    return {
        "ok": not errors,
        "app_version": release_version,
        "version_code": release_code,
        "sdk_version": sdk_version,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    try:
        data = report(Path(args.root).resolve())
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(data, indent=2, sort_keys=True))
    else:
        print("app version: %s" % data["app_version"])
        print("version code: %s" % data["version_code"])
        print("sdk version: %s" % data["sdk_version"])
        for error in data["errors"]:
            print("error: %s" % error, file=sys.stderr)
    return 0 if data["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
