#!/usr/bin/env bash
# Bootstrap a VOIDASI compute node on an Ubuntu GPU VM.
# Run inside a clone of this repository. The phone remains the control plane.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! command -v nvidia-smi >/dev/null 2>&1; then
  echo "error: nvidia-smi not found; this host has no NVIDIA driver" >&2
  echo "use a GPU VM with a CUDA image, not a CPU-only virtual machine" >&2
  exit 1
fi

echo "GPU:"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader

if [ -z "${VOIDAI_NODE_TOKEN:-}" ]; then
  echo "error: export VOIDAI_NODE_TOKEN with a long random value first" >&2
  echo "example: export VOIDAI_NODE_TOKEN=\$(python3 -c 'import secrets;print(secrets.token_urlsafe(24))')" >&2
  exit 1
fi

python3 -m pip install --upgrade pip
python3 -m pip install -r training/requirements.txt

echo "starting node on 127.0.0.1:${PORT:-8765}"
echo "tunnel it with: cloudflared tunnel --url http://127.0.0.1:${PORT:-8765}"
exec python3 scripts/compute_node.py --host 127.0.0.1 --port "${PORT:-8765}"
