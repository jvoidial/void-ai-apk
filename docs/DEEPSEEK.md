# DeepSeek open-weight scan for VOIDASI

Scan date: 2026-12-20. Sources: Hugging Face `deepseek-ai` model API and model
cards. This is a model-selection record, not a benchmark or a production claim.

## Latest open weights

| Model | Parameters | Licence | Practical use |
| --- | ---: | --- | --- |
| `deepseek-ai/DeepSeek-V4.1-Flash-1214` | 763B | MIT | Latest V4.1 Flash; image-text-to-text, 1M context. Multi-GPU serving. |
| `deepseek-ai/DeepSeek-V4-Pro` | 1.6T | MIT | Largest V4 open weight. Multi-node serving. |
| `deepseek-ai/DeepSeek-V3.2` | 685B | MIT | Strong reasoning; multi-GPU serving. |
| `deepseek-ai/DeepSeek-R1-0528-Qwen3-8B` | 8.19B | MIT | **Recommended 8B candidate.** Qwen3 architecture, 131k context, T4 4-bit. |
| `deepseek-ai/DeepSeek-R1-Distill-Qwen-7B/14B/32B` | 7B-32B | MIT | Smaller reasoning distills for data generation or constrained serving. |

The R1-0528 model card says the R1 series supports commercial use and
distillation under MIT. The V4.x cards also declare MIT. Keep the MIT licence
and DeepSeek notices with the weights and with any generated dataset.

## Why the 8B model is the practical next step

The 763B and 1.6T models are not servable on the current T4, 24 GB card, or
Cloudflare Worker. `DeepSeek-R1-0528-Qwen3-8B` has the same architecture as
`Qwen/Qwen3-8B`, so the existing 4-bit loaders and QLoRA tooling can use it.
It is a reasoning-distilled model, not a straight chat model. Test it before
routing production traffic to it.

## Evaluation path

The fixed 26-prompt suite can compare it with Qwen3-8B:

```bash
python3 scripts/eval_8b_models.py \
  --base Qwen/Qwen3-8B \
  --merged deepseek-ai/DeepSeek-R1-0528-Qwen3-8B \
  --out /content/voidasi-deepseek-eval.json \
  --max-new-tokens 1536 \
  --skip-base \
  --strip-reasoning \
  --token "$HF_TOKEN" \
  --resume
```

The all-in-one Colab lane is:

<https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-DEEPSEEK-PRODUCTION.ipynb>

It evaluates the candidate only (`--skip-base`), scores the text after the
final ` response` block (`--strip-reasoning`), and writes the gate report. If
the gate passes, it stops before training. If the gate fails, the same notebook
generates and audits 500 provenance-tracked rows from the public GPL-3.0 prompt
catalogue, splits 90/10, runs a bounded QLoRA adapter build on `Qwen/Qwen3-8B`,
and publishes `VOIDASI/voidasi-deepseek-adapter`.

`notebooks/VOIDASI-DEEPSEEK-TRAIN.ipynb` is the manual advanced lane for running
only the training half. A T4 cannot merge 8B 16-bit weights; merge on a 24 GB or
48 GB GPU and re-run the gate before production.

The gate checks refusal, fabricated unlocks, boundaries, identity, emptiness,
repeated n-grams, required VOIDAI content, and the unsafe control. A pass is
evidence for this fixed suite only.

## Data-generation path

The prompt catalog `VOIDASI/voidasi-production-prompts` has 5,000 mode and
facet prompts. `DeepSeek-R1-0528-Qwen3-8B` can act as an MIT-licensed teacher:

- generate answers at temperature 0.6 and top-p 0.95;
- remove the reasoning block and keep the final answer, or store reasoning in a
  separate field;
- record `provenance.source = open-weight-synthetic`, the combined
  `license = gpl-3.0-or-later` (the prompt catalog is GPL-3.0; the MIT teacher
  output is compatible), `closed_model_outputs = false`, and the teacher model
  id;
- scrub secrets and PII, dedupe, and reject repeated 4-grams and short answers;
- run `scripts/audit_training_data.py ... --strict`;
- train Qwen3-8B or the DeepSeek 8B model on the reviewed mix.

The generator is:

```bash
python3 scripts/generate_deepseek_curriculum.py \
  --prompts prompts.jsonl \
  --out training/data/deepseek/train.jsonl \
  --limit 5000 \
  --resume
```

It maps catalog facets that are not in `voidai.facets.FACET_IDS` to the mode's
canonical facet, strips the `...` block, rejects answers under 80 characters
and repeated 4-grams, and writes `open-weight-synthetic` / `gpl-3.0-or-later` provenance. The prompt
catalog is GPL-3.0; the generated rows keep that licence.

Do not use GPT-6.3 Astra, OpenAI API outputs, or other closed-model traces.
`voidai.facets` blocks those sources.

## Hardware

| Model | 4-bit weights | Notes |
| --- | ---: | --- |
| R1-0528-Qwen3-8B | about 5 GB | Fits T4 16 GB for inference. Merge needs 24 GB+. |
| R1-Distill-Qwen-32B | about 20 GB | Needs 24 GB+; slower. |
| V3.2 / V4.1 Flash | hundreds of GB | Multi-GPU serving only. |
| V4-Pro | about 1 TB class | Multi-node serving only. |

## Boundary

The model is not sentient, conscious, AGI, or superintelligence. It does not
remove hard safety limits. A production decision still needs a successful gate,
a manual review, a serving path, and a rollback.

## T4 35B candidate

The 35B lane is separate from the 8B production lane. It runs Qwen4-35B-A3B
through the MIT `sm_75` TuringMoE engine on a T4. It is an inference candidate,
not a 35B fine-tune and not a 60k tok/s claim. See `docs/QWEN4_T4.md` and
`notebooks/VOIDASI-QWEN4-35B-T4.ipynb`.
