#!/usr/bin/env python3
"""Build a standalone VOIDAI Desktop executable with PyInstaller."""

import argparse
import hashlib
import os
import platform
import re
import shutil
import subprocess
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
        size = 1024 if sys.platform == "darwin" else 256
        target = BUILD / ("voidai.icns" if sys.platform == "darwin" else "voidai.ico")
        image = Image.open(source).convert("RGBA")
        image.thumbnail((size, size), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (size, size), (4, 8, 12, 255))
        canvas.paste(image, ((size - image.width) // 2, (size - image.height) // 2), image)
        if sys.platform == "darwin":
            canvas.save(target, format="ICNS")
        else:
            canvas.save(target, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
        return target
    except Exception:
        return None


def _app_version():
    try:
        text = (ROOT / "python-src" / "voidai_desktop" / "__init__.py").read_text(encoding="utf-8")
        match = re.search(r'__version__\s*=\s*["\']([^"\']+)["\']', text)
        if match:
            return match.group(1)
    except OSError:
        pass
    return "0.0.0"


def _finalize_macos_bundle(app, display_name="VOIDAI"):
    plist = app / "Contents" / "Info.plist"
    if not plist.is_file():
        return
    try:
        import plistlib
        info = plistlib.loads(plist.read_bytes())
        version = _app_version()
        info.update({
            "CFBundleDisplayName": display_name,
            "CFBundleName": display_name,
            "CFBundleShortVersionString": version,
            "CFBundleVersion": version,
        })
        plist.write_bytes(plistlib.dumps(info, fmt=plistlib.FMT_XML))
    except Exception:
        pass


VARIANTS = {
    "main": ("VOIDAI-Desktop", "entry.py", "com.voidai.desktop", "VOIDAI"),
    "bot": ("VOIDAI-BOT-Desktop", "bot_entry.py", "com.voidai.bot.desktop", "VOIDASI BOT"),
    "gpt": ("VOIDASI-GPT-Desktop", "gpt_entry.py", "com.voidasi.gpt.desktop", "VOIDASI GPT"),
}


def _build(variant="main"):
    try:
        import PyInstaller.__main__
    except ImportError:
        print("PyInstaller is missing; install .[desktop-build]", file=sys.stderr)
        return 2
    if BUILD.exists():
        shutil.rmtree(BUILD)
    DIST.mkdir(parents=True, exist_ok=True)
    data_sep = ";" if os.name == "nt" else ":"
    app_name, entry, bundle_id, display_name = VARIANTS[variant]
    args = [
        str(ROOT / "desktop" / entry),
        "--name", app_name,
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
    if sys.platform == "darwin":
        args.extend([
            "--osx-bundle-identifier", bundle_id,
            "--collect-all", "AppKit",
            "--collect-all", "Foundation",
            "--collect-all", "Quartz",
            "--collect-all", "PyObjCTools",
            "--collect-all", "objc",
        ])
    PyInstaller.__main__.run(args)
    if sys.platform == "darwin":
        app = DIST / (app_name + ".app")
        if app.is_dir():
            _finalize_macos_bundle(app, display_name)
            try:
                subprocess.run(
                    ["codesign", "--force", "--deep", "--sign", "-", str(app)],
                    check=False,
                )
            except OSError:
                pass
    return 0


def _arch():
    machine = platform.machine().lower()
    return "arm64" if machine in ("arm64", "aarch64") else "x86_64"


def _archive_name(variant="main"):
    prefix = VARIANTS[variant][0]
    if sys.platform == "darwin":
        return prefix + "-macos-" + _arch()
    if os.name == "nt":
        return prefix + "-windows-x86_64"
    return prefix + "-linux-x86_64"


def _archive(binary, variant="main"):
    name = _archive_name(variant)
    staging = BUILD / "staging"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    if binary.is_dir():
        shutil.copytree(binary, staging / binary.name, symlinks=True)
    else:
        shutil.copy2(binary, staging / binary.name)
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
                if path.is_dir():
                    for child in path.rglob("*"):
                        archive.write(child, child.relative_to(staging))
                else:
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
    parser.add_argument("--bot", action="store_true", help="build the standalone VOIDASI BOT desktop app")
    parser.add_argument("--gpt", action="store_true", help="build the standalone VOIDASI GPT desktop app")
    args = parser.parse_args(argv)
    variant = "gpt" if args.gpt else ("bot" if args.bot else "main")
    code = _build(variant)
    if code:
        return code
    app_name = VARIANTS[variant][0]
    if sys.platform == "darwin":
        binary = DIST / (app_name + ".app")
        if not binary.is_dir():
            binary = DIST / app_name
    else:
        binary = DIST / (app_name + ".exe" if os.name == "nt" else app_name)
    if not binary.exists():
        print("expected binary not found: %s" % binary, file=sys.stderr)
        return 1
    print("built", binary)
    if args.archive:
        _archive(binary, variant)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
