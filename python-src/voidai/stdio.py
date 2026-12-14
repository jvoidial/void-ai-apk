"""Console stream setup shared by the terminal entry points."""

import sys


def configure_stdio():
    """Use UTF-8 for redirected stdout/stderr so symbolic output works on Windows."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
