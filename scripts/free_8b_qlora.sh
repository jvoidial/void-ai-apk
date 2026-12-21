#!/usr/bin/env bash
# Run the 8B QLoRA path on a free or low-cost single GPU.
#
# This is the Qwen3-8B adapter recipe, not a from-scratch 8B pretrain. It uses
# 4-bit weights, short sequences, checkpointing, and resume support so a free
# 16 GB T4 session can be stopped and continued. Set MERGE=1 only on a 24 GB+
# GPU; a 16 GB card should publish the adapter and serve it with the base model.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# Unsloth uses one GPU; selecting the first visible T4 avoids DataParallel overhead.
export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-0}"

if [ -z "${OUT:-}" ]; then
  if [ -d /kaggle/working ]; then
    OUT=/kaggle/working/voidai-astra-free
  elif [ -d /content ]; then
    OUT=/content/voidai-astra-free
  else
    OUT=dist/voidai-astra-free
  fi
fi

TRAIN="${TRAIN:-astra/data/train.jsonl}"
VAL="${VAL:-astra/data/val.jsonl}"
BASE_MODEL="${BASE_MODEL:-Qwen/Qwen3-8B}"
STEPS="${STEPS:-300}"
EPOCHS="${EPOCHS:-1}"
SAVE_STEPS="${SAVE_STEPS:-25}"
EVAL_STEPS="${EVAL_STEPS:-50}"
GRAD_ACCUM="${GRAD_ACCUM:-16}"
BATCH_SIZE="${BATCH_SIZE:-1}"
RANK="${RANK:-32}"
ALPHA="${ALPHA:-64}"
LR="${LR:-1e-4}"
RESUME="${RESUME:-auto}"
HUB_MODEL_ID="${HUB_MODEL_ID:-}"
SYNC_FROM_HUB="${SYNC_FROM_HUB:-0}"

if [ "${DRY_RUN:-0}" != "1" ] && ! command -v nvidia-smi >/dev/null 2>&1; then
  echo "error: nvidia-smi is required; run this on a CUDA host" >&2
  exit 2
fi

if [ "$SYNC_FROM_HUB" = "1" ]; then
  if [ -z "$HUB_MODEL_ID" ]; then
    echo "error: SYNC_FROM_HUB=1 needs HUB_MODEL_ID" >&2
    exit 2
  fi
  mkdir -p "$OUT"
  if ! python3 scripts/sync_hf_checkpoints.py --repo-id "$HUB_MODEL_ID" --out "$OUT"; then
    echo "warning: could not restore Hugging Face checkpoints; starting fresh" >&2
  fi
fi

if [ ! -f "$TRAIN" ] || [ ! -f "$VAL" ]; then
  echo "training splits missing; building the seed set first" >&2
  python3 scripts/astra_seed_data.py --out astra/data/seed_conversations.jsonl
  python3 training/build_dataset.py \
    astra/data/seed_conversations.jsonl \
    --system-prompt-file astra/system_prompt.txt \
    --out-dir astra/data
fi

SEQ="${SEQ:-}"
if [ -z "$SEQ" ]; then
  if [ "${DRY_RUN:-0}" = "1" ]; then
    SEQ=768
  else
    VRAM_MIB="$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -n 1 | tr -d ' ')"
    if [ "$VRAM_MIB" -le 17000 ]; then
      SEQ=768
    elif [ "$VRAM_MIB" -le 26000 ]; then
      SEQ=1536
    elif [ "$VRAM_MIB" -le 50000 ]; then
      SEQ=2048
    else
      SEQ=4096
    fi
  fi
fi

EXTRA=()
if [ "${DRY_RUN:-0}" = "1" ]; then
  EXTRA+=(--dry-run)
fi
if [ "$RESUME" != "" ]; then
  EXTRA+=(--resume-from-checkpoint "$RESUME")
fi
if [ "${MERGE:-0}" = "1" ]; then
  EXTRA+=(--merge)
elif [ "${DRY_RUN:-0}" != "1" ]; then
  echo "MERGE is off; the adapter will be saved without merged 16-bit weights."
fi

echo "output: $OUT"
python3 training/train_qlora.py \
  --base-model "$BASE_MODEL" \
  --train "$TRAIN" \
  --val "$VAL" \
  --output "$OUT" \
  --epochs "$EPOCHS" \
  --max-steps "$STEPS" \
  --max-seq-length "$SEQ" \
  --batch-size "$BATCH_SIZE" \
  --grad-accum "$GRAD_ACCUM" \
  --learning-rate "$LR" \
  --rank "$RANK" \
  --alpha "$ALPHA" \
  --save-steps "$SAVE_STEPS" \
  --eval-steps "$EVAL_STEPS" \
  --save-total-limit 2 \
  ${HUB_MODEL_ID:+--hub-model-id "$HUB_MODEL_ID"} \
  "${EXTRA[@]}"

echo "adapter: $OUT"
echo "resume with: RESUME=auto OUT=$OUT bash scripts/free_8b_qlora.sh"
