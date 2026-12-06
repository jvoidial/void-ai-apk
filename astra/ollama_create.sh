#!/usr/bin/env bash
set -euo pipefail
ollama pull gpt-oss:20b
ollama create voidai-astra -f astra/Modelfile
echo "Run: ollama run voidai-astra"
echo "OpenAI-compatible endpoint: http://localhost:11434/v1"
