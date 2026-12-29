#!/usr/bin/env python3
"""Prove the Hugging Face token may write to the repositories a job touches.

    python3 scripts/check_hf_token.py --repo space:VOIDASI/voidasi-bot
    python3 scripts/check_hf_token.py --repo dataset:VOIDASI/voidai-package

The probe posts a one-byte file to the `preupload` endpoint. That endpoint
reports the upload mode and creates no commit, so a check leaves the repository
untouched.

A token that reads `whoami` can still be refused for writes, and that is the
failure this catches: a revoked or read-only repository secret. The message
names the fix instead of leaving a traceback in the log.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API = "https://huggingface.co/api"
PLURALS = {"space": "spaces", "dataset": "datasets", "model": "models"}
FIX = (
    "Create a token with write access at https://huggingface.co/settings/tokens "
    "and store it as the HF_TOKEN repository secret (Settings -> Secrets and "
    "variables -> Actions). A fine-grained token needs write on the VOIDASI "
    "repositories; a read-only token passes whoami and fails here."
)


def _request(url: str, token: str, payload=None) -> tuple[int, str]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(url, data=data, headers={
        "Authorization": "Bearer %s" % token,
        "Content-Type": "application/json",
    })
    try:
        with urlopen(request, timeout=30) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except HTTPError as error:
        return error.code, error.read().decode("utf-8", "replace")
    except URLError as error:
        return 0, str(error)


def whoami(token: str) -> tuple[int, str]:
    return _request("%s/whoami-v2" % API, token)


def probe(kind: str, repo_id: str, token: str) -> tuple[int, str]:
    plural = PLURALS.get(kind, kind + "s")
    return _request("%s/%s/%s/preupload/main" % (API, plural, repo_id), token, {
        "files": [{"path": ".write-probe", "size": 1, "sample": "AA=="}],
    })


def parse_repo(text: str) -> tuple[str, str]:
    if ":" not in text:
        raise argparse.ArgumentTypeError("use type:id, for example space:VOIDASI/voidasi-bot")
    kind, repo_id = text.split(":", 1)
    if kind not in PLURALS:
        raise argparse.ArgumentTypeError("type must be one of %s" % ", ".join(sorted(PLURALS)))
    return kind, repo_id


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check the Hugging Face write token.")
    parser.add_argument("--repo", action="append", type=parse_repo, required=True,
                        metavar="TYPE:ID", help="space:VOIDASI/name, dataset:VOIDASI/name")
    parser.add_argument("--token-env", default="HF_TOKEN")
    parser.add_argument("--allow-missing", action="store_true",
                        help="a repository that does not exist yet is not a failure")
    args = parser.parse_args(argv)

    token = os.environ.get(args.token_env, "").strip()
    if not token:
        print("HF TOKEN: %s is not set" % args.token_env)
        print("  " + FIX)
        return 2

    status, body = whoami(token)
    if status != 200:
        print("HF TOKEN: %s is not accepted by the Hub (HTTP %d)" % (args.token_env, status))
        print("  " + FIX)
        return 2
    account = "unknown"
    try:
        identity = json.loads(body)
        account = identity.get("name") or "unknown"
        role = ((identity.get("auth") or {}).get("accessToken") or {}).get("role") or "unknown"
    except ValueError:
        role = "unknown"
    print("HF TOKEN: authenticates as %s (%s)" % (account, role))

    failed = 0
    for kind, repo_id in args.repo:
        status, _body = probe(kind, repo_id, token)
        if status == 200:
            print("  PASS %s write access to %s" % (kind, repo_id))
            continue
        failed += 1
        if status in (401, 403):
            print("  FAIL %s %s: no write access (HTTP %d)" % (kind, repo_id, status))
        elif status == 404 and args.allow_missing:
            failed -= 1
            print("  PASS %s %s does not exist yet, so the job will create it" % (kind, repo_id))
        elif status == 404:
            print("  FAIL %s %s: repository not found (HTTP 404), so create it or "
                  "grant the token access" % (kind, repo_id))
        else:
            print("  FAIL %s %s: unexpected HTTP %d" % (kind, repo_id, status))
    if failed:
        print("  " + FIX)
        return 2
    print("  every repository accepts a write")
    return 0


if __name__ == "__main__":
    sys.exit(main())
