#!/usr/bin/env bash
set -euo pipefail
python3 training/eval_local.py \
  --base-url "${BASE_URL:-http://localhost:8000}" \
  --model voidai-astra \
  --prompts training/eval_prompts.jsonl \
  --out astra/out/eval.json
