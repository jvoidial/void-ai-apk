"""Resolve bundled desktop assets in source and PyInstaller builds."""

import sys
from pathlib import Path


def asset_path(name):
    roots = []
    frozen_root = getattr(sys, "_MEIPASS", None)
    if frozen_root:
        roots.append(Path(frozen_root) / "assets")
    roots.append(Path(__file__).resolve().parents[2] / "assets")
    roots.append(Path(__file__).resolve().parent / "assets")
    for root in roots:
        candidate = root / name
        if candidate.is_file():
            return candidate
    return roots[0] / name
