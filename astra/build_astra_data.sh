#!/usr/bin/env bash
set -euo pipefail
INPUT="${1:?usage: build_astra_data.sh conversations.json}"
python3 training/build_dataset.py "$INPUT" \
  --system-prompt-file astra/system_prompt.txt \
  --out-dir astra/data
