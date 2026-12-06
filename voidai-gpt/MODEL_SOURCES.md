# Open GPT-family model sources

VOIDAI GPT can be trained from scratch or initialized from an open-weight base.
The list below is limited to models whose weights and licenses allow local use.
There is no legal way to download the weights of GPT-3, GPT-3.5, GPT-4, GPT-4o,
GPT-5, or GPT-6 Astra. Those are closed services, not downloadable models.

| Model | Params | License | Use in VOIDAI GPT |
|---|---:|---|---|
| `openai-community/gpt2` | 124M-1.5B | MIT / OpenAI GPT-2 model card | Architecture reference, tokenizer, small baseline |
| `openai/gpt-oss-20b` | 21B MoE | Apache-2.0 | Astra base, teacher for distillation with permission |
| `openai/gpt-oss-120b` | 117B MoE | Apache-2.0 | High-quality open teacher, not a phone model |
| `EleutherAI/gpt-neo-1.3B` | 1.3B | MIT | Dense GPT baseline |
| `EleutherAI/gpt-j-6b` | 6B | Apache-2.0 | Dense GPT baseline |
| `EleutherAI/gpt-neox-20b` | 20B | Apache-2.0 | Large dense baseline |
| `microsoft/DialoGPT-medium` | 345M | MIT (check model card) | Dialogue baseline |
| `Qwen/Qwen3-8B` | 8B | Apache-2.0 | Strong modern base, not GPT-branded |

## What may be reused

- Public architecture code under its license (MIT, Apache-2.0, BSD).
- Open weights under their model-card license, including modification and
  redistribution when the license allows it.
- Public tokenizers under their license.
- Your own data and conversations, with user consent.

## What may not be reused

- Closed OpenAI weights. They are not published.
- OpenAI API outputs used to train a competing model. OpenAI's terms restrict
  this. Use an open teacher or your own data instead.
- Weights with non-commercial or research-only terms in a commercial product.
- Another person's private conversations or personal data.

## Download a vetted base

```bash
# Requires huggingface_hub
pip install huggingface_hub
./voidai-gpt/scripts/download_open_bases.sh openai/gpt-oss-20b
```

The script refuses unknown model IDs so a typo cannot pull an unvetted license.

## Recommended path

1. Train `voidai-gpt/configs/tiny.json` on the sample to verify the pipeline.
2. Train `base.json` on 2-3B tokens of licensed text for a 124M model.
3. Fine-tune Astra on `gpt-oss-20b` with `astra/train_astra.sh` for the hosted
   assistant.
4. Serve either model with `voidai-gpt/serve.py` and point the Worker at it with
   `OWN_MODEL_URL`.
