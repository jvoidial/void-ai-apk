#!/usr/bin/env python3
"""Verify that a VOIDAI release contains separate, functional app packages.

Checks the expected VOIDAI and VOIDAI BOT APK, IPA, desktop, and terminal
archives, their SHA-256 sidecars, package identifiers, shared UI markers, and
Python package metadata. Values are never printed for secrets; this script only
reports asset names and structural failures.
"""

from __future__ import annotations

import argparse
import hashlib
import plistlib
import re
import sys
import tarfile
import zipfile
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:
    tomllib = None

CHECKSUM_LINE = re.compile(r"^([a-fA-F0-9]{64})\s+\*?(.+?)\s*$")
PACKAGE_VERSION = re.compile(r'^__version__\s*=\s*["\']([^"\']+)["\']', re.MULTILINE)
CLI_MODULES = ("voidai/__init__.py", "voidai/cli.py", "voidai/bot_cli.py", "voidai/sdk.py")
CLI_ENTRY_POINTS = (
    "voidai = voidai.cli:main",
    "voidai-bot = voidai.bot_cli:main",
    "voidai-desktop = voidai_desktop.app:main",
)
BASE_UI_MARKERS = (
    b"voidaiSearchConvs",
    b"voidaiExportConv",
    b"voidaiRegenerate",
    b"FEATURE_TEXT",
    b"contextFailure",
    b"SHARE / EXPORT CHAT",
    b"voidaiOpenQuantum",
    b"quantum-modal",
    b"ML-DSA-65",
)
RESONANCE_UI_MARKERS = (
    b"voidaiOpenResonance",
    b"voidai_resonance_v1",
    b"RESONANCE ENGINE",
    b"SYMBOLIC FREQUENCY",
)
SCAN_UI_MARKERS = (
    b'data-va-tool="scan"',
    b"SCAN_TEMPLE_TEXT",
    b"SCAN_PORTAL_TEXT",
)
NOTES_UI_MARKERS = (
    b"SCAN_GEOMETRY_TEXT",
    b"SCAN_SCHUMANN_TEXT",
    b"SCAN_SHADOW_TEXT",
    b"SCAN_TOPICS_TEXT",
    b"SCAN_NOTES_KEY",
    b"scanNotesAdd",
    b"/scan note TITLE",
)
TRADING_UI_MARKERS = (
    b"voidaiOpenTradingDesk",
    b"trading-desk-modal",
    b"TRADING DESK",
    b"PAPER DESK",
    b"BOT DESKS",
    b"voidai_trading_desk_v1",
)
SAFETY_UI_MARKERS = (
    b"medical-research questions are allowed",
    b"personal-decision requests are allowed",
)
UI_MARKERS = (
    BASE_UI_MARKERS + RESONANCE_UI_MARKERS + SCAN_UI_MARKERS + NOTES_UI_MARKERS
    + TRADING_UI_MARKERS
)
RESONANCE_RELEASE = (1, 8, 46)
SCAN_RELEASE = (1, 8, 48)
NOTES_RELEASE = (1, 8, 49)
TRADING_RELEASE = (1, 8, 51)
TERMINAL_RELEASE = (1, 8, 55)
OWN_MODEL_RELEASE = (1, 8, 57)
TERMINAL_EDITION_RELEASE = (1, 8, 62)
TERMINAL_APK_RENAME_RELEASE = (1, 8, 63)
VOIDASI_NAMING_RELEASE = (1, 8, 63)
VOIDASI_NAMING_V2_RELEASE = (1, 8, 64)
VOIDASI_NAMING_V3_RELEASE = (1, 8, 66)
SAFETY_RELEASE = (1, 8, 63)


def _version_at_least(version: str, release: tuple[int, ...]) -> bool:
    try:
        parsed = tuple(int(part) for part in str(version).split(".")[:3])
    except ValueError:
        return False
    return bool(parsed) and parsed >= release


