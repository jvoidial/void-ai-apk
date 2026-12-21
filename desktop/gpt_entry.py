import sys

from voidai_desktop.app import main

args = sys.argv[1:]
if "--version" in args:
    from voidai_desktop import __version__
    print("voidasi-gpt-desktop " + __version__)
    raise SystemExit(0)
if any(arg in ("--check", "--version") for arg in args):
    raise SystemExit(main(["--gpt"] + args))
raise SystemExit(main(["--gpt", "--show"] + args))
