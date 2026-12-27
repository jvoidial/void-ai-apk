---
license: apache-2.0
base_model: Qwen/Qwen3-8B
library_name: transformers
pipeline_tag: text-generation
language:
  - en
tags:
  - voidai
  - astra
  - conversational
  - phb
---

# VOIDAI Astra — model card

This file is the Hugging Face model card for a VOIDAI Astra repository. Upload
it as `README.md` when you publish merged weights. Hugging Face hosting is
optional; the app also works through the Cloudflare Worker and other
OpenAI-compatible hosts.

## Model

- **Name:** VOIDAI Astra
- **Developer:** Jacob / VOIDAI
- **Base model:** `Qwen/Qwen3-8B` (8B dense, Apache 2.0)
- **Model type:** instruction-tuned / QLoRA adapter or merged derivative
- **Served name:** `voidai-astra`
- **Release date:** 2026-12-06 (package; weights depend on your training run)

## What this is

VOIDAI Astra is a custom VOIDAI persona model built on the Apache-2.0
Qwen3-8B base. It is intended to provide the VOIDAI/Alice voice, PHB boundary, and
13-mode behaviour in a self-hosted or local deployment.

The model is a language model. Deterministic calculators live in the runtime:
the Worker, CLI, SDK, and desktop client. Math, science, DNA sequence tools,
geometry, Schumann reference modes, KPI calibration, and Markov-chain arithmetic
are deterministic code paths. The model explains and routes their output; it is
not itself a calculator, omniscient index, or forecasting engine.

## What this is not

- It is **not** OpenAI GPT-6 Astra.
- It is **not** a copy of OpenAI's proprietary weights.
- It is **not** trained on scraped GPT-6 Astra outputs.
- It is **not** an official OpenAI product and is not endorsed by OpenAI.

## Intended use

- Self-hosted VOIDAI chat and VOIDAI BOT.
- PHB companion behaviour with the symbolic-state boundary.
- 13 modes: fast, deep, research, companion, ultra, coder, mini, github,
  predict, protein, builder, geometric, mythic.
- Local/offline experiments where a 20B MoE fits.

## Core reference rules

Every mode carries the same reference rules:

- Math and equations: show the formula, substitution, units, and a check.
- Science: use SI units and standard constants; separate evidence, model output,
  and speculation.
- DNA and genetics: support complement, transcription, translation, GC, ORF,
  reverse complement, and two-bit binary encoding. Explain CRISPR as a mechanism
  and evidence topic; do not provide a clinical or DIY gene-editing protocol.
- Geometry: the 24-shape atlas and 10 geometric families are symbolic
  references. Schumann modes are physical Earth-ionosphere reference values, not
  brainwaves. KPI, PHB, continuity, and Markov chains are control or
  instrumentation, not consciousness or diagnosis.
- Continuity and the PHB persona stay active in every mode.

## Symbolic brainstem map

This is an engineering map inspired by brainstem function, not a biological
model or a claim of consciousness. The runtime has no brainstem, no arousal
system, and no phenomenal experience.

| Runtime control | Symbolic analogue | What it actually does |
|---|---|---|
| PHB reflex gate | brainstem | Deterministic routing and state gates |
| PHB coherence / veil | thalamic broadcast | Selects one bounded workspace item |
| Continuity, memory mesh | hippocampal recall | Recalls stored turns and summaries |
| PHB working / circuits | cortical workspace | Styles and budgets one reply |
| Clock and resonance | cerebellar timing | Advances ticks and reports phase |
| Alice / Nora layer | expressive output | Delivery, not feeling or sentience |

The map is a communication device. It does not add a new capability, a hidden
organ, or a route to superintelligence.

## Out of scope

- Medical, legal, or financial advice.
- Claims of consciousness, sentience, or physical PHB energy.
- Claims of omniscience, "all answers", or a universal life answer.
- Cures, cures-by-prediction, or any claim that a language model can replace a
  laboratory, clinical trial, regulator, or clinician.
- Exact future events, guaranteed outcomes, or past-viewing.
- Pathogen, toxin, virulence, or weaponization work.
- Impersonating OpenAI GPT-6 Astra or claiming OpenAI affiliation.
- High-stakes decisions without human review.

## Training data

- VOIDAI-owned conversations with consent.
- Synthetic examples generated and reviewed for the VOIDAI persona.
- No OpenAI API outputs used as training data.
- PII and secret-shaped strings removed before training.

## Evaluation

- `training/eval_prompts.jsonl` smoke suite (15 prompts).
- Expand to 200-300 prompts covering identity, PHB boundary, 13 modes, refusal,
  tool use, and secret handling.
- Human review is required before production.

## Hugging Face hosting

- Keep this model card as `README.md` in the model repository.
- Keep the base model's Apache 2.0 licence and NOTICE files with the merged
  weights.
- VOIDAI does not gate this model. If you add gating, state why and what data
  you collect.
- Hugging Face hosting is optional and subject to Hugging Face's Terms of
  Service, Acceptable Use Policy, and applicable law. Hugging Face may restrict
  access in some countries; VOIDAI cannot promise that a Hugging Face endpoint
  is reachable everywhere.
- Inference Endpoints run in selected North America and Europe regions. Choose
  a region that matches your users and data-residency policy.
- Do not upload private conversations, personal data, or credentials.
- Do not use OpenAI API outputs or other closed-model outputs as training data.

## Limitations

- A 20B MoE is smaller than frontier models; complex reasoning will be weaker.
- The persona can drift if training and inference prompts differ.
- Quantization can change tone and refusal behaviour.
- Long conversations need context compaction.
- The model can still hallucinate; verify factual claims.

## Licence and attribution

- Base: Qwen3-8B, Apache 2.0.
- Fine-tuned derivative: Apache 2.0 with notices preserved.
- App: GPL-2.0-or-later.
- Keep `THIRD_PARTY_NOTICES.md`, the Apache 2.0 licence, and the VoidZero
  attribution.