def ui_markers(version: str) -> tuple[bytes, ...]:
    """Return the UI markers that shipped in the requested release."""
    if _version_at_least(version, SAFETY_RELEASE):
        return UI_MARKERS + SAFETY_UI_MARKERS
    if _version_at_least(version, TRADING_RELEASE):
        return UI_MARKERS
    if _version_at_least(version, NOTES_RELEASE):
        return BASE_UI_MARKERS + RESONANCE_UI_MARKERS + SCAN_UI_MARKERS + NOTES_UI_MARKERS
    if _version_at_least(version, SCAN_RELEASE):
        return BASE_UI_MARKERS + RESONANCE_UI_MARKERS + SCAN_UI_MARKERS
    if _version_at_least(version, RESONANCE_RELEASE):
        return BASE_UI_MARKERS + RESONANCE_UI_MARKERS
    return BASE_UI_MARKERS


class Check:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.checks = 0

    def ok(self, condition: bool, message: str) -> None:
        self.checks += 1
        if not condition:
            self.errors.append(message)

    def fail(self, message: str) -> None:
        self.errors.append(message)


def voidasi_naming(version: str) -> bool:
    """Return True when the release uses the unified VOIDASI asset names."""
    return _version_at_least(version, VOIDASI_NAMING_RELEASE)


def voidasi_naming_v2(version: str) -> bool:
    """Return True when VOIDASI.* named the GPT chat and VOID-AI-* the main app."""
    return _version_at_least(version, VOIDASI_NAMING_V2_RELEASE)


def voidasi_naming_v3(version: str) -> bool:
    """Return True when VOIDASI.* names the main app and VOID-AI-* is its alias."""
    return _version_at_least(version, VOIDASI_NAMING_V3_RELEASE)


def terminal_apk_names(version: str) -> tuple[str, str, str]:
    if voidasi_naming(version):
        return ("VOIDASI-TERMINAL.%s.apk" % version, "", "VOIDASI-GPT.%s.apk" % version)
    odyssey = "VOID-AI-Odyssey-%s-terminal.apk" % version
    if _version_at_least(version, TERMINAL_APK_RENAME_RELEASE):
        return (odyssey, "VOID-ASI-BOT-%s-terminal.apk" % version,
                "VOIDASI.%s.apk" % version)
    return (odyssey, "VOID-AI-BOT-%s-terminal.apk" % version, "")


def _own_model_assets() -> list[str]:
    return [
        "voidasi-gpt-0.6b-model.safetensors",
        "voidasi-gpt-0.6b-adapter.safetensors",
        "voidasi-gpt-0.6b-README.md",
        "voidasi-gpt-0.6b-MODEL_STATUS.json",
        "voidasi-gpt-0.6b-TRAINING.md",
        "voidasi-gpt-0.6b-training_report.json",
        "voidasi-gpt-0.6b-LICENSE",
    ]


