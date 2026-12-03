#!/usr/bin/env python3
"""Verify that VOIDAI's managed TLS endpoints negotiate hybrid PQ key exchange.

This checks the transport only. It does not claim application-level PQC.
Requires OpenSSL 3.5+ (the first release with X25519MLKEM768).
"""

import argparse
import shutil
import subprocess
import sys

DEFAULT_HOSTS = (
    "void-ai-proxy.jacoboliverrevellangel.workers.dev",
    "wtyksmoqeehmbcqwedkc.supabase.co",
)
GROUP = "X25519MLKEM768"


def check_host(host, port=443, timeout=20):
    command = [
        "openssl", "s_client",
        "-connect", f"{host}:{port}",
        "-servername", host,
        "-groups", GROUP,
        "-brief",
    ]
    try:
        result = subprocess.run(
            command, input="", capture_output=True, text=True, timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)
    output = result.stdout + result.stderr
    negotiated = f"Negotiated TLS1.3 group: {GROUP}" in output
    verified = "Verification: OK" in output
    if result.returncode != 0 or not negotiated or not verified:
        return False, output.strip()
    return True, "TLS 1.3, certificate verified, hybrid group negotiated"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hosts", nargs="*", default=list(DEFAULT_HOSTS))
    parser.add_argument("--port", type=int, default=443)
    args = parser.parse_args(argv)

    if not shutil.which("openssl"):
        print("openssl not found; OpenSSL 3.5+ is required", file=sys.stderr)
        return 2

    failures = 0
    for host in args.hosts:
        ok, detail = check_host(host, args.port)
        print(("PASS " if ok else "FAIL ") + host + ": " + detail)
        failures += 0 if ok else 1
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
