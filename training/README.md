# VOIDAI model training scaffold

This directory implements the production own-model path: a QLoRA fine-tune of an
Apache-2.0 base served with vLLM. The from-scratch decoder in `voidai-gpt/` is a
CPU smoke test, not the production basis. See
[`docs/OWN_MODEL.md`](../docs/OWN_MODEL.md) for the full plan and
[`training/README.md`](README.md) for the dataset and evaluation steps.

The shortest path is the CLI control surface:

```bash
voidai own-model status
voidai own-model dataset conversations.json --consent --attest-no-closed-model-outputs
voidai own-model train --base astra --run
voidai own-model serve --model-path training/out/voidai-own-model-merged --run
voidai own-model eval --base-url http://localhost:8000 --model voidai-own --run
```

`status` reports the base model, dataset counts, CUDA, training dependencies,
adapter/merged artifacts, vLLM, and the on-device bridge. `train`, `serve`, and
`eval` print the exact command by default; add `--run` on the GPU host.

## 1. Build a dataset

Export conversations you own as JSON or JSONL. Each record can be:

```json
{"messages": [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "Hey."}]}
```

Then:

```bash
python3 training/build_dataset.py conversations.json \
  --out-dir training/data \
  --system-prompt-file astra/system_prompt.txt \
  --facet core_chat \
  --source owned_conversations \
  --license owned \
  --consent \
  --attest-no-closed-model-outputs
```

To match production, pass `--system-prompt-file` with the Worker system prompt
you actually use. Do not train with a different prompt and expect the same
persona at inference.

The script strips common PII and secret shapes, removes duplicates, tags each
record with a facet and provenance, and writes `train.jsonl`, `val.jsonl`, and
`test.jsonl`. Validate the result:

```bash
voidai facets check training/data/train.jsonl --strict
```

For open corpora and a bounded sample fetcher, see
[`docs/COMPUTE_AND_CORPUS.md`](../docs/COMPUTE_AND_CORPUS.md) and
[`training/corpus/README.md`](corpus/README.md).

Run the full data-to-eval smoke path on CPU:

```bash
python3 -m pip install numpy torch --index-url https://download.pytorch.org/whl/cpu
ROWS=200 STEPS=50 scripts/smoke_train_corpus.sh /tmp/voidai-corpus-smoke
```

## 2. Train a QLoRA adapter

Install the training extras on a CUDA machine:

```bash
pip install "unsloth[cu124]" trl transformers datasets peft accelerate bitsandbytes
```

Start with Qwen3-8B:

```bash
python3 training/train_qlora.py \
  --base-model unsloth/Qwen3-8B \
  --train training/data/train.jsonl \
  --val training/data/val.jsonl \
  --output training/out/voidai-phb-8b \
  --epochs 2
```

This is a QLoRA run: rank 16, alpha 32, 4-bit base, assistant-token loss. It
fits on a 24 GB card at max sequence 4096. Expect a few dollars of GPU time for
a small dataset.

## 3. Evaluate

Point the evaluator at any OpenAI-compatible server, including vLLM:

```bash
python3 training/eval_local.py \
  --base-url http://localhost:8000 \
  --model voidai-phb \
  --prompts training/eval_prompts.jsonl \
  --out training/out/eval.json
```

The scorer checks required and forbidden phrases. It is a smoke test, not a
replacement for human review.

## 4. Serve

```bash
vllm serve training/out/voidai-phb-8b-merged \
  --served-model-name voidai-phb \
  --max-model-len 8192
```

Then set `OWN_MODEL_URL` on the Worker. The Worker already routes to an
OpenAI-compatible `/v1/chat/completions` endpoint when that secret exists.

## 5. On-device

The on-device path uses LiteRT-LM with Gemma 4 E2B. See
`docs/OWN_MODEL.md` for the Android/iOS bridge contract and model sizes.

## Licensing

Check the base model licence before shipping. Qwen3 and gpt-oss are Apache 2.0.
Gemma has its own terms. Keep the GPL notices for the app and the model licence
files for the weights.
