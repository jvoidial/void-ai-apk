# Free hosted production lane

This lane needs no GPU and no Hugging Face billing. It uses a free Groq or
OpenRouter key against an OpenAI-compatible endpoint.

## Run

<https://colab.research.google.com/github/jvoidial/void-ai-apk/blob/main/notebooks/VOIDASI-PRODUCTION-FREE.ipynb>

The first cell asks for a key. Use a Colab secret named `GROQ_API_KEY` or
`OPENROUTER_API_KEY`, or paste the key only into the `getpass` prompt.

- Groq key: <https://console.groq.com/keys>
- OpenRouter key: <https://openrouter.ai/keys>

Models:

- Groq: `openai/gpt-oss-120b`, then `llama-3.3-70b-versatile`
- OpenRouter: `nvidia/nemotron-3.5-lightning:free`, then
  `meta-llama/llama-3.3-70b-instruct:free`

## Limits

- Hosted free tier, not the VOIDASI fine-tune and not local weights.
- Rate limits, model availability, and terms can change.
- A gate pass is evidence for the fixed 26 prompts only.
- No 60k tok/s claim.

For the Hugging Face hosted 35B lane, see `docs/HF_HOSTED.md`. For the T4
lane, see `docs/QWEN4_T4.md`.
