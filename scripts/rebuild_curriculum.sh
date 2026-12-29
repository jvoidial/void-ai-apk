#!/usr/bin/env bash
# Rebuild the training corpus from committed inputs, then publish it.
#
# The published dataset used to be unmatchable: it was assembled across sessions
# from scratch directories, so a fresh clone could not reproduce it and the Hub
# and the repository drifted apart. The reviewed corpus is now a committed input,
# and this is the only supported way to produce the splits that get published.
#
#   bash scripts/rebuild_curriculum.sh            # build to training/data/v2
#   bash scripts/rebuild_curriculum.sh --publish  # build, then upload to the Hub
#   bash scripts/rebuild_curriculum.sh --check    # build, then report Hub drift
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

OUT="${OUT:-training/data/v2}"
EXTENSION="${EXTENSION:-training/data/curriculum-extension.jsonl}"
REVIEWED="${REVIEWED:-training/data/reviewed/corpus.jsonl}"
REPO_ID="${REPO_ID:-VOIDASI/voidasi-curriculum}"

if [ ! -f "$REVIEWED" ]; then
  echo "error: missing reviewed corpus at $REVIEWED" >&2
  exit 2
fi

echo "== generate the curriculum facets"
python3 scripts/build_curriculum.py --out "$EXTENSION"

echo "== assemble, deduplicate, split"
python3 scripts/build_v2_dataset.py \
  --source "$REVIEWED" \
  --source "$EXTENSION" \
  --out-dir "$OUT"

case "${1:-}" in
  --publish)
    echo "== publish to $REPO_ID"
    python3 scripts/publish_curriculum.py --from-dir "$OUT" --publish --repo "$REPO_ID"
    ;;
  --check)
    echo "== compare with $REPO_ID"
    python3 scripts/publish_curriculum.py --from-dir "$OUT" --check --repo "$REPO_ID"
    ;;
  "")
    echo "built to $OUT; pass --publish or --check to talk to the Hub"
    ;;
  *)
    echo "unknown option: $1" >&2
    exit 2
    ;;
esac
