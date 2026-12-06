#!/usr/bin/env bash
set -euo pipefail
python3 training/train_qlora.py \
  --base-model unsloth/gpt-oss-20b \
  --train astra/data/train.jsonl \
  --val astra/data/val.jsonl \
  --output astra/out/voidai-astra \
  --epochs 1 \
  --max-seq-length 2048 \
  --batch-size 1 \
  --grad-accum 16 \
  --learning-rate 1e-4 \
  --rank 32 \
  --alpha 64 \
  --merge
