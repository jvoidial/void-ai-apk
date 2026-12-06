#!/usr/bin/env bash
set -euo pipefail
MODEL="${1:-astra/out/voidai-astra-merged}"
vllm serve "$MODEL" \
  --served-model-name voidai-astra \
  --max-model-len 8192 \
  --gpu-memory-utilization 0.90
