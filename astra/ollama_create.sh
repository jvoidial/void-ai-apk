#!/usr/bin/env bash
set -euo pipefail
ollama pull qwen3:8b
ollama create voidai-astra -f astra/Modelfile
echo "Run: ollama run voidai-astra"
echo "OpenAI-compatible endpoint: http://localhost:11434/v1"
