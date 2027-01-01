# Inference acceleration planning

`voidai accelerate` answers one question before money is spent on hardware:
how fast can this model actually run on this device, and does it fit at all.

It is arithmetic over published hardware figures, not a benchmark. Kernels,
batching, thermal state, and quantisation quality all move the real number.
Measure a host before quoting throughput.

## Commands

    voidai accelerate plan
    voidai accelerate roofline --model voidasi-8b --quant q4_k_m --hardware rtx3060
    voidai accelerate fit --model moe-35b-a3b --quant iq3_xxs --hardware rtx3060
    voidai accelerate roofline --model moe-35b-a3b --quant iq3_xxs \
        --hardware rtx3060 --acceptance 0.7 --draft-len 4

SDK:

    client.accelerate.plan()
    client.accelerate.roofline("voidasi-8b", "q4_k_m", "rtx3060")
    client.accelerate.fit("moe-35b-a3b", "iq3_xxs", "rtx3060")
    client.accelerate.hardware()
    client.accelerate.models()

## The model

Decode reads every active weight once per token, so it is bounded by memory
bandwidth:

    decode_tps = bandwidth_bytes_per_s / active_weight_bytes

Prefill multiplies by the sequence in one pass, so it is bounded by compute:

    prefill_tps = flops / (2 * active_params)

Key/value cache is `layers * 2 * kv_heads * head_dim * seq * batch * bits / 8`,
which is why a long context can push a model that "fits" out of device memory.

Speculative decoding does not create bandwidth. It produces more tokens per
weight sweep, so the accepted run length multiplies the decode ceiling:

    tokens_per_pass = (1 - a^(k+1)) / (1 - a)

That figure is an upper bound: it assumes the verification pass costs the same
as one plain decode step.

## Streaming is the part people get wrong

A mixture-of-experts model whose weights overflow device memory reads its active
experts from host RAM. Quoting VRAM bandwidth there overstates throughput by
roughly the ratio of the two.

`moe-35b-a3b` at `iq3_xxs` is 13.8 GB, so it does not fit a 12 GB RTX 3060. The
planner uses the 51.2 GB/s host figure and reports about 45 tok/s, not the
310 tok/s a naive VRAM calculation gives.

A real run can beat that ceiling because hot experts stay cached in VRAM. The
planner reports the streaming floor; treat anything above it as the benefit of
expert caching, and measure it.

## What the planner will not tell you

- It does not rank quantisation quality. `iq3_xxs` is smaller, not equivalent.
- It does not model kernel efficiency. Real throughput is a fraction of the
  ceiling; the fraction is what you measure.
- It does not cover custom silicon. An FPGA that holds every weight on chip
  escapes the bandwidth bound entirely, which is why a 3.16M-parameter model can
  report tens of thousands of tokens per second. That result does not transfer
  to a model whose weights are a hundred times larger than the on-chip memory.
- It is not a claim of a faster model, a better model, or a new capability.

## Compression percentages

`voidai compress` reports what each shrink path costs, for a given parameter
count:

    voidai compress plan --params-b 8
    voidai compress quant --params-b 8
    voidai compress rank --dim 4096 --rank 256

Quantisation is predictable: `q4_k_m` keeps 30.3% of the fp16 size, `iq3_xxs`
keeps 19.1%. Low-rank factorisation of a d x d matrix at rank r keeps 2r/d, so
rank 256 on a 4096 matrix keeps 12.5%, and anything above d/2 is larger than the
matrix it replaces. Pruning at 50% sparsity stores half the weights, but only in
a sparse format; dense kernels do not get faster.

### What does not exist

There is no frequency decompiler for a neural network. A weight matrix is
already a dense array of numbers, so there is no compressed stream inside it to
decompile. Spectral analysis of weights is a research diagnostic; it does not
reconstruct a model, recover a training run, or restore a deleted capability.
Any tool claiming otherwise is either quantising (which this page already
describes) or misdescribing what it does.
