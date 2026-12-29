# Hosted 35B production lane

This lane runs without a local GPU. It calls `Qwen/Qwen4-35B-A3B` through
Hugging Face Inference Providers at `https://router.huggingface.co/v1`.

## Run

<https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-PRODUCTION-HF.ipynb>

The first code cell asks for a Hugging Face access token and validates it with
`whoami-v2`. The token needs **Make calls to Inference Providers** permission.
It does not need write access.

The notebook then:

1. probes `Qwen/Qwen4-35B-A3B` and three provider-qualified variants;
2. runs the fixed 26-prompt gate through `scripts/eval_openai_model.py`;
3. opens a chat loop against the working provider.

## Limits

- Hosted inference, not local weights and not the VOIDASI 8B fine-tune.
- No 60k tok/s. The 60k result is the 3.16M KV260 toy.
- Provider availability, rate limits, and account credits can change.
- A gate pass is evidence for the fixed prompt suite only.
- This is not an always-on endpoint. For persistence, deploy a dedicated
  Inference Endpoint or a GPU host and point the same gate at it.

## No billing at all

If adding a card to Hugging Face is not an option, use the free Groq/OpenRouter
lane in `docs/FREE_HOSTED.md`.

## Local alternative

The T4 lane is `notebooks/VOIDASI-QWEN4-35B-T4.ipynb`. It needs a T4 and about
32 GB of model download. See `docs/QWEN4_T4.md`.

## Run the client in Colab

<https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-SDK-CLI.ipynb> installs the published `voidai` wheel from
`VOIDASI/voidai-package`, verifies its digest, then runs the CLI, the Python SDK,
the BOT client, and the local ML API on a free CPU runtime. No key is needed:
the model calls go to a local stub, so it proves the request path, not answer
quality.
