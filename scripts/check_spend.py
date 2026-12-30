#!/usr/bin/env python3
"""Report the credits the hosted models can spend.

    python3 scripts/check_spend.py
    python3 scripts/check_spend.py --min-credits 5

OpenRouter is the only provider in this stack with a usage API, so it is the
only one that can be read here. The rest are listed with the switch that caps
them, because a provider without a budget set is a provider that can bill you
without warning.

`--min-credits` turns the report into a gate: it exits 1 when the remaining
credit on the key drops below the floor.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

CREDITS = "https://openrouter.ai/api/v1/credits"
KEY = "https://openrouter.ai/api/v1/key"

UNQUERYABLE = """\
Not readable from here; set the cap in the provider console:
  Groq          console.groq.com        free tier answers 429 instead of billing
  Cloudflare    dash > Workers AI       usage alerts + a rate limiting rule on the Worker
  Hugging Face  hf.co/settings/billing  Space hardware and Inference Providers
  Supabase      project settings        spend cap on a paid plan; free tier pauses, it does not bill
  GitHub        settings > billing      Actions is free on a public repository"""


def token() -> str:
    return (os.environ.get("OPENROUTER_API_KEY") or "").strip()


def get(url: str) -> dict:
    request = urllib.request.Request(url, headers={
        "Authorization": "Bearer %s" % token(),
        "Accept": "application/json",
    })
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read())


def report() -> dict:
    credits = get(CREDITS).get("data", {})
    key = get(KEY).get("data", {})
    total = float(credits.get("total_credits") or 0)
    used = float(credits.get("total_usage") or 0)
    limit = key.get("limit")
    return {
        "total_credits": total,
        "total_usage": used,
        "remaining": round(total - used, 4),
        "key_label": key.get("label") or "",
        "key_limit": limit,
        "key_usage": key.get("usage"),
        "key_remaining": key.get("limit_remaining"),
        "free_tier": bool(key.get("is_free_tier")),
    }


def summary(data: dict) -> str:
    lines = ["OPENROUTER SPEND: %.4f of %.4f credits used, %.4f remaining" % (
        data["total_usage"], data["total_credits"], data["remaining"])]
    if data["key_limit"] is not None:
        lines.append("  key %r: %.4f of %.4f used, %s remaining" % (
            data["key_label"] or "(unlabelled)",
            float(data["key_usage"] or 0),
            float(data["key_limit"]),
            "%.4f" % float(data["key_remaining"] or 0) if data["key_remaining"] is not None else "unlimited"))
    else:
        lines.append("  key %r has no spend limit; set one in the OpenRouter console" % (
            data["key_label"] or "(unlabelled)"))
    if data["free_tier"]:
        lines.append("  the account is on the free tier")
    lines.append(UNQUERYABLE)
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Report OpenRouter credit use.")
    parser.add_argument("--min-credits", type=float, default=None,
                        help="exit 1 when fewer than this many credits remain")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if not token():
        print("SPEND: OPENROUTER_API_KEY is not set")
        print("  Export the key the Worker uses, then rerun.")
        return 2
    try:
        data = report()
    except urllib.error.HTTPError as error:
        print("SPEND: OpenRouter answered HTTP %d; the key may be revoked" % error.code)
        return 2
    print(json.dumps(data, indent=1) if args.json else summary(data))
    if args.min_credits is not None and data["remaining"] < args.min_credits:
        print("SPEND: %.4f credits remain, below the %.4f floor" % (
            data["remaining"], args.min_credits))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
