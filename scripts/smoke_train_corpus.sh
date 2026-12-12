#!/usr/bin/env bash
# Fetch a bounded corpus sample, tokenize it, train the tiny GPT, and evaluate.
# Requires numpy and a CPU torch build.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-/tmp/voidai-corpus-smoke}"
ROWS="${ROWS:-200}"
STEPS="${STEPS:-50}"

mkdir -p "$OUT"

python3 "$ROOT/scripts/fetch_corpus_sample.py" \
  --dataset HuggingFaceFW/fineweb-edu \
  --config sample-10BT \
  --rows "$ROWS" \
  --out "$OUT/corpus.jsonl"

(
  cd "$ROOT/voidai-gpt"
  python3 prepare.py --input "$OUT/corpus.jsonl" --out-dir "$OUT/data"
  python3 train.py \
    --config configs/tiny.json \
    --data-dir "$OUT/data" \
    --out-dir "$OUT/out" \
    --max-steps "$STEPS" \
    --batch-size 4 \
    --eval-interval 25 \
    --eval-iters 2 \
    --log-interval 10
)

python3 "$ROOT/scripts/eval_gpt.py" \
  --ckpt "$OUT/out/ckpt.pt" \
  --tokenizer "$OUT/data/tokenizer.json" \
  --data-dir "$OUT/data"

echo "smoke run complete: $OUT"
