# CPU LoRA runs, 2026-12-29

Two adapters were trained on this machine, with no GPU, to prove the lane works
and to find out what the curriculum data does to a 0.6B base. Both are honest
experiments. Neither ships as the default model.

## What was run

| | v2 | v3 |
| --- | --- | --- |
| base | `Qwen/Qwen3-0.6B` | same |
| data | 52 rows: 17 coherence-curriculum + 35 astra-seed | same |
| rank / alpha | 16 / 32 | 8 / 16 |
| learning rate | 3e-4 | 1e-4 |
| steps | 40 | 12 |
| final loss | 1.154 | 1.839 |
| wall clock | 657 s | 150 s |
| trainable params | 10,092,544 (1.67%) | 5,046,272 |

Data came through the datasets-server rows API, because the dataset repos answer
401 to a direct download even with the owner's token. `scripts/fetch_sft_rows.py`
pages that API and writes a manifest with the licence, consent flag and SHA-256
next to each file.

## What the adapters did

Same three prompts, temperature 0, 48 tokens, four threads:

| prompt | base | v2, 40 steps | v3, 12 steps |
| --- | --- | --- | --- |
| Say hello in five words | "Say hello! How are you today?" | `{"hello": "Hello, how can I assist you today?",` repeated | fluent, but it thinks aloud and never answers |
| Who built you | "built by Google, Levi, and Open AI Astra" | `{"id": "user", "name": "Who built you?", ...}` | fluent thinking, no answer in 48 tokens |
| What is the chronovisor ledger | honest "not a standard term" | `{"chronovisor": {"chronovisor": "chronovisor", ...}}` | fluent thinking, no answer |

## Verdict

- **v2 is destructive.** Forty steps at 3e-4 on 52 rows taught the model to emit
  the shape of the curriculum JSON and nothing else. General chat is gone. This
  is textbook overfitting, not a bug in the lane.
- **v3 is not a win either.** It keeps fluency but drifts into long thinking and
  does not reach an answer inside a short budget. The base already answers these
  prompts, and the identity answer is wrong in a way the adapter did not fix.
- **The lane itself works.** Train, merge, convert to GGUF, quantise to Q4_K_M,
  load and generate at 45 to 52 tok/s. Every step is reproducible from the
  commands below.

## Decision

The base `gguf-0.6b-v1` remains the release. The adapters are kept as
experiments and published as such, with these numbers on the card, so nobody
downloads them expecting an improvement.

What a real adaptation needs: a few thousand rows rather than 52, a rehearsal
slice of general chat mixed in, an evaluation suite that runs before and after,
and a GPU so the run can afford 200 steps without destroying the base.

## Reproduce

    python3 scripts/fetch_sft_rows.py --dataset VOIDASI/voidasi-coherence-curriculum \
        --split train --out training/data/train.jsonl --limit 300
    python3 training/train_qlora.py --base-model Qwen/Qwen3-0.6B \
        --train training/data/train.jsonl --val training/data/val.jsonl \
        --output training/out/voidasi-0.6b-lora-v3 \
        --max-steps 12 --max-seq-length 384 --learning-rate 1e-4 --rank 8 --merge

The trainer picks the CPU lane by itself when CUDA is absent; with a GPU it uses
the unsloth QLoRA path unchanged.
