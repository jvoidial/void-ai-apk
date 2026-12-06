#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
MODEL="${1:-openai/gpt-oss-20b}"
case "$MODEL" in
  openai/gpt-oss-20b|openai/gpt-oss-120b|openai-community/gpt2|EleutherAI/gpt-neo-1.3B|EleutherAI/gpt-j-6b|EleutherAI/gpt-neox-20b)
    ;;
  *)
    echo "Refusing unknown model: $MODEL" >&2
    echo "See voidai-gpt/MODEL_SOURCES.md for the vetted list." >&2
    exit 1
    ;;
esac
DEST="bases/${MODEL//\//__}"
echo "Downloading $MODEL to $DEST"
echo "Check the model card and license before training or redistribution."
huggingface-cli download "$MODEL" --local-dir "$DEST"
