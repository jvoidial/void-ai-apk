#!/usr/bin/env bash
set -euo pipefail

MODEL="${MODEL:-}"
VECTOR="${WEIGHTLESS_STEER_PATH:-}"
ALPHA="${WEIGHTLESS_STEER_ALPHA:-}"
HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8000}"

if [ -z "$MODEL" ] || [ -z "$VECTOR" ]; then
  echo "set MODEL and WEIGHTLESS_STEER_PATH" >&2
  exit 2
fi
if [ ! -f "$VECTOR" ]; then
  echo "GLP vector not found: $VECTOR" >&2
  exit 2
fi

args=(--model "$MODEL" --vector "$VECTOR" --host "$HOST" --port "$PORT")
if [ -n "$ALPHA" ]; then
  args+=(--alpha "$ALPHA")
fi
exec python3 "$(dirname "${BASH_SOURCE[0]}")/serve.py" "${args[@]}"
