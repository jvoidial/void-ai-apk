---
title: VOIDASI BOT
emoji: 🤖
colorFrom: indigo
colorTo: blue
sdk: static
pinned: false
license: gpl-3.0
short_description: Terminal, desktop, Android, and iOS BOT surfaces
---

# VOIDASI BOT

Public landing page for the VOIDASI BOT surfaces. It links the terminal,
desktop, Android, and iOS packages to the latest GitHub release and the
VOIDASI GPT model on Hugging Face.

- Source: <https://github.com/jvoidial/void-ai-apk>
- GPT weights: <https://huggingface.co/VOIDASI/voidasi-gpt-0.6b>
- GPT page: <https://huggingface.co/spaces/VOIDASI/voidasi-gpt>
- System map: <https://huggingface.co/spaces/VOIDASI/voidasi-system>
- Releases: <https://github.com/jvoidial/void-ai-apk/releases>

`releases.json` is refreshed from the GitHub release API by the
`Sync Hugging Face Spaces` workflow after each published release. Binaries stay
on GitHub. This Space is an index, not a model or a credential store.

BOT uses the same Worker, VOIDASI GPT route, and PHB modes as the apps. It does
not embed provider keys. The public own checkpoints are the 0.9M tiny pipeline
check and the 0.6B Qwen3 LoRA preview; the full 8B-20B QLoRA build runs in
the GitHub `build-astra.yml` workflow on a self-hosted CUDA runner. The 18
facets include MNIST/NIST evaluation, Transformer engineering, and
self-sufficiency. The paper trading desk is a simulator, not financial advice.
Symbolic layers are control and visualization constructs, not physics,
medicine, sentience, or a portal.