def expected_assets(version: str, sdk_version: str) -> list[str]:
    if voidasi_naming(version):
        if voidasi_naming_v2(version):
            assets = [
                "VOIDASI.%s.apk" % version,
                "VOIDASI.%s.ipa" % version,
                "VOID-AI-%s-release.apk" % version,
                "VOID-AI-%s-unsigned.ipa" % version,
                "VOID-AI-BOT-%s-release.apk" % version,
                "VOID-AI-BOT-%s-unsigned.ipa" % version,
                "VOIDASI.%s-source.zip" % version,
                "VOIDASI-GPT.%s.apk" % version,
                "VOIDASI-GPT.%s.ipa" % version,
                "VOIDASI-BOT.%s.apk" % version,
                "VOIDASI-BOT.%s.ipa" % version,
                "VOIDASI-TERMINAL.%s.apk" % version,
                "VOIDASI-TERMINAL.%s.ipa" % version,
            ]
        else:
            assets = [
                "VOIDASI.%s.apk" % version,
                "VOIDASI.%s.ipa" % version,
                "VOIDASI.%s-source.zip" % version,
                "VOIDASI-GPT.%s.apk" % version,
                "VOIDASI-GPT.%s.ipa" % version,
                "VOIDASI-BOT.%s.apk" % version,
                "VOIDASI-BOT.%s.ipa" % version,
                "VOIDASI-TERMINAL.%s.apk" % version,
                "VOIDASI-TERMINAL.%s.ipa" % version,
            ]
        assets.extend([
            "VOIDASI-Desktop-linux-x86_64.tar.gz",
            "VOIDASI-BOT-Desktop-linux-x86_64.tar.gz",
            "VOIDASI-GPT-Desktop-linux-x86_64.tar.gz",
            "VOIDASI-Desktop-macos-x86_64.tar.gz",
            "VOIDASI-BOT-Desktop-macos-x86_64.tar.gz",
            "VOIDASI-GPT-Desktop-macos-x86_64.tar.gz",
            "VOIDASI-Desktop-windows-x86_64.zip",
            "VOIDASI-BOT-Desktop-windows-x86_64.zip",
            "VOIDASI-GPT-Desktop-windows-x86_64.zip",
            "VOIDASI-TERMINAL-linux-x86_64.tar.gz",
            "VOIDASI-TERMINAL-macos-x86_64.tar.gz",
            "VOIDASI-TERMINAL-windows-x86_64.zip",
            "voidai-%s-py3-none-any.whl" % sdk_version,
            "voidai-%s.tar.gz" % sdk_version,
            "voidai-gpt-tiny-demo.pt",
            "voidai-gpt-tiny-demo-tokenizer.json",
            "voidai-astra-tiny-demo.pt",
            "voidai-astra-tiny-demo-tokenizer.json",
            "voidai-models-demo.json",
        ])
        if _version_at_least(version, OWN_MODEL_RELEASE):
            assets.extend(_own_model_assets())
        return assets
    assets = [
        "VOID-AI-Odyssey-%s-release.apk" % version,
        "VOID-AI-BOT-%s-release.apk" % version,
        "VOID-AI-Odyssey-%s-unsigned.ipa" % version,
        "VOID-AI-BOT-%s-unsigned.ipa" % version,
        "VOIDAI-Desktop-linux-x86_64.tar.gz",
        "VOIDAI-BOT-Desktop-linux-x86_64.tar.gz",
        "VOIDAI-Desktop-macos-x86_64.tar.gz",
        "VOIDAI-BOT-Desktop-macos-x86_64.tar.gz",
        "VOIDAI-Desktop-windows-x86_64.zip",
        "VOIDAI-BOT-Desktop-windows-x86_64.zip",
    ]
    if _version_at_least(version, TERMINAL_EDITION_RELEASE):
        app_terminal, bot_terminal, gpt_apk = terminal_apk_names(version)
        assets.extend([
            app_terminal,
            bot_terminal,
            "VOID-AI-Odyssey-%s-terminal.ipa" % version,
            "VOID-AI-BOT-%s-terminal.ipa" % version,
        ])
        if gpt_apk:
            assets.append(gpt_apk)
    if _version_at_least(version, TERMINAL_RELEASE):
        assets.extend([
            "VOIDAI-Terminal-linux-x86_64.tar.gz",
            "VOIDAI-BOT-Terminal-linux-x86_64.tar.gz",
            "VOIDAI-Terminal-macos-x86_64.tar.gz",
            "VOIDAI-BOT-Terminal-macos-x86_64.tar.gz",
            "VOIDAI-Terminal-windows-x86_64.zip",
            "VOIDAI-BOT-Terminal-windows-x86_64.zip",
        ])
    assets.extend([
        "VOID-AI-Odyssey-%s-source.zip" % version,
        "voidai-%s-py3-none-any.whl" % sdk_version,
        "voidai-%s.tar.gz" % sdk_version,
        "voidai-gpt-tiny-demo.pt",
        "voidai-gpt-tiny-demo-tokenizer.json",
        "voidai-astra-tiny-demo.pt",
        "voidai-astra-tiny-demo-tokenizer.json",
        "voidai-models-demo.json",
    ])
    if _version_at_least(version, OWN_MODEL_RELEASE):
        assets.extend(_own_model_assets())
    return assets


def verify_sidecar(path: Path, check: Check) -> None:
    sidecar = path.with_name(path.name + ".sha256")
    check.ok(sidecar.is_file(), "missing checksum: %s" % sidecar.name)
    if not sidecar.is_file():
        return
    match = CHECKSUM_LINE.match(sidecar.read_text(encoding="utf-8").strip())
    check.ok(bool(match), "malformed checksum: %s" % sidecar.name)
    if not match:
        return
    expected, name = match.groups()
    target = sidecar.parent / name
    check.ok(target.name == path.name, "checksum names the wrong file: %s" % sidecar.name)
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    check.ok(digest.hexdigest().lower() == expected.lower(), "checksum mismatch: %s" % path.name)


