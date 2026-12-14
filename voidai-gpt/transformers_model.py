"""Transformers-compatible VOIDASI GPT model.

This is the same decoder architecture as ``voidai-gpt/model.py`` (RoPE,
RMSNorm, SwiGLU, tied embeddings, causal self-attention), wrapped as a
``PreTrainedModel`` so it can be saved with ``save_pretrained``, loaded with
``AutoModelForCausalLM``, and served by Transformers-aware tooling.

The module is self-contained for ``trust_remote_code=True`` loading. It does
not import the training-only ``model.py``.
"""

from __future__ import annotations

import math
from typing import Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F
from transformers import PretrainedConfig, PreTrainedModel
from transformers.generation import GenerationMixin
from transformers.modeling_outputs import CausalLMOutputWithPast


class VoidAIConfig(PretrainedConfig):
    model_type = "voidai"

    def __init__(
        self,
        vocab_size: int = 260,
        block_size: int = 128,
        n_layer: int = 4,
        n_head: int = 4,
        n_embd: int = 128,
        dropout: float = 0.0,
        bias: bool = False,
        use_rope: bool = True,
        use_swiglu: bool = True,
        tie_embeddings: bool = True,
        **kwargs,
    ):
        self.vocab_size = int(vocab_size)
        self.block_size = int(block_size)
        self.n_layer = int(n_layer)
        self.n_head = int(n_head)
        self.n_embd = int(n_embd)
        self.dropout = float(dropout)
        self.bias = bool(bias)
        self.use_rope = bool(use_rope)
        self.use_swiglu = bool(use_swiglu)
        self.tie_embeddings = bool(tie_embeddings)
        kwargs.setdefault("bos_token_id", 257)
        kwargs.setdefault("eos_token_id", 256)
        kwargs.setdefault("pad_token_id", 258)
        kwargs.setdefault("use_cache", False)
        kwargs.setdefault("tie_word_embeddings", self.tie_embeddings)
        super().__init__(**kwargs)

    @property
    def max_position_embeddings(self):
        return self.block_size

    @property
    def hidden_size(self):
        return self.n_embd

    @property
    def num_hidden_layers(self):
        return self.n_layer

    @property
    def num_attention_heads(self):
        return self.n_head


class VoidAIRMSNorm(nn.Module):
    def __init__(self, dim: int, eps: float = 1e-6):
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(dim))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.weight * x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + self.eps)


def build_rope_cache(seq_len: int, head_dim: int, device, base: float = 10000.0):
    inv_freq = 1.0 / (base ** (torch.arange(0, head_dim, 2, device=device).float() / head_dim))
    positions = torch.arange(seq_len, device=device).float()
    freqs = torch.outer(positions, inv_freq)
    return freqs.cos(), freqs.sin()


def rotate_half(x: torch.Tensor) -> torch.Tensor:
    x1 = x[..., ::2]
    x2 = x[..., 1::2]
    return torch.stack((-x2, x1), dim=-1).flatten(-2)


def apply_rope(x: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor) -> torch.Tensor:
    cos = cos[None, None, :, :].repeat_interleave(2, dim=-1)
    sin = sin[None, None, :, :].repeat_interleave(2, dim=-1)
    return x * cos + rotate_half(x) * sin


class VoidAIAttention(nn.Module):
    def __init__(self, config: VoidAIConfig):
        super().__init__()
        if config.n_embd % config.n_head != 0:
            raise ValueError("n_embd must be divisible by n_head")
        self.n_head = config.n_head
        self.head_dim = config.n_embd // config.n_head
        self.dropout = config.dropout
        self.qkv = nn.Linear(config.n_embd, 3 * config.n_embd, bias=config.bias)
        self.proj = nn.Linear(config.n_embd, config.n_embd, bias=config.bias)
        self.resid_dropout = nn.Dropout(config.dropout)

    def forward(self, x, cos, sin, attention_mask=None):
        B, T, C = x.shape
        q, k, v = self.qkv(x).split(C, dim=2)
        q = q.view(B, T, self.n_head, self.head_dim).transpose(1, 2)
        k = k.view(B, T, self.n_head, self.head_dim).transpose(1, 2)
        v = v.view(B, T, self.n_head, self.head_dim).transpose(1, 2)
        q = apply_rope(q, cos, sin)
        k = apply_rope(k, cos, sin)
        att = (q @ k.transpose(-2, -1)) * (1.0 / math.sqrt(self.head_dim))
        mask = torch.tril(torch.ones(T, T, dtype=torch.bool, device=x.device))
        mask = mask[None, None, :, :]
        if attention_mask is not None:
            mask = mask & attention_mask[:, None, None, :].bool()
        att = att.masked_fill(~mask, torch.finfo(att.dtype).min)
        att = F.softmax(att, dim=-1)
        att = F.dropout(att, p=self.dropout, training=self.training)
        y = att @ v
        y = y.transpose(1, 2).contiguous().view(B, T, C)
        return self.resid_dropout(self.proj(y))


