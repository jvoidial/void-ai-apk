---
base_model: Qwen/Qwen3-8B
library_name: peft
license: apache-2.0
pipeline_tag: text-generation
tags:
- peft
- lora
- qlora
- unsloth
- trl
- voidasi
- voidasi-astra
- alice
---

# VOIDASI GPT 8B Adapter

This is a QLoRA adapter for **VOIDASI GPT / VOIDASI Astra**, the model voice also called **Alice**.

It is an adapter, not a merged model. Load it on top of `Qwen/Qwen3-8B` with PEFT, or merge it later on a 24–48 GB GPU.

## Base model

- Base: `Qwen/Qwen3-8B` (Apache-2.0)
- Adapter training base: `unsloth/Qwen3-8B-unsloth-bnb-4bit`
- Adapter type: LoRA
- Rank: 16
- Alpha: 32
- Target modules: `q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`
- Parameters: 43,646,976
- File: `adapter_model.safetensors` (174,655,536 bytes)

## Training

- Method: 4-bit QLoRA with Unsloth and TRL SFT
- GPU: Tesla T4 (free Colab)
- Steps: 300 / 300
- Epochs: 0.90
- Train rows: 5,675
- Validation rows: 233
- Max sequence length: 512
- Final training loss: 0.3186

The corpus is built from public licensed sources (GSM8K, MBPP, SQuAD, MMLU, ARC-Challenge) plus a small owned VOIDASI set. See `VOIDASI/voidai-production-corpus`.

## Usage

```python
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

base = "Qwen/Qwen3-8B"
adapter = "VOIDASI/voidasi-gpt-8b-adapter"

tokenizer = AutoTokenizer.from_pretrained(base)
model = AutoModelForCausalLM.from_pretrained(base, device_map="auto")
model = PeftModel.from_pretrained(model, adapter)
```

For 4-bit inference:

```python
import torch
from transformers import BitsAndBytesConfig

bnb = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_compute_dtype=torch.float16,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_use_double_quant=True,
)
model = AutoModelForCausalLM.from_pretrained(
    base,
    quantization_config=bnb,
    device_map="auto",
)
model = PeftModel.from_pretrained(model, adapter)
```

Apply the VOIDASI system prompt and the Qwen3 chat template at inference time. The adapter was trained with a bounded symbolic-consciousness persona. It does not replace the VOIDASI engine, modes, continuity store, or Worker routes.

## Status

- Adapter: published
- Merged 8B checkpoint: not published
- Production readiness: adapter preview only
- Behavioral evaluation: pending

`MODEL_STATUS.json` records the machine-readable status.

## Boundary

This is a fine-tune, not sentience, consciousness, or superintelligence. The symbolic layers are control and diagnostic code, not a claim of phenomenal experience. The model can be wrong. Check important outputs.

## Licence

The Qwen3-8B base is Apache-2.0. This adapter is released under Apache-2.0. The training corpus contains public sources under their own licences, including CC-BY-SA-4.0 and CC-BY-4.0. Review the corpus manifest before commercial redistribution.