def verify_apk(path: Path, package_id: str, other_id: str, check: Check,
               markers=UI_MARKERS) -> None:
    if not path.is_file():
        check.fail("%s: missing" % path.name)
        return
    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            manifest = archive.read("AndroidManifest.xml")
            html = archive.read("assets/index.html")
    except (KeyError, zipfile.BadZipFile) as exc:
        check.fail("%s: invalid APK (%s)" % (path.name, exc))
        return
    check.ok("assets/index.html" in names, "%s: missing assets/index.html" % path.name)
    check.ok(
        package_id.encode("utf-16le") in manifest,
        "%s: package id %s missing from manifest" % (path.name, package_id),
    )
    if other_id:
        check.ok(
            other_id.encode("utf-16le") not in manifest,
            "%s: contains the other package id %s" % (path.name, other_id),
        )
    for marker in markers:
        check.ok(marker in html, "%s: missing UI marker %r" % (path.name, marker.decode()))


def verify_ipa(path: Path, bundle_id: str, display_name: str, check: Check,
               markers=UI_MARKERS) -> None:
    if not path.is_file():
        check.fail("%s: missing" % path.name)
        return
    try:
        with zipfile.ZipFile(path) as archive:
            plist_name = next(
                (n for n in archive.namelist() if n.startswith("Payload/") and n.endswith(".app/Info.plist")),
                None,
            )
            if not plist_name:
                check.fail("%s: no Payload/*.app/Info.plist" % path.name)
                return
            plist = plistlib.loads(archive.read(plist_name))
            html = next(
                (archive.read(n) for n in archive.namelist() if n.endswith("index.html")),
                b"",
            )
    except (zipfile.BadZipFile, plistlib.InvalidFileException) as exc:
        check.fail("%s: invalid IPA (%s)" % (path.name, exc))
        return
    check.ok(plist.get("CFBundleIdentifier") == bundle_id,
             "%s: CFBundleIdentifier is %r, expected %r" % (
                 path.name, plist.get("CFBundleIdentifier"), bundle_id))
    check.ok(plist.get("CFBundleDisplayName") == display_name,
             "%s: CFBundleDisplayName is %r, expected %r" % (
                 path.name, plist.get("CFBundleDisplayName"), display_name))
    for marker in markers:
        check.ok(marker in html, "%s: missing UI marker %r" % (path.name, marker.decode()))


def verify_desktop_linux(path: Path, executable: str, check: Check) -> None:
    if not path.is_file():
        check.fail("%s: missing" % path.name)
        return
    try:
        with tarfile.open(path, "r:gz") as archive:
            names = set(archive.getnames())
    except tarfile.TarError as exc:
        check.fail("%s: invalid tar (%s)" % (path.name, exc))
        return
    check.ok(executable in names, "%s: missing %s" % (path.name, executable))
    check.ok("DESKTOP.md" in names, "%s: missing DESKTOP.md" % path.name)


def verify_desktop_windows(path: Path, executable: str, check: Check) -> None:
    if not path.is_file():
        check.fail("%s: missing" % path.name)
        return
    try:
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
    except zipfile.BadZipFile as exc:
        check.fail("%s: invalid zip (%s)" % (path.name, exc))
        return
    check.ok(executable in names, "%s: missing %s" % (path.name, executable))
    check.ok("DESKTOP.md" in names, "%s: missing DESKTOP.md" % path.name)


