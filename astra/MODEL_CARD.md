---
license: apache-2.0
base_model: openai/gpt-oss-20b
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
- **Base model:** `openai/gpt-oss-20b` (21B MoE, Apache 2.0)
- **Model type:** instruction-tuned / QLoRA adapter or merged derivative
- **Served name:** `voidai-astra`
- **Release date:** 2026-12-06 (package; weights depend on your training run)

## What this is

VOIDAI Astra is a custom VOIDAI persona model built on OpenAI's open-weight
gpt-oss-20b. It is intended to provide the VOIDAI/Alice voice, PHB boundary, and
11-mode behaviour in a self-hosted or local deployment.

## What this is not

- It is **not** OpenAI GPT-6 Astra.
- It is **not** a copy of OpenAI's proprietary weights.
- It is **not** trained on scraped GPT-6 Astra outputs.
- It is **not** an official OpenAI product and is not endorsed by OpenAI.

## Intended use

- Self-hosted VOIDAI chat and VOIDAI BOT.
- PHB companion behaviour with the symbolic-state boundary.
- 11 modes: fast, deep, research, companion, ultra, coder, mini, github,
  predict, protein, builder.
- Local/offline experiments where a 20B MoE fits.

## Out of scope

- Medical, legal, or financial advice.
- Claims of consciousness, sentience, or physical PHB energy.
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
- Expand to 200-300 prompts covering identity, PHB boundary, 11 modes, refusal,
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

- Base: OpenAI gpt-oss-20b, Apache 2.0.
- Fine-tuned derivative: Apache 2.0 with notices preserved.
- App: GPL-2.0-or-later.
- Keep `THIRD_PARTY_NOTICES.md`, the Apache 2.0 licence, and the VoidZero
  attribution.
