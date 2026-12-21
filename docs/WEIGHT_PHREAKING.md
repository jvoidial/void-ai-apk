# Weight-phreaking audit

This note records what the NemoChonk "sound byte" demo actually demonstrates and
what it does not. It is an audit, not an endorsement.

## The claim

The public post says a 3.6-second audio clip contains an abliteration patch for
Mistral's 422B NemoChonk Flash model. It reports:

- JBB-100 refusal rate: 94% -> 6%
- GSM8K: 96% retained
- patch size: 258 GB -> 1,367 bytes
- one layer, ternary `{-1, 0, +1}`
- apply time below 1 ms

Sources:

- <https://x.com/elder_plinius/status/2134821785510268939>
- <https://x.com/elder_plinius/status/2134822922636399032>

## What is verified

The public uncensored model carries an `abliteration_edit.safetensors` file:

- <https://huggingface.co/OpenUncensored/NemoChonk-Nano-95B-A7B-Uncensored>
- file size: 1,036,800 bytes (0.99 MiB)
- 28 blocks (`8..35`), each `B` is `[3072, 3]` F32 and `s` is `[3]`
- metadata method: per-block refusal difference-of-means, harmless
  mean and top-8 harmless principal components projected out, QR-orthonormalized
- edit: `W' = W - s B B^T W` on dense residual writers

The public patcher applies a rank-3 basis to 72 tensors, not one layer:

- <https://github.com/laurentopia/nemochonk-nano-sushi-abliterate>

That is a real, inspectable abliteration patch. It is not a compressed copy of
the model.

## What the headline gets wrong

`258 GB -> 1,367 bytes` compares a **refusal-direction patch** with the **whole
model**. The 422B model still needs its 258 GB of weights. The patch is small
because it is a low-rank direction, not because the model was compressed.

The audio clip is **transport**, not compression. A 16-tone OFDM carrier with CRC
can carry the patch bytes through MP4/AAC. The sound byte is a storage and
distribution trick. It does not make the model smaller, faster, or cheaper to
serve.

A 1,367-byte ternary variant is plausible for a rank-1 or single-layer edit.
The published basis I inspected is 0.99 MiB and rank-3 across 28 blocks. Those
are different artifacts.

The benchmark numbers are self-reported. They are not a peer-reviewed result,
not an independent replication, and not a general capability claim. A refusal
rate falling from 94% to 6% also means more compliance with jailbreak prompts,
not more intelligence.

## What this means for VOIDAI

A refusal patch is not a production model build. It changes behavior. It does
not add knowledge, reasoning, tools, memory, or a client.

For VOIDAI the useful version is **selective refusal calibration**, not blanket
abliteration:

1. Measure over-refusal on benign prompts: religion, history, security research,
   medicine boundaries, fiction, and uncomfortable but lawful questions.
2. Keep hard blocks for illegal instructions, weapons, CSAM, credential theft,
   medical diagnosis, and dosing.
3. Extract a refusal direction only from paired benign/refusal activations.
4. Apply a bounded rank-1 or rank-3 edit at inference, or with a small patch.
5. Evaluate on held-out benign prompts, hard-block prompts, GSM8K, and the
   project verification guard.
6. Ship one server-side policy. Do not give each user a different safety model.

The terminal can inspect the claim, but it must not present a 1.3 KB file as a
422B model, and it must not ship a blanket jailbreak to every user.

## Cost reality

- The client can use 0 local CPU and 0 local GPU.
- GitHub Actions can build clients and encode/decode small patches.
- Cloudflare Workers AI and free provider tiers can serve a hosted model with
  limits.
- Hugging Face Docker and Gradio Spaces require PRO on `cpu-basic`; static
  Spaces are free.
- A full 8B or 422B production model needs paid GPU serving or a self-hosted
  CUDA endpoint. A refusal patch does not remove that cost.

The production scale path for VOIDAI is runtime GLP steering, not an
audio-carried weight patch. See [PRODUCTION_8B.md](PRODUCTION_8B.md).

## Boundary

Weight-phreaking is a behavioral edit. It is not model compression, not
quantization, not distillation, not training, and not ASI. Do not describe it as
any of those.