def verify_desktop_macos(path: Path, bundle_name: str, bundle_id: str, check: Check) -> None:
    if not path.is_file():
        check.fail("%s: missing" % path.name)
        return
    try:
        with tarfile.open(path, "r:gz") as archive:
            plist_name = "%s.app/Contents/Info.plist" % bundle_name
            handle = archive.extractfile(plist_name)
            if handle is None:
                check.fail("%s: missing %s" % (path.name, plist_name))
                return
            plist = plistlib.loads(handle.read())
    except (tarfile.TarError, plistlib.InvalidFileException) as exc:
        check.fail("%s: invalid macOS archive (%s)" % (path.name, exc))
        return
    check.ok(plist.get("CFBundleIdentifier") == bundle_id,
             "%s: CFBundleIdentifier is %r, expected %r" % (
                 path.name, plist.get("CFBundleIdentifier"), bundle_id))
    if bundle_id.startswith("com.voidasi.gpt"):
        expected_name = "VOIDASI GPT"
    elif bundle_id.startswith("com.voidai.bot"):
        expected_name = "VOIDASI BOT"
    else:
        expected_name = "VOIDAI"
    check.ok(plist.get("CFBundleDisplayName") == expected_name,
             "%s: CFBundleDisplayName is %r, expected %r" % (
                 path.name, plist.get("CFBundleDisplayName"), expected_name))


def verify_terminal_tar(path: Path, executable: str, check: Check) -> None:
    if not path.is_file():
        check.fail("%s: missing" % path.name)
        return
    try:
        with tarfile.open(path, "r:gz") as archive:
            names = set(archive.getnames())
    except tarfile.TarError as exc:
        check.fail("%s: invalid tar (%s)" % (path.name, exc))
        return
    check.ok(executable in names, "%s: missing %s" % (path.name, executable))
    check.ok("TERMINAL.md" in names, "%s: missing TERMINAL.md" % path.name)


def verify_terminal_zip(path: Path, executable: str, check: Check) -> None:
    if not path.is_file():
        check.fail("%s: missing" % path.name)
        return
    try:
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
    except zipfile.BadZipFile as exc:
        check.fail("%s: invalid zip (%s)" % (path.name, exc))
        return
    check.ok(executable in names, "%s: missing %s" % (path.name, executable))
    check.ok("TERMINAL.md" in names, "%s: missing TERMINAL.md" % path.name)


def verify_wheel(path: Path, sdk_version: str, check: Check) -> None:
    if not path.is_file():
        check.fail("%s: missing" % path.name)
        return
    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            metadata = next(
                (archive.read(n) for n in names if n.endswith(".dist-info/METADATA")),
                b"",
            )
            entry_points = next(
                (archive.read(n) for n in names if n.endswith(".dist-info/entry_points.txt")),
                b"",
            )
            init_source = next(
                (archive.read(n) for n in names if n.endswith("voidai/__init__.py")),
                b"",
            )
            feature_module = any(n.endswith("voidai/features.py") for n in names)
            quantum_modules = all(
                any(n.endswith("voidai/" + name) for n in names)
                for name in ("quantum.py", "phb_mind.py", "pqc.py")
            )
    except zipfile.BadZipFile as exc:
        check.fail("%s: invalid wheel (%s)" % (path.name, exc))
        return
    text = metadata.decode("utf-8", "replace")
    entry_text = entry_points.decode("utf-8", "replace")
    check.ok("Name: voidai" in text, "%s: wrong package name" % path.name)
    check.ok("Version: %s" % sdk_version in text, "%s: wrong SDK version" % path.name)
    check.ok(feature_module, "%s: missing voidai/features.py" % path.name)
    check.ok(quantum_modules, "%s: missing quantum/phb_mind/pqc modules" % path.name)
    for module in CLI_MODULES:
        check.ok(any(n.endswith(module) for n in names),
                 "%s: missing CLI/SDK module %s" % (path.name, module))
    for entry in CLI_ENTRY_POINTS:
        check.ok(entry in entry_text,
                 "%s: missing console entry point %r" % (path.name, entry))
    version_match = PACKAGE_VERSION.search(init_source.decode("utf-8", "replace"))
    check.ok(bool(version_match) and version_match.group(1) == sdk_version,
             "%s: package __version__ does not match SDK version %s" % (path.name, sdk_version))


