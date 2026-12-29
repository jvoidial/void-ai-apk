# GGUF lane: quantized llama.cpp serving

This is the runtime route that needs no vLLM host and no PyTorch at inference
time. One checkpoint file, one binary family, CPU or GPU, desktop or phone. It is
the same technology behind most of the recent "large model on small hardware"
posts: GGUF weights, K-quant compression, and llama.cpp as the engine.

`scripts/export_gguf.py` turns a merged VOIDASI checkpoint into GGUF, quantizes
it, benchmarks it, and writes a manifest with the serving command. It never
downloads or uploads weights.

## What was actually run

Source checkpoint: `VOIDASI/voidasi-gpt-0.6b` (Qwen3-0.6B base, 596,049,920
parameters). Engine: llama.cpp `b1-4ce0974`, built with `-DGGML_NATIVE=ON`.
Machine: 4 vCPU, 15 GB RAM, no GPU. Benchmark: `llama-bench -p 128 -n 64 -r 3 -t 4`.

| Quant | File on disk | Prompt, 128 tok | Generation, 64 tok |
| --- | ---: | ---: | ---: |
| Q2_K | 277 MiB | 228.55 tok/s | 66.37 tok/s |
| Q4_K_M | 373 MiB | 292.44 tok/s | 58.90 tok/s |
| Q8_0 | 604 MiB | 207.13 tok/s | 41.71 tok/s |
| BF16 (conversion only) | 1.19 GiB | not tested | not tested |

The whole pipeline (convert, quantize, benchmark, manifest) took 34.7 seconds of
wall time for Q4_K_M on this machine.

Two honest notes about those numbers. Repeat runs move: the same Q4_K_M file
measured 245.95 tok/s prompt and 64.29 tok/s generation while another job shared
the CPU. And a 4-vCPU container is the floor, not the ceiling; a desktop CPU with
more cores and full memory bandwidth does better.

The quantized file also served OpenAI-compatible requests. `llama-server` on the
Q4_K_M artifact answered `POST /v1/chat/completions` with the standard schema,
including per-request `timings` (prompt and predicted tokens per second).

## Reproduce it

    # 1. build the engine once
    git clone --depth 1 https://github.com/ggml-org/llama.cpp
    cmake -B llama.cpp/build -S llama.cpp -DGGML_NATIVE=ON -DCMAKE_BUILD_TYPE=Release
    cmake --build llama.cpp/build -j4 --target llama-quantize llama-cli llama-bench llama-server

    # 2. plan before spending anything
    python3 scripts/export_gguf.py --model /path/to/voidasi-gpt-0.6b \
        --out /tmp/gguf --quant Q4_K_M --plan

    # 3. convert, quantize, benchmark
    python3 scripts/export_gguf.py --model /path/to/voidasi-gpt-0.6b \
        --out /tmp/gguf --quant Q4_K_M --bench --threads 4 \
        --llama-cpp llama.cpp --publish-repo VOIDASI/voidasi-gpt-0.6b-gguf

    # 4. serve an OpenAI-compatible endpoint
    llama-server -m /tmp/gguf/voidasi-gpt-0.6b-Q4_K_M.gguf -c 8192 --port 8080

    curl -s http://127.0.0.1:8080/v1/chat/completions -H 'Content-Type: application/json' \
      -d '{"messages":[{"role":"user","content":"Say hello in five words."}],"max_tokens":32}'

The output directory holds `MANIFEST.json`: parameter count, one row per quant
with real file bytes, benchmark rows, the serving command, and the optional
publish command.

## Sizes for the other lanes

`--plan` estimates from a bits-per-weight table calibrated on the run above,
within 2 per cent of the real files:

    python3 scripts/export_gguf.py --model /path/to/merged-8b --quant Q4_K_M --plan

| Lane | Q4_K_M estimate | What it means |
| --- | ---: | --- |
| 0.6B dense | 0.39 GB | Fits any phone, runs faster than reading speed on a CPU |
| 8B dense | 5.3 GB | Fits an 8 GB card with partial offload, or 12 GB fully at 4k context |
| 14B dense | 9.2 GB | Needs 12-16 GB unless you offload layers |

