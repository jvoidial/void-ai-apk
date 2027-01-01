"""Tokenizers for VOIDAI GPT.

The default byte tokenizer has zero external dependencies and round-trips any
UTF-8 text. A GPT-2 BPE tokenizer is available when `transformers` is installed.
"""

from __future__ import annotations

import json
import os
from pathlib import Path


class ByteTokenizer:
    name = "byte"
    vocab_size = 260
    bos_token_id = 257
    eos_token_id = 256
    pad_token_id = 258

    def encode(self, text: str, add_bos: bool = False, add_eos: bool = False) -> list[int]:
        ids = list(text.encode("utf-8"))
        if add_bos:
            ids = [self.bos_token_id] + ids
        if add_eos:
            ids = ids + [self.eos_token_id]
        return ids

    def decode(self, ids) -> str:
        data = bytes(int(i) for i in ids if 0 <= int(i) < 256)
        return data.decode("utf-8", errors="replace")

    def save(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps({"type": self.name, "vocab_size": self.vocab_size}), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data.get("type") == "gpt2":
            return GPT2Tokenizer()
        return cls()


class GPT2Tokenizer:
    name = "gpt2"

    def __init__(self):
        from transformers import GPT2TokenizerFast
        self._tok = GPT2TokenizerFast.from_pretrained(
            "gpt2", revision=os.environ.get("VOIDAI_GPT2_REVISION", "main")
        )
        self.vocab_size = len(self._tok)
        self.bos_token_id = self._tok.eos_token_id
        self.eos_token_id = self._tok.eos_token_id
        self.pad_token_id = self._tok.eos_token_id

    def encode(self, text: str, add_bos: bool = False, add_eos: bool = False) -> list[int]:
        ids = self._tok.encode(text)
        if add_bos:
            ids = [self.bos_token_id] + ids
        if add_eos:
            ids = ids + [self.eos_token_id]
        return ids

    def decode(self, ids) -> str:
        return self._tok.decode([int(i) for i in ids], skip_special_tokens=True)

    def save(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps({"type": self.name, "vocab_size": self.vocab_size}), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path):
        return cls()


def load_tokenizer(path: str | Path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("type") == "gpt2":
        return GPT2Tokenizer()
    return ByteTokenizer()
