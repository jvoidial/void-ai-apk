#!/usr/bin/env bash
# Provision a clean training environment and verify it before spending GPU time.
#
# Usage: scripts/provision_train_env.sh [venv-path]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="${1:-$ROOT/.venv-train}"

echo "==> creating virtual environment at $VENV"
python3 -m venv "$VENV"

echo "==> installing training stack"
"$VENV/bin/pip" install --upgrade pip
"$VENV/bin/pip" install torch transformers peft datasets trl accelerate

echo "==> verifying the environment"
PYTHONPATH="$ROOT/python-src" "$VENV/bin/python" -m voidai train doctor

echo "==> checking the dataset"
PYTHONPATH="$ROOT/python-src" "$VENV/bin/python" -m voidai train check-data || {
  echo "dataset check failed; fix the data before training" >&2
  exit 1
}

echo
echo "ready. plan a run with:"
echo "  PYTHONPATH=$ROOT/python-src $VENV/bin/python -m voidai train plan --params 0.6e9 --gpu h100 --count 8"
echo "start it with:"
echo "  PYTHONPATH=$ROOT/python-src $VENV/bin/python -m voidai train run"
