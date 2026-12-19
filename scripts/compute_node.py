#!/usr/bin/env python3
"""Run a VOIDASI compute node on this device.

Termux, a laptop, or a GPU box can all serve the same contract, so the CLI and
the agent drive them the same way. See docs/COMPUTE_NODE.md.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import node_server  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1", help="bind address; keep 127.0.0.1 unless you tunnel")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--workdir", default=str(ROOT))
    parser.add_argument("--token-env", default="VOIDAI_NODE_TOKEN")
    parser.add_argument("--allow-anonymous", action="store_true", help="no bearer token; localhost only")
    args = parser.parse_args(argv)

    token = os.environ.get(args.token_env) or None
    if not token and not args.allow_anonymous:
        raise SystemExit("set %s, or pass --allow-anonymous on a loopback bind" % args.token_env)
    if not token and args.host not in {"127.0.0.1", "localhost", "::1"}:
        raise SystemExit("refusing to bind %s without a token" % args.host)

    server = node_server.make_server(args.host, args.port, token, args.workdir)
    print("voidasi node on http://%s:%d (auth: %s)" % (args.host, args.port, "token" if token else "none"))
    print("kinds: %s" % ", ".join(node_server.KINDS))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
