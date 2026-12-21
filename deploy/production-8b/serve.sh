#!/usr/bin/env bash
set -euo pipefail

MODEL="${MODEL:-VOIDASI/voidasi-astra-8b}"
VECTOR="${WEIGHTLESS_STEER_PATH:-}"
PORT="${PORT:-8000}"
TP="${TP:-1}"
MAX_LEN="${MAX_LEN:-8192}"
GPU_UTIL="${GPU_UTIL:-0.90}"

if [ -z "$VECTOR" ]; then
  echo "WEIGHTLESS_STEER_PATH must point to a GLP .gguf vector." >&2
  exit 2
fi
if [ ! -f "$VECTOR" ]; then
  echo "GLP vector not found: $VECTOR" >&2
  exit 2
fi

# Fail closed before the model loads. `voidai glp validate` is stdlib-only.
if command -v voidai >/dev/null 2>&1; then
  voidai glp validate "$VECTOR"
else
  echo "warning: voidai is not on PATH; install the SDK to preflight the vector." >&2
fi

export WEIGHTLESS_STEER_PATH="$VECTOR"
# Alpha stays a serve-time parameter; never bake it into the vector.
if [ -n "${WEIGHTLESS_STEER_ALPHA:-}" ]; then
  export WEIGHTLESS_STEER_ALPHA
fi

exec python3 -m vllm.entrypoints.openai.api_server \
  --model "$MODEL" \
  --host 0.0.0.0 \
  --port "$PORT" \
  --tensor-parallel-size "$TP" \
  --max-model-len "$MAX_LEN" \
  --gpu-memory-utilization "$GPU_UTIL"
