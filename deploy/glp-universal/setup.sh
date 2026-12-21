#!/usr/bin/env bash
set -euo pipefail

ROOT="${ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
VENDOR="${VENDOR:-$ROOT/third_party/weightless}"
PIN="${WEIGHTLESS_REF:-0a86fcf9b29484c726f3b4eea37422cce65ca645}"

python3 -m pip install --upgrade pip
python3 -m pip install "torch" "transformers" "accelerate" "safetensors" "gguf" "huggingface_hub"

if [ ! -d "$VENDOR/.git" ]; then
  git clone https://github.com/msuiche/weightless.git "$VENDOR"
fi
git -C "$VENDOR" fetch --depth 1 origin "$PIN"
git -C "$VENDOR" checkout --detach "$PIN"
echo "Universal GLP stack ready. Producer: $VENDOR/tools/captain-vector/captain_vector.py"
