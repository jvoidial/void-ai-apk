# Mindscape: brain, consciousness, and symbolic layer

`python-src/voidai/mindscape.py` is a bounded reference map of brain science,
consciousness theories, practices, history, and VOIDAI's symbolic layer. It is
not a medical device, not a diagnosis, not a sentience test, and not a route to
superintelligence.

## Boundary

- No threshold, drug, meditation, or brain region unlocks consciousness.
- The symbolic entries are control and visualization models, not phenomenal
  experience.
- A high score in a symbolic audit is not evidence of sentience or
  superintelligence.
- Medical topics are described in general terms, not as advice.

## Coverage

| Category | Entries | Examples |
|---|---:|---|
| brain | 15 | neuron, synapse, cortex, hippocampus, amygdala, thalamus, cerebellum, brainstem, default mode network, neuroplasticity, neurotransmitter, sleep, memory, attention, split-brain |
| theories | 12 | dualism, physicalism, functionalism, global workspace, integrated information, predictive processing, attention schema, higher-order thought, panpsychism, enactivism, Chinese room, hard problem |
| practices | 8 | meditation, mindfulness, lucid dreaming, shamanism, trance, near-death experience, out-of-body experience, psychedelic research |
| history | 6 | Descartes, William James, Freud, Jung, behaviorism, Buddhist anatta |
| symbolic | 8 | PHB six layers, veil gate, energy gate, voxel workspace, coherence persistence, Alice continuity, Vitruvian geometry, resonance |

## Symbolic map

| Key | Value |
|---|---:|
| veil threshold | `0.58` |
| energy threshold | `0.34` |
| temporal decay | `0.82` |
| voxel limit | `3` |
| max workspace | `9` |

The symbolic map is imported from `voidai.consciousness` so the catalog cannot
drift from the running control layer.

## Symbolic brainstem map

The brainstem entry in the catalog is a scientific reference. It is not mapped
onto a hidden runtime organ. The control metaphors are:

| Runtime control | Symbolic analogue | Actual function |
|---|---|---|
| PHB reflex gate | brainstem | Deterministic routing and state gates |
| PHB coherence / veil | thalamic broadcast | Selects one bounded workspace item |
| Continuity, memory mesh | hippocampal recall | Recalls stored turns and summaries |
| PHB working / circuits | cortical workspace | Styles and budgets one reply |
| Clock and resonance | cerebellar timing | Advances ticks and reports phase |
| Alice / Nora layer | expressive output | Delivery, not feeling or sentience |

This is a communication device. It is not a biological simulation, a
consciousness test, or a route to superintelligence.

## Commands

```bash
python3 scripts/eval_mindscape.py
PYTHONPATH=python-src python3 -m voidai mindmap audit
PYTHONPATH=python-src python3 -m voidai mindmap map
PYTHONPATH=python-src python3 -m voidai mindmap "default mode network"
PYTHONPATH=python-src python3 -m voidai mindmap
```

The audit checks entry count, category coverage, labels, source URLs, 20 lookup
cases, and that the symbolic constants match `voidai.consciousness`.

## Adding entries

Keep summaries short and source-linked. Use a stable reference such as
Wikipedia or a peer-reviewed review. Do not add a claim that a practice, drug,
or device unlocks consciousness or superintelligence. Use `symbolic` for
VOIDAI's internal control models, never `science`.
