#!/usr/bin/env bash
# Submit the VOIDASI 8B QLoRA build to Hugging Face Jobs.
# The account must have pre-paid Jobs credit. Set CONFIRM=yes to spend it.
set -euo pipefail

: "${HF_TOKEN:?export HF_TOKEN with job.write and repo.write scopes}"
: "${CONFIRM:?set CONFIRM=yes after checking the cost estimate}"

FLAVOR="${FLAVOR:-l40sx1}"
DATASET="${DATASET:-VOIDASI/voidai-production-corpus}"
ADAPTER_REPO="${ADAPTER_REPO:-VOIDASI/voidasi-gpt-8b-adapter}"
MODEL_REPO="${MODEL_REPO:-VOIDASI/voidasi-gpt-8b}"
MAX_STEPS="${MAX_STEPS:-1000}"
EPOCHS="${EPOCHS:-2}"
SEQ="${SEQ:-2048}"
REPO_REF="${REPO_REF:-openhands/unrestrict-benign-prompts}"

if ! command -v hf >/dev/null 2>&1; then
  echo "error: hf CLI not found; install huggingface_hub with the hf entry point" >&2
  exit 1
fi

COMMAND=$(cat <<EOF
set -euo pipefail
git clone --depth 1 --branch ${REPO_REF} https://github.com/jvoidial/void-ai-apk /repo
cd /repo
python -m pip install --upgrade pip
python -m pip install -r training/requirements.txt
python training/train_qlora.py \\
  --base-model Qwen/Qwen3-8B \\
  --train /data/train.jsonl \\
  --val /data/val.jsonl \\
  --output /tmp/voidasi-8b \\
  --epochs ${EPOCHS} \\
  --max-seq-length ${SEQ} \\
  --batch-size 1 \\
  --grad-accum 8 \\
  --max-steps ${MAX_STEPS} \\
  --save-steps 100 \\
  --eval-steps 100 \\
  --hub-model-id ${ADAPTER_REPO} \\
  --hub-public \\
  --merge
python - <<'PY'
from huggingface_hub import HfApi
api = HfApi()
api.create_repo(repo_id="${MODEL_REPO}", private=False, exist_ok=True)
api.upload_folder(
    folder_path="/tmp/voidasi-8b-merged",
    repo_id="${MODEL_REPO}",
    repo_type="model",
    commit_message="Publish VOIDASI GPT 8B QLoRA build",
)
print("published ${MODEL_REPO}")
PY
EOF
)

echo "flavor:  ${FLAVOR}"
echo "dataset: ${DATASET}"
echo "adapter: ${ADAPTER_REPO}"
echo "model:   ${MODEL_REPO}"
echo "steps:   ${MAX_STEPS}, epochs: ${EPOCHS}, seq: ${SEQ}"

hf jobs run \
  --flavor "${FLAVOR}" \
  --name "voidasi-8b-qlora" \
  --timeout 6h \
  --secrets HF_TOKEN \
  -v "hf://datasets/${DATASET}:/data:ro" \
  python:3.12 \
  bash -lc "${COMMAND}"
