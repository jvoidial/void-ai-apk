#!/usr/bin/env bash
# Build full GPT and Astra weights on a CUDA host, then upload them to Hugging Face.
# Run from the repository root on the GPU machine.
set -euo pipefail

required=(
  HF_TOKEN
  GPT_HF_REPO
  ASTRA_HF_REPO
  GPT_DATA
  ASTRA_DATA
)
for name in "${required[@]}"; do
  if [ -z "${!name:-}" ]; then
    echo "missing required environment variable: $name" >&2
    exit 2
  fi
done

if ! command -v nvidia-smi >/dev/null 2>&1; then
  echo "nvidia-smi is required; this is not a CUDA host" >&2
  exit 2
fi
nvidia-smi

python3 -m pip install --upgrade pip
python3 -m pip install -r training/requirements.txt
python3 -m pip install numpy huggingface_hub

GPT_MODE="${GPT_MODE:-base}"
ASTRA_BASE="${ASTRA_BASE:-unsloth/gpt-oss-20b}"
ASTRA_EPOCHS="${ASTRA_EPOCHS:-1}"
OUT_DIR="${OUT_DIR:-dist/cloud}"

python3 scripts/voidai_gpt_build.py \
  --mode "$GPT_MODE" \
  --data "$GPT_DATA" \
  --out-dir "$OUT_DIR/gpt"

GPT_DIR="$(cat "$OUT_DIR/gpt/model-dir.txt")"
python3 scripts/hf_publish.py \
  --model-dir "$GPT_DIR" \
  --repo-id "$GPT_HF_REPO" \
  --message "VOIDAI GPT cloud build"

python3 scripts/astra_full_build.py \
  --mode qlora \
  --skip-scan \
  --qlora-base "$ASTRA_BASE" \
  --qlora-epochs "$ASTRA_EPOCHS" \
  --data "$ASTRA_DATA" \
  --out-dir "$OUT_DIR/astra"

python3 scripts/hf_publish.py \
  --model-dir "$OUT_DIR/astra/qlora/adapter-merged" \
  --repo-id "$ASTRA_HF_REPO" \
  --message "VOIDAI Astra cloud build"

mkdir -p "$OUT_DIR/release"
cat > "$OUT_DIR/release/CLOUD_BUILD.md" <<EOF
# VOIDAI cloud model build

- GPT repo: https://huggingface.co/$GPT_HF_REPO
- Astra repo: https://huggingface.co/$ASTRA_HF_REPO
- GPT mode: \`$GPT_MODE\`
- Astra base: \`$ASTRA_BASE\`
- Astra epochs: \`$ASTRA_EPOCHS\`

Weights were uploaded to Hugging Face. The custom GPT checkpoint is not
TGI-compatible. The Astra artifact is a merged Transformers checkpoint.
EOF

echo "wrote $OUT_DIR/release/CLOUD_BUILD.md"
