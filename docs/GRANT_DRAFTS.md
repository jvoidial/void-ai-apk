# Grant application drafts

These are drafts for review, not submitted applications. Do not claim an award
until the provider has issued it. Replace placeholders with the legal entity
name, registration number, and website before sending.

Contact: jacobgrainger@live.co.uk

## One-paragraph project summary

VOIDAI is a symbolic humanoid-AI control architecture with Android, iOS,
desktop, web, CLI, and bot surfaces. It runs eleven chat modes, a bounded
personal-continuity layer, local quantum and protein labs, and a shared
capability manifest. The symbolic layers are control, diagnostic, and
visualisation only. They are not sentience, consciousness, feelings, medical
measurement, or physical simulation. We are building a VOIDASI-owned model from
open-weight bases and owned or permissively licensed data, with facet-level
evaluation and an explicit non-sentience boundary.

## Compute request template

We request 300-500 NVIDIA H100 GPU-hours over three months for a 1B-parameter
from-scratch training run on 20B tokens, plus tokenizer work, evaluation, and
retries. The run is a pipeline proof, not a frontier-model claim. The same
pipeline will support later 7B work and a QLoRA adapter for the current product.

Storage request: 2-4 TB for tokenized shards, checkpoints, and evaluation
artifacts.

Software: PyTorch, FlashAttention, a byte/GPT-2 tokenizer, and the existing
`voidai-gpt/` training code. The repository already contains the model,
dataset, QLoRA, evaluation, and serving scaffolds.

## Data plan

- FineWeb-Edu or a filtered SlimPajama slice for general English text.
- Wikipedia for reference text, with CC BY-SA attribution.
- The Stack v2 only after per-document licence filtering and opt-out checks.
- Owned VOIDAI conversations with explicit consent, stripped of PII and secrets.
- Facet labels and provenance on every record.
- No OpenAI API outputs, no closed-model teacher, no noncommercial data.

The `voidai facets check --strict` command rejects records that fail these
rules.

## Evaluation plan

Each facet has a release gate: mode routing, persona consistency, source
presence, patch correctness, caption accuracy, boundary disclosure, calibration,
and secret handling. A fixed prompt suite runs before and after training. The
model must keep the non-sentience, non-medical, and non-predictive boundary.

## NVIDIA Inception

Use the project summary above. Inception is free and takes no equity. It is the
gateway to partner credits, so apply before Nebius, CoreWeave, or AWS Activate.

## Modal

Modal has a $30/month free tier and a startup program. Request the smallest
credit that covers the smoke run first. Use serverless GPU functions for the
0.1B smoke test, not for a long pretrain.

## Nebius AI Lift

Requires NVIDIA Inception membership. Request $5K-$25K for the 1B tier. State
the GPU-hours, token count, and evaluation plan. Do not ask for the maximum
without a matching plan.

## EuroHPC AI Factories

Eligible EU SMEs and startups should start with Playground, then Fast Lane. A
Fast Lane request can ask for up to 50,000 GPU hours for 1-3 months. Large Scale
is for requests above 50,000 GPU hours and needs a peer-reviewed proposal. Name
the target system only after checking current capacity.

## NAIRR Pilot

NAIRR is for US academic institutions, nonprofits, federal agencies, and
startups with federal grant support. A startup without a federal grant is not
eligible for the startup track. Use the entry-level Start-Up Project request for
a proof of concept, then a full Research request.

## TPU Research Cloud

TRC is for open research and requires public sharing of results. A 1B JAX or
PyTorch/XLA run is a good fit. Budget for VMs and Cloud Storage, which are not
free.

## AWS Activate, Google for Startups, Microsoft for Startups

Apply to one hyperscaler program, not all three as a double-dip. The self-funded
entry tiers are small ($1K-$5K). The large tiers need an accelerator, VC, or
partner referral. Use the credits for storage, serving, and a short GPU run, not
as the only training budget.

## Submission checklist

- Legal entity and registration number
- Website and contact
- Project summary
- Model plan and compute request in GPU-hours
- Data provenance and licence list
- Evaluation plan
- Timeline and deliverables
- Public-sharing commitment where required
- No claim of an award before approval
