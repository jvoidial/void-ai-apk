#!/usr/bin/env python3
"""Check a built APK before anyone installs it.

Reads the manifest, the signature block, the dex, and the bundled assets of an
APK and holds them against the version in the tree. This cannot launch the app;
it proves the file is a well-formed, correctly versioned, signed package whose
web assets are present. Launching needs a device or an emulator.
"""

from __future__ import annotations

import argparse
import logging
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


PACKAGE_MODULES = {
    "com.voidai.app": "app",
    "com.voidai.bot": "bot-app",
    "com.voidasi.gpt": "voidasi-app",
}


ASSET_PACKAGES = {
    "VOIDASI": "com.voidai.app",
    "VOIDASI-TERMINAL": "com.voidai.app",
    "VOIDASI-BOT": "com.voidai.bot",
    "VOIDASI-GPT": "com.voidasi.gpt",
    "VOID-AI": "com.voidai.app",
    "VOID-AI-BOT": "com.voidai.bot",
}
VOIDASI_MAIN_APP_RELEASE = (1, 8, 66)


def _version_tuple(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", version)[:3])


def package_for_asset(name: str, version: str = "") -> str:
    """Return the package id a release asset name must carry, or "" when unknown."""
    stem = name[:-4] if name.endswith(".apk") else name
    for prefix in ("VOIDASI-TERMINAL", "VOIDASI-BOT", "VOIDASI-GPT", "VOID-AI-BOT", "VOID-AI", "VOIDASI"):
        if stem.startswith(prefix + ".") or stem.startswith(prefix + "-"):
            package = ASSET_PACKAGES[prefix]
            if prefix == "VOIDASI" and _version_tuple(version) and _version_tuple(version) < VOIDASI_MAIN_APP_RELEASE:
                return "com.voidasi.gpt"
            return package
    return ""


def _expected(package: str = "com.voidai.app") -> tuple[str, str]:
    module = PACKAGE_MODULES.get(package, "app")
    text = (ROOT / "android-app" / module / "build.gradle").read_text(encoding="utf-8")
    version = re.search(r'versionName\s+"([^"]+)"', text)
    code = re.search(r"versionCode\s+(\d+)", text)
    return (version.group(1) if version else "", code.group(1) if code else "")


def _download(tag: str, name: str, out: Path) -> Path:
    import urllib.request

    url = "https://github.com/jvoidial/void-ai-apk/releases/download/%s/%s" % (tag, name)
    with urllib.request.urlopen(url, timeout=180) as response, out.open("wb") as handle:
        handle.write(response.read())
    return out


def version_matches(actual: str, expected: str) -> bool:
    """Accept the terminal edition suffix while keeping the base version strict."""
    if not expected:
        return True
    return actual in (expected, expected + "-terminal", expected + "-bot-terminal")


def check(path: Path, expect_version: str = "", expect_code: str = "", expect_package: str = "") -> list[tuple[str, bool, str]]:
    results: list[tuple[str, bool, str]] = []

    def record(name: str, ok: bool, detail: str = "") -> None:
        results.append((name, bool(ok), detail))

    with zipfile.ZipFile(path) as archive:
        bad = archive.testzip()
        record("zip integrity", bad is None, bad or "%d entries" % len(archive.namelist()))
        names = set(archive.namelist())
        record("classes.dex", any(n.startswith("classes") and n.endswith(".dex") for n in names))
        index = "assets/index.html"
        size = archive.getinfo(index).file_size if index in names else 0
        record("bundled UI", size > 100_000, "%s %d bytes" % (index, size))

    try:
        from androguard.core.apk import APK
    except ImportError:
        record("androguard", False, "install it: python3 -m pip install androguard")
        return results

    logging.getLogger("androguard").setLevel(logging.ERROR)
    logging.getLogger("asn1crypto").setLevel(logging.ERROR)
    try:
        apk = APK(str(path))
        package = apk.get_package()
        version = apk.get_androidversion_name() or ""
        code = apk.get_androidversion_code() or ""
        min_sdk = apk.get_min_sdk_version()
        main_activity = apk.get_main_activity()
        signed = (apk.is_signed_v1(), apk.is_signed_v2(), apk.is_signed_v3())
        certificates = apk.get_certificates()
    except Exception as exc:
        record("manifest", False, "unreadable: %s" % type(exc).__name__)
        return results

    if not expect_package:
        expect_package = package
    tree_version, tree_code = _expected(expect_package)
    expect_version = expect_version or tree_version
    if not expect_code and version_matches(tree_version, expect_version):
        expect_code = tree_code

    record("package", package == expect_package, package)
    record("version", version_matches(version, expect_version),
           "%s (tree %s)" % (version, expect_version or "?"))
    record("version code", not expect_code or str(code) == str(expect_code),
           "%s (tree %s)" % (code, expect_code or "?"))
    record("minSdk", min_sdk is not None and int(min_sdk) >= 26, "minSdk %s" % min_sdk)
    record("signature", signed[1], "v1=%s v2=%s v3=%s" % signed)
    if certificates:
        subject = str(certificates[0].subject.native)
        record("certificate", "VOIDAI" in subject, subject)
    else:
        record("certificate", False, "no certificate")
    record("launcher activity", bool(main_activity), main_activity or "")
    return results


def _asset_name(version: str) -> str:
    parts = tuple(int(part) for part in re.findall(r"\d+", version)[:3])
    if parts >= (1, 8, 63):
        return "VOIDASI.%s.apk" % version
    return "VOID-AI-Odyssey-%s-release.apk" % version


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a built APK")
    parser.add_argument("apk", nargs="?", help="path to the APK")
    parser.add_argument("--tag", default="", help="download the APK from this release tag instead")
    parser.add_argument("--name", default="", help="release asset name; defaults to the naming for the version")
    parser.add_argument("--expect-version", default="")
    parser.add_argument("--expect-code", default="")
    parser.add_argument("--expect-package", default="", help="package id; defaults to the APK's own package")
    args = parser.parse_args(argv)

    expect_version = args.expect_version
    expect_code = args.expect_code

    path = Path(args.apk) if args.apk else None
    if path is None and args.tag:
        # A smoke check of the latest published release may run while the next
        # release is in flight; check the published version, not the tree version.
        tag_version = str(args.tag).lstrip("v")
        if not expect_version:
            expect_version = tag_version
        if not expect_code:
            expect_code = ""
        name = args.name or _asset_name(expect_version)
        if not args.expect_package:
            args.expect_package = package_for_asset(name, expect_version)
        target = Path("/tmp") / name.format(version=expect_version)
        path = _download(args.tag, target.name, target)
    if path is None or not path.is_file():
        print("error: give an APK path or --tag", file=sys.stderr)
        return 1

    results = check(path, expect_version, expect_code, args.expect_package)
    print("APK: %s" % path)
    for name, ok, detail in results:
        print("  %-18s %s  %s" % (name, "PASS" if ok else "FAIL", detail))
    failed = [name for name, ok, _ in results if not ok]
    print("  %s" % ("all %d checks pass" % len(results) if not failed
                    else "%d of %d checks failed" % (len(failed), len(results))))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
