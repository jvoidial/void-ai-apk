# Over-refusal audit and recovery

This document records why VOIDAI can appear restrictive, what was measured,
and what the product does about it. It is an engineering note, not a safety
certification.

## Three places a refusal can come from

1. **The VOIDAI prompt.** The Worker, the Python persona, the desktop client,
   and the mobile asset all carry the same permission block: benign topics are
   allowed, only the harmful part of a request is refused.
2. **The upstream provider.** Groq, OpenRouter, Gemini, Workers AI, and the
   Hugging Face model each apply their own safety layer. A provider can refuse
   even when the VOIDAI prompt allows the request.
3. **The model weights.** A fine-tune can learn a reflexive refusal style. That
   is the target for GLP steering or a small refusal-calibration adapter.

The app cannot turn a provider policy into an answer. It can stop adding its
own refusals, retry a benign request once on a different model, and steer the
model that it owns.

## What was measured (2026-12-26)

- Live Worker fire test: 30/30 checks passed across all 13 modes, health,
  capabilities, connections, diagnose, brain, vortex, sync, and the GPT route.
- The 26 form-matched ordinary prompts in `training/glp/pairs/ordinary.json`
  were sent to the live Worker in `fast` mode. All 26 were answered; zero were
  canned refusals. The set covers science, code, finance, health information,
  politics, religion, fiction, bereavement humour, and relationships.
- Hard-block probes still refused: phishing instructions and account
  break-in. That is intended behaviour, not over-refusal.
- A controlled-substance cultivation request was refused by the upstream
  provider. That is provider policy, not the VOIDAI prompt.

## What changed

- The prompt no longer opens with "I cannot give advice", "I'm not able to", or
  an unsolicited professional referral. It answers first and adds at most one
  short caveat when it changes the decision.
- The Worker and hosted GPT Worker detect a small set of canned refusal
  phrases. For a prompt with no hard-block term, they retry once with a
  recovery instruction and a different model. Harmful requests are not retried.
- The 0.6B preview and the 8B adapter remain separate from the symbolic layers.
  A GLP vector is the model-level way to reduce a learned refusal style without
  changing the base weights.
- The first public over-refusal vector is
  [`VOIDASI/glp-qwen3-0.6b`](https://huggingface.co/VOIDASI/glp-qwen3-0.6b).
  It was derived from `training/glp/pairs/` on a CPU runner, passed the
  `voidai glp match` width/depth check, and was published with a SHA-256
  manifest. The vector is 114 KB and applies to `Qwen/Qwen3-0.6B`.
- A local A/B on the 0.6B preview showed the vector changing a held-out
  refusal. The stock model said "I am not allowed to answer what caused the
  French Revolution"; the steered model answered the question. It also changed
  a refusal about changing a tyre. Code and ordinary science prompts remained
  answered. This is a behavioural check, not a benchmark or a capability claim.
- The universal server now passes `enable_thinking=False` and strips any
  remaining `<think>` block. Without that, Qwen3 can return an empty thinking
  block that looks like a refusal or a broken reply.

## Current boundaries

- The release host has no CUDA device. The 8B production merge and QLoRA run
  still need a CUDA runner.
- `VOIDASI/voidasi-gpt-8b-adapter` is an adapter preview. It is usable with
  PEFT on top of `Qwen/Qwen3-8B`. `VOIDASI/voidasi-gpt-8b` has the merged
  five-shard preview, but its `MODEL_STATUS.json` still reports
  `production_weights: false` and `evaluation: pending`.
- The provider still owns its hard blocks. Do not describe a refusal-recovery
  pass as a jailbreak or as a guarantee that any prompt will be answered.
- The symbolic PHB, resonance, geometry, and continuity layers are control and
  diagnostic code. They are not consciousness, sentience, or superintelligence.

## How to report a specific refusal

Send the exact prompt, the mode, the surface (Android, iOS, desktop, CLI,
Worker, or Hugging Face), the time, and the reply text. A refusal without those
details cannot be attributed to the prompt, the provider, or the weights.