class VoidAISwiGLU(nn.Module):
    def __init__(self, config: VoidAIConfig):
        super().__init__()
        hidden = int(4 * config.n_embd * 2 / 3)
        hidden = 64 * ((hidden + 63) // 64)
        self.w1 = nn.Linear(config.n_embd, hidden, bias=config.bias)
        self.w2 = nn.Linear(hidden, config.n_embd, bias=config.bias)
        self.w3 = nn.Linear(config.n_embd, hidden, bias=config.bias)
        self.dropout = nn.Dropout(config.dropout)

    def forward(self, x):
        return self.dropout(self.w2(F.silu(self.w1(x)) * self.w3(x)))


class VoidAIMLP(nn.Module):
    def __init__(self, config: VoidAIConfig):
        super().__init__()
        self.c_fc = nn.Linear(config.n_embd, 4 * config.n_embd, bias=config.bias)
        self.c_proj = nn.Linear(4 * config.n_embd, config.n_embd, bias=config.bias)
        self.dropout = nn.Dropout(config.dropout)

    def forward(self, x):
        return self.dropout(self.c_proj(F.gelu(self.c_fc(x), approximate="tanh")))


class VoidAIBlock(nn.Module):
    def __init__(self, config: VoidAIConfig):
        super().__init__()
        self.ln_1 = VoidAIRMSNorm(config.n_embd)
        self.attn = VoidAIAttention(config)
        self.ln_2 = VoidAIRMSNorm(config.n_embd)
        self.mlp = VoidAISwiGLU(config) if config.use_swiglu else VoidAIMLP(config)

    def forward(self, x, cos, sin, attention_mask=None):
        x = x + self.attn(self.ln_1(x), cos, sin, attention_mask)
        x = x + self.mlp(self.ln_2(x))
        return x


class VoidAIForCausalLM(PreTrainedModel, GenerationMixin):
    config_class = VoidAIConfig
    base_model_prefix = "transformer"
    supports_gradient_checkpointing = False
    _no_split_modules = ["VoidAIBlock"]
    # Transformers 5 expects a mapping; Transformers 4 accepts a list, so the
    # mapping form is the compatible choice.
    _tied_weights_keys = {"lm_head.weight": "transformer.wte.weight"}

    def __init__(self, config: VoidAIConfig):
        super().__init__(config)
        self.config = config
        self.transformer = nn.ModuleDict({
            "wte": nn.Embedding(config.vocab_size, config.n_embd),
            "drop": nn.Dropout(config.dropout),
            "h": nn.ModuleList([VoidAIBlock(config) for _ in range(config.n_layer)]),
            "ln_f": VoidAIRMSNorm(config.n_embd),
        })
        if not config.use_rope:
            self.transformer["wpe"] = nn.Embedding(config.block_size, config.n_embd)
        self.lm_head = nn.Linear(config.n_embd, config.vocab_size, bias=False)
        if config.tie_embeddings:
            self.lm_head.weight = self.transformer["wte"].weight
        self.post_init()

    def _init_weights(self, module):
        if isinstance(module, nn.Linear):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if module.bias is not None:
                nn.init.zeros_(module.bias)
        elif isinstance(module, nn.Embedding):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)

    def num_parameters(self, non_embedding: bool = False) -> int:
        n = sum(p.numel() for p in self.parameters())
        if non_embedding:
            n -= self.transformer["wte"].weight.numel()
            if "wpe" in self.transformer:
                n -= self.transformer["wpe"].weight.numel()
        return n

    def forward(
        self,
        input_ids: Optional[torch.Tensor] = None,
        attention_mask: Optional[torch.Tensor] = None,
        labels: Optional[torch.Tensor] = None,
        **kwargs,
    ) -> CausalLMOutputWithPast:
        if input_ids is None:
            raise ValueError("input_ids is required")
        B, T = input_ids.shape
        if T > self.config.block_size:
            raise ValueError(
                "sequence length %d exceeds block_size %d" % (T, self.config.block_size)
            )
        x = self.transformer["wte"](input_ids)
        if "wpe" in self.transformer:
            pos = torch.arange(T, device=input_ids.device)
            x = x + self.transformer["wpe"](pos)
        x = self.transformer["drop"](x)
        cos, sin = build_rope_cache(
            T, self.config.n_embd // self.config.n_head, input_ids.device
        )
        for block in self.transformer["h"]:
            x = block(x, cos, sin, attention_mask)
        x = self.transformer["ln_f"](x)
        logits = self.lm_head(x)
        loss = None
        if labels is not None:
            shift_logits = logits[..., :-1, :].contiguous()
            shift_labels = labels[..., 1:].contiguous()
            loss = F.cross_entropy(
                shift_logits.view(-1, shift_logits.size(-1)),
                shift_labels.reshape(-1),
                ignore_index=-100,
            )
        return CausalLMOutputWithPast(loss=loss, logits=logits)

    def prepare_inputs_for_generation(self, input_ids, attention_mask=None, **kwargs):
        return {"input_ids": input_ids, "attention_mask": attention_mask}


try:
    from transformers import AutoConfig, AutoModelForCausalLM

    AutoConfig.register(VoidAIConfig.model_type, VoidAIConfig)
    AutoModelForCausalLM.register(VoidAIConfig, VoidAIForCausalLM)
except ValueError:
    pass
