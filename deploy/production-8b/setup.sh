#!/usr/bin/env bash
set -euo pipefail

# Pin the GLP runtime reference so a serve host is reproducible.
WEIGHTLESS_REF="${WEIGHTLESS_REF:-0a86fcf9b29484c726f3b4eea37422cce65ca645}"
ROOT="${ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
VENDOR="${VENDOR:-$ROOT/third_party/weightless}"

python3 -m pip install --upgrade pip
python3 -m pip install "vllm>=0.10" "huggingface_hub"

if [ ! -d "$VENDOR/.git" ]; then
  git clone https://github.com/msuiche/weightless.git "$VENDOR"
fi
git -C "$VENDOR" fetch --depth 1 origin "$WEIGHTLESS_REF"
git -C "$VENDOR" checkout --detach "$WEIGHTLESS_REF"

# The runtime plugin applies GLP vectors to vLLM without rewriting weights.
python3 -m pip install "$VENDOR/plugins/vllm"
echo "GLP runtime installed from weightless $WEIGHTLESS_REF"