Add KV cache on top: roughly 0.5 GB per 8k tokens at 8B with fp16 cache, halved
with `--cache-type-k q8_0 --cache-type-v q8_0`.

## Knobs this lane exposes, and when they pay

| Knob | Flag | Pays off when |
| --- | --- | --- |
| Partial GPU offload | `-ngl N` | Model is bigger than VRAM; each offloaded layer is much faster |
| Quantized KV cache | `--cache-type-k/v q8_0` | Long context is the memory limit, not the weights |
| Speculative decoding | `-md draft.gguf --draft-max 8` | Target is 8B or larger and a 0.5B-class draft exists |
| Importance-matrix quant | `--imatrix file`, `--quant IQ3_XXS` | You need 3-bit size at 4-bit quality; requires text to calibrate on |
| Single-turn generation | `llama-cli -st` | Scripted eval, no chat loop |

None of the speculative-decoding or KV-cache numbers are measured here. The
flags are exposed because the engine supports them; treat them as untested until
a bench row says otherwise.

## The X-timeline claims, and what transfers

| Claim | What it actually is | Status for VOIDASI |
| --- | --- | --- |
| 35B-A3B at 195 tok/s on one RTX 3060 (Betelgeuse fork) | llama.cpp fork with custom quant kernels, adaptive speculative decoding, expert caching, RAM-backed KV | Adopt llama.cpp + quant + a draft model now (this lane). The fork-specific kernels are not a dependency we can take. |
| 35B on a phone, four engines (IRIDIS) | 2-bit MoE with heavy offload; multiple runtimes behind one app | The multi-runtime idea we already have (LiteRT-LM and llama.cpp). 35B on a phone is a demo, not a serving target. |
| 8 GB VRAM, 35B-A3B at 2-bit, 68 tok/s (Linger) | MoE plus expert caching | Applies only to a MoE base. llama.cpp supports MoE CPU offload with `--n-cpu-moe`; no need for their engine. |
| 6 GB VRAM, 45 tok/s, Rust app with 3D expert routing (AnviLLM) | llama.cpp bindings plus a visualisation | The routing visualisation is a UI feature, not a speedup. A Rust front end is a packaging choice. |
| 4B model that maps a scene in 3D at 33 ms/frame (Uspace) | Video-to-depth-and-camera model | Different model class. Nothing here transfers to a text checkpoint. |
| 3.16M-parameter accelerator at 200 MHz, and "9B on an FPGA" | Custom SystemVerilog on a Kria board | On-chip weights cap the model at a few MB; the 9B headline does not match the 3.16M design. No toolchain or board here. |
| BrainToken, 115x compression of brain signals | EEG tokenizer, Apache-2.0 | Separate modality. Needs EEG recordings; unrelated to text production. |
| "18 of 14,256 tokens" fragments | Incomplete claims | Nothing to adopt. |

The technique that is both real and reusable across every row above is
quantization plus a single-file runtime — and that is what this lane now does,
with numbers from this machine rather than a screenshot.

## Limits

- This lane packages a model; it does not improve one. The 0.6B preview answered
  "I am VOIDASI. You are not named." at temperature 0.6 in this run. That is the
  checkpoint's ceiling, not a quantization defect.
- Quantization damage is unmeasured here. Compare against the fp16 checkpoint with
  `training/eval_local.py` or `scripts/eval_8b_models.py` before quoting quality.
- Sizes are estimates until the file exists. `MANIFEST.json` marks which rows are
  estimates.
- GGUF binaries are not committed. They belong on the Hub, not in git.

## Publish

    hf auth login
    hf upload VOIDASI/voidasi-gpt-0.6b-gguf /tmp/gguf \
      --include "*.gguf" --include "MANIFEST.json" \
      --commit-message "Q4_K_M GGUF for voidasi-gpt-0.6b"

The model card must name the source repository, the source revision, the quant
type, and the benchmark rows from the manifest. A GGUF without that provenance
is not a release.