def verify_source(path: Path, sdk_version: str, check: Check) -> None:
    if not path.is_file():
        check.fail("%s: missing" % path.name)
        return
    try:
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
            project_text = next(
                (archive.read(n).decode("utf-8", "replace")
                 for n in names if n.endswith("pyproject.toml")),
                "",
            )
            init_text = next(
                (archive.read(n).decode("utf-8", "replace")
                 for n in names if n.endswith("python-src/voidai/__init__.py")),
                "",
            )
    except zipfile.BadZipFile as exc:
        check.fail("%s: invalid source zip (%s)" % (path.name, exc))
        return
    for suffix in (
        "pyproject.toml",
        "docs/FEATURES.md",
        "docs/QUANTUM.md",
        "docs/PQC.md",
        "python-src/voidai/__init__.py",
        "python-src/voidai/cli.py",
        "python-src/voidai/bot_cli.py",
        "python-src/voidai/sdk.py",
        "python-src/voidai/features.py",
        "python-src/voidai/quantum.py",
        "python-src/voidai/phb_mind.py",
        "python-src/voidai/pqc.py",
        "scripts/verify_pq_release.py",
        "android-app/app/src/main/assets/index.html",
        "android-app/bot-app/build.gradle",
        "ios-app/project.yml",
    ):
        check.ok(any(n.endswith(suffix) for n in names),
                 "%s: source archive missing %s" % (path.name, suffix))
    project_version = ""
    if tomllib is not None and project_text:
        try:
            project_version = tomllib.loads(project_text).get("project", {}).get("version", "")
        except tomllib.TOMLDecodeError:
            project_version = ""
    if not project_version:
        match = re.search(r'(?m)^version\s*=\s*"([^"]+)"', project_text)
        project_version = match.group(1) if match else ""
    init_match = PACKAGE_VERSION.search(init_text)
    init_version = init_match.group(1) if init_match else ""
    check.ok(project_version == sdk_version,
             "%s: pyproject version %r does not match SDK version %s" % (
                 path.name, project_version, sdk_version))
    check.ok(init_version == sdk_version,
             "%s: __version__ %r does not match SDK version %s" % (
                 path.name, init_version, sdk_version))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", help="directory containing release assets")
    parser.add_argument("--version", required=True, help="release version, e.g. 1.8.2")
    parser.add_argument("--sdk-version", default="0.7.2", help="Python SDK version")
    args = parser.parse_args()

    root = Path(args.directory)
    check = Check()
    if not root.is_dir():
        print("not a directory: %s" % root, file=sys.stderr)
        return 2

    for name in expected_assets(args.version, args.sdk_version):
        path = root / name
        check.ok(path.is_file(), "missing asset: %s" % name)
        if path.is_file():
            verify_sidecar(path, check)

    markers = ui_markers(args.version)
    if voidasi_naming(args.version):
        terminal_markers = markers + (b"voidaiLaunchTerminal", b"query.get('terminal') === '1'")
        gpt_markers = (b"data-va-tool", b"voidaiSendImage", b"VOIDASI")
        if voidasi_naming_v3(args.version):
            verify_apk(root / ("VOID-AI-%s-release.apk" % args.version),
                       "com.voidai.app", "com.voidai.bot", check, markers)
            verify_ipa(root / ("VOID-AI-%s-unsigned.ipa" % args.version),
                       "com.voidai.app", "VOIDAI", check, markers)
            verify_apk(root / ("VOIDASI.%s.apk" % args.version),
                       "com.voidai.app", "com.voidai.bot", check, markers)
            verify_ipa(root / ("VOIDASI.%s.ipa" % args.version),
                       "com.voidai.app", "VOIDAI", check, markers)
            verify_apk(root / ("VOID-AI-BOT-%s-release.apk" % args.version),
                       "com.voidai.bot", "", check, markers)
            verify_ipa(root / ("VOID-AI-BOT-%s-unsigned.ipa" % args.version),
                       "com.voidai.bot", "VOIDASI BOT", check, markers)
        elif voidasi_naming_v2(args.version):
            verify_apk(root / ("VOID-AI-%s-release.apk" % args.version),
                       "com.voidai.app", "com.voidai.bot", check, markers)
            verify_ipa(root / ("VOID-AI-%s-unsigned.ipa" % args.version),
                       "com.voidai.app", "VOIDAI", check, markers)
            verify_apk(root / ("VOIDASI.%s.apk" % args.version),
                       "com.voidasi.gpt", "com.voidai.app", check, gpt_markers)
            verify_ipa(root / ("VOIDASI.%s.ipa" % args.version),
                       "com.voidasi.gpt", "VOIDASI GPT", check, gpt_markers)
            verify_apk(root / ("VOID-AI-BOT-%s-release.apk" % args.version),
                       "com.voidai.bot", "", check, markers)
            verify_ipa(root / ("VOID-AI-BOT-%s-unsigned.ipa" % args.version),
                       "com.voidai.bot", "VOIDASI BOT", check, markers)
        else:
            verify_apk(root / ("VOIDASI.%s.apk" % args.version),
                       "com.voidai.app", "com.voidai.bot", check, markers)
            verify_ipa(root / ("VOIDASI.%s.ipa" % args.version),
                       "com.voidai.app", "VOIDAI", check, markers)
            verify_apk(root / ("VOIDASI-GPT.%s.apk" % args.version),
                       "com.voidasi.gpt", "com.voidai.app", check, gpt_markers)
            verify_ipa(root / ("VOIDASI-GPT.%s.ipa" % args.version),
                       "com.voidasi.gpt", "VOIDASI GPT", check, gpt_markers)
        verify_apk(root / ("VOIDASI-GPT.%s.apk" % args.version),
                   "com.voidasi.gpt", "com.voidai.app", check, gpt_markers)
        verify_ipa(root / ("VOIDASI-GPT.%s.ipa" % args.version),
                   "com.voidasi.gpt", "VOIDASI GPT", check, gpt_markers)
        verify_apk(root / ("VOIDASI-BOT.%s.apk" % args.version),
                   "com.voidai.bot", "", check, markers)
        verify_ipa(root / ("VOIDASI-BOT.%s.ipa" % args.version),
                   "com.voidai.bot", "VOIDASI BOT", check, markers)
        verify_apk(root / ("VOIDASI-TERMINAL.%s.apk" % args.version),
                   "com.voidai.app", "com.voidai.bot", check, terminal_markers)
        verify_ipa(root / ("VOIDASI-TERMINAL.%s.ipa" % args.version),
                   "com.voidai.app", "VOIDAI TERMINAL", check, terminal_markers)
        verify_desktop_linux(root / "VOIDASI-Desktop-linux-x86_64.tar.gz",
                             "VOIDAI-Desktop", check)
        verify_desktop_linux(root / "VOIDASI-BOT-Desktop-linux-x86_64.tar.gz",
                             "VOIDAI-BOT-Desktop", check)
        verify_desktop_linux(root / "VOIDASI-GPT-Desktop-linux-x86_64.tar.gz",
                             "VOIDASI-GPT-Desktop", check)
        verify_desktop_windows(root / "VOIDASI-Desktop-windows-x86_64.zip",
                               "VOIDAI-Desktop.exe", check)
        verify_desktop_windows(root / "VOIDASI-BOT-Desktop-windows-x86_64.zip",
                               "VOIDAI-BOT-Desktop.exe", check)
        verify_desktop_windows(root / "VOIDASI-GPT-Desktop-windows-x86_64.zip",
                               "VOIDASI-GPT-Desktop.exe", check)
        verify_desktop_macos(root / "VOIDASI-Desktop-macos-x86_64.tar.gz",
                             "VOIDAI-Desktop", "com.voidai.desktop", check)
        verify_desktop_macos(root / "VOIDASI-BOT-Desktop-macos-x86_64.tar.gz",
                             "VOIDAI-BOT-Desktop", "com.voidai.bot.desktop", check)
        verify_desktop_macos(root / "VOIDASI-GPT-Desktop-macos-x86_64.tar.gz",
                             "VOIDASI-GPT-Desktop", "com.voidasi.gpt.desktop", check)
        verify_terminal_tar(root / "VOIDASI-TERMINAL-linux-x86_64.tar.gz",
                            "voidai", check)
        verify_terminal_tar(root / "VOIDASI-TERMINAL-macos-x86_64.tar.gz",
                            "voidai", check)
        verify_terminal_zip(root / "VOIDASI-TERMINAL-windows-x86_64.zip",
                            "voidai.exe", check)
        verify_wheel(root / ("voidai-%s-py3-none-any.whl" % args.sdk_version),
                     args.sdk_version, check)
        verify_source(root / ("VOIDASI.%s-source.zip" % args.version), args.sdk_version, check)
    else:
        verify_apk(root / ("VOID-AI-Odyssey-%s-release.apk" % args.version),
                   "com.voidai.app", "com.voidai.bot", check, markers)
        verify_apk(root / ("VOID-AI-BOT-%s-release.apk" % args.version),
                   "com.voidai.bot", "", check, markers)
        verify_ipa(root / ("VOID-AI-Odyssey-%s-unsigned.ipa" % args.version),
                   "com.voidai.app", "VOIDAI", check, markers)
        verify_ipa(root / ("VOID-AI-BOT-%s-unsigned.ipa" % args.version),
                   "com.voidai.bot", "VOIDASI BOT", check, markers)
        if _version_at_least(args.version, TERMINAL_EDITION_RELEASE):
            terminal_markers = markers + (b"voidaiLaunchTerminal", b"query.get('terminal') === '1'")
            app_terminal, bot_terminal, gpt_apk = terminal_apk_names(args.version)
            verify_apk(root / app_terminal,
                       "com.voidai.app", "com.voidai.bot", check, terminal_markers)
            verify_apk(root / bot_terminal,
                       "com.voidai.bot", "", check, terminal_markers)
            if gpt_apk:
                verify_apk(root / gpt_apk, "com.voidasi.gpt", "com.voidai.app", check,
                           (b"data-va-tool", b"voidaiSendImage", b"VOIDASI"))
            verify_ipa(root / ("VOID-AI-Odyssey-%s-terminal.ipa" % args.version),
                       "com.voidai.app", "VOIDAI TERMINAL", check, terminal_markers)
            verify_ipa(root / ("VOID-AI-BOT-%s-terminal.ipa" % args.version),
                       "com.voidai.bot", "VOIDASI LOGIC TERMINAL", check, terminal_markers)
        verify_desktop_linux(root / "VOIDAI-Desktop-linux-x86_64.tar.gz",
                             "VOIDAI-Desktop", check)
        verify_desktop_linux(root / "VOIDAI-BOT-Desktop-linux-x86_64.tar.gz",
                             "VOIDAI-BOT-Desktop", check)
        verify_desktop_windows(root / "VOIDAI-Desktop-windows-x86_64.zip",
                               "VOIDAI-Desktop.exe", check)
        verify_desktop_windows(root / "VOIDAI-BOT-Desktop-windows-x86_64.zip",
                               "VOIDAI-BOT-Desktop.exe", check)
        verify_desktop_macos(root / "VOIDAI-Desktop-macos-x86_64.tar.gz",
                             "VOIDAI-Desktop", "com.voidai.desktop", check)
        verify_desktop_macos(root / "VOIDAI-BOT-Desktop-macos-x86_64.tar.gz",
                             "VOIDAI-BOT-Desktop", "com.voidai.bot.desktop", check)
        if _version_at_least(args.version, TERMINAL_RELEASE):
            verify_terminal_tar(root / "VOIDAI-Terminal-linux-x86_64.tar.gz",
                                "voidai", check)
            verify_terminal_tar(root / "VOIDAI-BOT-Terminal-linux-x86_64.tar.gz",
                                "voidai-bot", check)
            verify_terminal_tar(root / "VOIDAI-Terminal-macos-x86_64.tar.gz",
                                "voidai", check)
            verify_terminal_tar(root / "VOIDAI-BOT-Terminal-macos-x86_64.tar.gz",
                                "voidai-bot", check)
            verify_terminal_zip(root / "VOIDAI-Terminal-windows-x86_64.zip",
                                "voidai.exe", check)
            verify_terminal_zip(root / "VOIDAI-BOT-Terminal-windows-x86_64.zip",
                                "voidai-bot.exe", check)
        verify_wheel(root / ("voidai-%s-py3-none-any.whl" % args.sdk_version),
                     args.sdk_version, check)
        verify_source(root / ("VOID-AI-Odyssey-%s-source.zip" % args.version), args.sdk_version, check)

    if check.errors:
        print("Release package verification failed (%d checks):" % check.checks)
        for error in check.errors:
            print("  - " + error)
        return 1
    print("Release packages verified: %d checks across %d assets." % (
        check.checks, len(expected_assets(args.version, args.sdk_version))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
