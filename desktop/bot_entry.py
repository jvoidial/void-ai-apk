import sys

from voidai_desktop.app import main

args = sys.argv[1:]
if any(arg in ("--check", "--version") for arg in args):
    raise SystemExit(main(["--bot"] + args))
raise SystemExit(main(["--bot", "--show"] + args))
