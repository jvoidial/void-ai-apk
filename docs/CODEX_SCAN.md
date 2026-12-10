# Codex, Scroll, and Layer Scan

`python-src/voidai/codex.py` is a bounded historical, scientific, and literary
reference layer. It covers Houdini, the Da Vinci codices, historical Jesus
research, DNA, the Dead Sea Scrolls, Nag Hammadi, the Gospel of Thomas, the Book
of Enoch, the Gospel of Mary, the Voynich manuscript, the Ripley Scroll, the
Emerald Tablet, and Codex Gigas.

The scan labels each entry as `history`, `belief`, `legend`, `fiction`,
`science`, or `culture`. It separates:

- `inside`: text and image content
- `outside`: provenance, date, and custody
- `science`: whether the entry is a scientific subject
- `symbolic`: the VOIDAI context label

Every entry reports `secrets: []`, `unlock_claim: false`, and
`dna_unlock: false`. The scan found zero verified secret, consciousness unlock,
or DNA unlock claims. Undeciphered texts stay undeciphered.

## Commands

```bash
PYTHONPATH=python-src python3 -m voidai codex
PYTHONPATH=python-src python3 -m voidai codex audit
PYTHONPATH=python-src python3 -m voidai codex "Houdini"
PYTHONPATH=python-src python3 -m voidai codex "DNA"
PYTHONPATH=python-src python3 -m voidai codex "Da Vinci"
```

VOIDAI BOT:

```text
/codex
/codex audit
/codex Houdini
/codex DNA
```

## All-mode context

`codex.context(text)` detects up to six codex entries in a user turn and adds a
compact `[CODEX SCAN]` block. `chat.answer()` and `VoidBot._compose_prompt()`
append it in every local mode. The block always includes `secrets=none`,
`unlock=no`, and `dna_unlock=no`.

The place-state scan remains the location layer for the 81-entry sacred
geography catalog. This codex scan is the text, person, book, and scroll layer.
Neither scan claims a real unlock, hidden portal, DNA activation, or
supernatural message.
