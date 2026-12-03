#!/usr/bin/env python3
"""Build a standalone VOIDAI Desktop executable with PyInstaller."""

import argparse
import hashlib
import os
import shutil
import sys
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "desktop" / "dist"
BUILD = ROOT / "desktop" / "build"


def _icon():
    source = ROOT / "assets" / "voidai-logo.png"
    if not source.is_file():
        return None
    try:
        from PIL import Image
        BUILD.mkdir(parents=True, exist_ok=True)
        target = BUILD / "voidai.ico"
        image = Image.open(source).convert("RGBA")
        image.thumbnail((256, 256), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (256, 256), (4, 8, 12, 255))
        canvas.paste(image, ((256 - image.width) // 2, (256 - image.height) // 2), image)
        canvas.save(target, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
        return target
    except Exception:
        return None


def _build():
    try:
        import PyInstaller.__main__
    except ImportError:
        print("PyInstaller is missing; install .[desktop-build]", file=sys.stderr)
        return 2
    if BUILD.exists():
        shutil.rmtree(BUILD)
    DIST.mkdir(parents=True, exist_ok=True)
    data_sep = ";" if os.name == "nt" else ":"
    args = [
        str(ROOT / "desktop" / "entry.py"),
        "--name", "VOIDAI-Desktop",
        "--onefile",
        "--windowed",
        "--noconfirm",
        "--clean",
        "--paths", str(ROOT / "python-src"),
        "--add-data", str(ROOT / "assets" / "voidai-logo.png") + data_sep + "assets",
        "--collect-all", "pystray",
        "--collect-all", "pynput",
        "--hidden-import", "PIL._tkinter_finder",
        "--distpath", str(DIST),
        "--workpath", str(BUILD),
        "--specpath", str(BUILD),
    ]
    icon = _icon()
    if icon is not None:
        args.extend(["--icon", str(icon)])
    PyInstaller.__main__.run(args)
    return 0


def _archive(binary):
    name = "VOIDAI-Desktop-windows-x86_64" if os.name == "nt" else "VOIDAI-Desktop-linux-x86_64"
    staging = BUILD / "staging"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    shutil.copy2(binary, staging / (binary.name))
    for name_part in ("README.md", "LICENSE", "LICENSE-GPL-3.0.txt", "LICENSING.md", "THIRD_PARTY_NOTICES.md"):
        source = ROOT / name_part
        if source.is_file():
            shutil.copy2(source, staging / name_part)
    desktop_readme = ROOT / "desktop" / "README.md"
    if desktop_readme.is_file():
        shutil.copy2(desktop_readme, staging / "DESKTOP.md")
    if os.name == "nt":
        target = DIST / (name + ".zip")
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in staging.iterdir():
                archive.write(path, path.name)
    else:
        target = DIST / (name + ".tar.gz")
        with tarfile.open(target, "w:gz") as archive:
            for path in staging.iterdir():
                archive.add(path, arcname=path.name)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    sidecar = target.with_name(target.name + ".sha256")
    sidecar.write_text("%s  %s\n" % (digest, target.name), encoding="utf-8")
    print("built", target)
    print("sha256", digest)
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", action="store_true", help="also create a portable archive and checksum")
    args = parser.parse_args(argv)
    code = _build()
    if code:
        return code
    binary = DIST / ("VOIDAI-Desktop.exe" if os.name == "nt" else "VOIDAI-Desktop")
    if not binary.is_file():
        print("expected binary not found: %s" % binary, file=sys.stderr)
        return 1
    print("built", binary)
    if args.archive:
        _archive(binary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
