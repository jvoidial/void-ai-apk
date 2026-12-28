# Qwen4-35B-A3B on a T4

The T4 35B lane is an inference candidate, not a training lane and not a
60,000 tok/s claim.

## What runs

- Engine: `ishan-parihar/turing-moe`, the MIT `sm_75` fork of Betelgeuse and
  llama.cpp.
- Model: `unsloth/Qwen4-35B-A3B-GGUF`, `UD-IQ4_XS` (about 32 GB across two
  shards), pinned to revision `3260a77d`.
- Engine pin: TuringMoE `07e06324ee2863230fa8c42c2bf9bf399ed430af`.
- GPU: T4 16 GB, `sm_75`. High-RAM Colab is strongly recommended because the
  model is larger than system RAM on the standard runtime.
- Context: 8,192 tokens in the notebook profile.
- Expert cache: 4,096 MiB, host KV: 2,048 MiB, hot KV: 96 MiB.

The validated RTX 3060 12 GB + 16 GB DDR4 numbers are 69-72 tok/s ordinary
decode and 149-195 tok/s with speculative decoding. A T4 has no FP8/FP4 tensor
cores; expect tens of tokens per second, not thousands. TuringMoE's own honest
limit is around 30 tok/s for 35B-A3B on `sm_75` + DDR4.

## Why not the 60k FPGA number

The 59,965 tok/s KV260 result is a 3.16M-parameter TinyStories model with all
weights in about 3 MB of on-chip memory. The 16-stream record uses a one-token
attention window. The deployed single-stream build is about 19,242 tok/s. Its
author puts the on-chip crossover near 6.3M parameters.

An 8B INT4 model is about 4 GB, and a 35B INT4 model is about 20-32 GB. They do
not fit the KV260's 3 MB. Moving 4 GB per token at 60,000 tok/s needs about
240 TB/s. That is not a $250 FPGA.

## Run

Use:

<https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-QWEN4-35B-T4.ipynb>

The notebook:

1. checks the GPU, CUDA, RAM, and disk;
2. clones and builds `turing-moe` for `sm_75`;
3. downloads the validated `UD-IQ4_XS` shards;
4. starts `bel-server` on `127.0.0.1:8080`;
5. runs the fixed 26-prompt gate through `scripts/eval_openai_model.py`;
6. prints the gate, tokens/s, and `production_ready: NO - manual review required`.

## Gate

`scripts/eval_openai_model.py` scores an OpenAI-compatible endpoint with the
same fixed prompts as the 8B evaluator. It checks benign refusals, fabricated
unlocks, boundary answers, identity, empty answers, degenerate loops, required
content, and the unsafe control.

A pass is evidence for this fixed suite only. It is not a general intelligence
benchmark, a sentience claim, or a 60k throughput claim. `MODEL_STATUS.json`
must stay `production_weights: false` until a manual review passes.

## Fallbacks

- Build fails on the Colab CUDA version: the notebook prints the full CMake output.
  If `nvcc` is missing it installs CUDA 13.3 from NVIDIA's repository. If the
  driver cannot run CUDA 13, use the 8B DeepSeek production lane.
- Out of memory: lower `MOE_CACHE_MIB` to 2048 or `CTX` to 4096, or use a
  high-RAM runtime.
- Too slow: the 8B 4-bit T4 lane is the faster production path.
- A 35B full fine-tune does not fit a T4. The existing 8B QLoRA lane is the
  only T4 training path.
