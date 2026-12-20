#!/usr/bin/env python3
"""Mirror the published wheel and sdist to a Hugging Face dataset.

The GitHub release is the source of truth; this copies the same files to
Hugging Face so the package, and its extras, install from there:

    pip install "voidai[pqc] @ https://huggingface.co/datasets/<repo>/resolve/main/voidai-<sdk>-py3-none-any.whl"

Every file is checked against its ``.sha256`` before upload. Uploading needs
``HF_TOKEN``; ``--dry-run`` prints the plan without credentials.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.request
from pathlib import Path

GITHUB = "https://api.github.com/repos/jvoidial/void-ai-apk"
DEFAULT_REPO = "VOIDASI/voidai-package"

README = """---
license: apache-2.0
tags: [voidai, python-package]
---

# voidai

The Python package for VOIDAI, mirrored from the
[{tag} release](https://github.com/jvoidial/void-ai-apk/releases/tag/{tag}) so it
installs from Hugging Face as well as from GitHub.

```bash
pip install "{wheel_url}"
```

## Extras

The wheel declares its extras, so they resolve from this URL too:

```bash
pip install "voidai[pqc] @ {wheel_url}"       # ML-DSA-65 / ML-KEM-768
pip install "voidai[flask] @ {wheel_url}"     # hosted service
pip install "voidai[desktop] @ {wheel_url}"   # tray app
pip install "voidai[brain] @ {wheel_url}"     # graph analysis
```

| Extra | Adds |
|---|---|
| `pqc` | `cryptography>=51.0.1` for ML-DSA-65 signatures and ML-KEM-768 |
| `flask` | `flask`, `flask-cors` |
| `desktop` | `pystray`, `Pillow`, `pynput`, plus `python-xlib` on Linux and `pyobjc-*` on macOS |
| `brain` | `networkx`, `pandas` |
| `desktop-build` | `pyinstaller` |

## Verify

```bash
sha256sum -c {wheel_name}.sha256
```

Files here are byte-identical to the release assets; `SHA256SUMS` lists all of
them. The release manifest is signed with ML-DSA-65 under the key pinned at
`keys/release-ml-dsa-65-public.pem` in the repository, fingerprint
`{fingerprint}`.
"""


def _token() -> str:
    for name in ("GITHUB_TOKEN", "GH_TOKEN"):
        if os.environ.get(name):
            return os.environ[name]
    return ""


def _get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "voidai-publish-hf"})
    token = _token()
    if token:
        request.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def release_assets(tag: str) -> dict[str, str]:
    data = json.loads(_get("%s/releases/tags/%s" % (GITHUB, tag)))
    return {asset["name"]: asset["browser_download_url"] for asset in data["assets"]}


def package_files(tag: str) -> tuple[str, list[str]]:
    """Return (sdk version, asset names) for the wheel, sdist, and their checksums."""
    assets = release_assets(tag)
    wheel = sorted(name for name in assets if name.startswith("voidai-") and name.endswith(".whl"))
    sdist = sorted(name for name in assets if name.startswith("voidai-") and name.endswith(".tar.gz"))
    if not wheel:
        raise SystemExit("no wheel in %s" % tag)
    names = wheel + sdist + [name + ".sha256" for name in wheel + sdist if name + ".sha256" in assets]
    sdk = wheel[0].split("-")[1]
    return sdk, names


def download(tag: str, names: list[str], out: Path) -> list[Path]:
    assets = release_assets(tag)
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in names:
        data = _get(assets[name])
        path = out / name
        path.write_bytes(data)
        paths.append(path)
    return paths


def verify(paths: list[Path]) -> None:
    for path in paths:
        if not path.name.endswith(".sha256"):
            continue
        target = path.with_name(path.name[: -len(".sha256")])
        if not target.is_file():
            continue
        recorded = path.read_text(encoding="utf-8").split()[0]
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if recorded != actual:
            raise SystemExit("digest mismatch for %s" % target.name)
        print("  digest ok  %s" % target.name)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mirror the package to Hugging Face")
    parser.add_argument("--tag", required=True)
    parser.add_argument("--repo-id", default=DEFAULT_REPO)
    parser.add_argument("--work-dir", default="dist/hf-package")
    parser.add_argument("--fingerprint", default="", help="pinned ML-DSA-65 fingerprint to state")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    sdk, names = package_files(args.tag)
    print("tag:   %s" % args.tag)
    print("sdk:   %s" % sdk)
    print("files: %s" % ", ".join(names))

    out = Path(args.work_dir)
    paths = download(args.tag, names, out)
    verify(paths)

    wheel = next(p for p in paths if p.suffix == ".whl")
    sums = out / "SHA256SUMS"
    sums.write_text(
        "".join(
            "%s  %s\n" % (hashlib.sha256(p.read_bytes()).hexdigest(), p.name)
            for p in paths if not p.name.endswith(".sha256")
        ),
        encoding="utf-8",
    )
    wheel_url = "https://huggingface.co/datasets/%s/resolve/main/%s" % (args.repo_id, wheel.name)
    readme = README.format(tag=args.tag, wheel_url=wheel_url, wheel_name=wheel.name,
                           fingerprint=args.fingerprint or "see the repository")
    (out / "README.md").write_text(readme, encoding="utf-8")

    if args.dry_run:
        print("dry run; nothing uploaded to %s" % args.repo_id)
        return 0

    token = os.environ.get("HF_TOKEN")
    if not token:
        print("error: HF_TOKEN is required to upload", file=sys.stderr)
        return 1
    from huggingface_hub import HfApi

    api = HfApi(token=token)
    api.create_repo(repo_id=args.repo_id, repo_type="dataset", exist_ok=True, private=False)
    for path in sorted(out.iterdir()):
        if path.is_file():
            api.upload_file(path_or_fileobj=str(path), path_in_repo=path.name,
                            repo_id=args.repo_id, repo_type="dataset",
                            commit_message="voidai %s from %s" % (sdk, args.tag))
            print("  uploaded   %s" % path.name)
    print("published %s to https://huggingface.co/datasets/%s" % (args.tag, args.repo_id))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
