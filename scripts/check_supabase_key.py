#!/usr/bin/env python3
"""Check that a Supabase key is registered for the project it is paired with.

A build bakes SUPABASE_URL and SUPABASE_ANON_KEY into every client, so a key the
project does not know about produces an app that cannot sign anyone in. The
project answers ``Unregistered API key`` for exactly that case, which is worth
catching before an APK ships rather than after.

Exit codes: 0 when the pair works (or only warns), 1 when --strict and the pair
is rejected, 2 when the project cannot be reached at all.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request

DEFAULT_URL = "https://wtyksmoqeehmbcqwedkc.supabase.co"
DEFAULT_KEY = "sb_publishable_uoHfzcpXc3alhci5OpyuZQ_0_uP1G1J"


def probe(url: str, key: str, timeout: float = 15.0) -> tuple[int, str]:
    # /auth/v1/settings is what sign-in itself hits, and unlike the REST root it
    # accepts a publishable key: the REST root wants a secret key on this project.
    request = urllib.request.Request(
        url.rstrip("/") + "/auth/v1/settings",
        headers={"apikey": key, "Authorization": "Bearer " + key},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read(400).decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return error.code, error.read(400).decode("utf-8", "replace")
    except Exception as error:
        return 0, str(error)


def verdict(status: int, body: str) -> tuple[bool, str]:
    if status == 0:
        return False, "the project did not answer: %s" % body
    if "Unregistered API key" in body:
        return False, "the project does not know this key (Unregistered API key)"
    if "Secret API key required" in body:
        return True, "the project knows this key; that endpoint wants a secret one"
    if status == 200:
        return True, "the project accepted the key (HTTP 200)"
    if status == 401:
        return False, "the project rejected the key: %s" % body.strip()[:120]
    return False, "unexpected answer: HTTP %d %s" % (status, body.strip()[:120])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--key", default=DEFAULT_KEY)
    parser.add_argument("--strict", action="store_true", help="fail instead of warn")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    status, body = probe(args.url, args.key)
    ok, message = verdict(status, body)
    if args.json:
        print(json.dumps({"url": args.url, "ok": ok, "status": status, "message": message}))
    else:
        print("%s %s -> %s" % ("OK  " if ok else "FAIL", args.url, message))
    if ok:
        return 0
    if status == 0:
        return 2
    return 1 if args.strict else 0


if __name__ == "__main__":
    sys.exit(main())
