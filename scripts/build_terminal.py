#!/usr/bin/env python3
"""Build standalone VOIDAI terminal executables with PyInstaller."""

import argparse
import hashlib
import os
import platform
import shutil
import sys
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "terminal" / "dist"
BUILD = ROOT / "terminal" / "build"

APPS = {
    "voidai": ("voidai.cli", "VOIDAI-Terminal"),
    "voidai-bot": ("voidai.bot_cli", "VOIDAI-BOT-Terminal"),
}

DOCS = (
    ("README.md", "README.md"),
    ("LICENSE", "LICENSE"),
    ("LICENSE-GPL-3.0.txt", "LICENSE-GPL-3.0.txt"),
    ("LICENSING.md", "LICENSING.md"),
    ("THIRD_PARTY_NOTICES.md", "THIRD_PARTY_NOTICES.md"),
    ("terminal/README.md", "TERMINAL.md"),
    ("docs/CLI.md", "CLI.md"),
    ("docs/BOT.md", "BOT.md"),
)


def _arch():
    machine = platform.machine().lower()
    return "arm64" if machine in ("arm64", "aarch64") else "x86_64"


def _platform_name():
    if sys.platform == "darwin":
        return "macos-" + _arch()
    if os.name == "nt":
        return "windows-x86_64"
    return "linux-x86_64"


def _entry_script(name, module):
    path = BUILD / ("%s_entry.py" % name.replace("-", "_"))
    path.write_text(
        "from %s import main\n\nif __name__ == '__main__':\n    raise SystemExit(main())\n" % module,
        encoding="utf-8",
    )
    return path


def _build(name, module):
    try:
        import PyInstaller.__main__
    except ImportError:
        print("PyInstaller is missing; install .[desktop-build]", file=sys.stderr)
        return 2
    BUILD.mkdir(parents=True, exist_ok=True)
    DIST.mkdir(parents=True, exist_ok=True)
    work = BUILD / (name + "-work")
    if work.exists():
        shutil.rmtree(work)
    args = [
        str(_entry_script(name, module)),
        "--name", name,
        "--onefile",
        "--console",
        "--noconfirm",
        "--clean",
        "--paths", str(ROOT / "python-src"),
        "--collect-all", "voidai",
        "--distpath", str(DIST),
        "--workpath", str(work),
        "--specpath", str(BUILD),
    ]
    PyInstaller.__main__.run(args)
    binary = DIST / (name + (".exe" if os.name == "nt" else ""))
    if not binary.is_file():
        print("expected binary not found: %s" % binary, file=sys.stderr)
        return 1
    print("built", binary)
    return 0


def _archive(binary, prefix):
    platform_name = _platform_name()
    name = "%s-%s" % (prefix, platform_name)
    staging = BUILD / "staging" / name
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    shutil.copy2(binary, staging / binary.name)
    for source_name, target_name in DOCS:
        source = ROOT / source_name
        if source.is_file():
            shutil.copy2(source, staging / target_name)
    if os.name == "nt":
        target = DIST / (name + ".zip")
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in staging.rglob("*"):
                if path.is_file():
                    archive.write(path, path.relative_to(staging).as_posix())
    else:
        target = DIST / (name + ".tar.gz")
        with tarfile.open(target, "w:gz") as archive:
            for path in staging.iterdir():
                archive.add(path, arcname=path.name)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    sidecar = target.with_name(target.name + ".sha256")
    sidecar.write_text("%s  %s\n" % (digest, target.name), encoding="utf-8")
    print("archived", target)
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", action="store_true", help="also create portable archives and checksums")
    args = parser.parse_args(argv)

    for name, (module, prefix) in APPS.items():
        code = _build(name, module)
        if code:
            return code
        if args.archive:
            binary = DIST / (name + (".exe" if os.name == "nt" else ""))
            _archive(binary, prefix)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
