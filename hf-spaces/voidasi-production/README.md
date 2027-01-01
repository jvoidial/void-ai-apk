---
title: VOIDASI Production
emoji: 🥇
colorFrom: gray
colorTo: gray
sdk: gradio
app_file: app.py
pinned: false
license: gpl-3.0
short_description: VOIDASI production client with free hosted models
---

# VOIDASI Production

A hosted VOIDASI chat client. It runs on a free CPU Space and calls a free
Groq or OpenRouter model through an OpenAI-compatible endpoint.

- Source: <https://github.com/jvoidial/void-ai-apk>
- Organisation: <https://huggingface.co/VOIDASI>

This is not the VOIDASI fine-tune and not local inference. It is a production
client with provider rate limits. A gate pass is evidence for the fixed prompt
suite only.

Add `GROQ_API_KEY` or `OPENROUTER_API_KEY` as a Space secret. Never put a key
in this repository. Optionally set `GROQ_MODEL` or `OPENROUTER_MODEL` to change
the default fallback order.
