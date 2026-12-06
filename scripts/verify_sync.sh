#!/usr/bin/env bash
set -euo pipefail
URL="${1:-https://void-ai-proxy.jacoboliverrevellangel.workers.dev/sync/status}"
curl -sS --max-time 20 "$URL" | python3 -m json.tool
