# Premium Astra API access

Status: opt-in, disabled by default.

VOIDAI can call OpenAI GPT-6.3 Astra through OpenRouter. This is API access
only. It does not download weights, training data, hidden reasoning, or grant
distillation rights.

The existing Groq -> OpenRouter -> Gemini -> Workers AI routing, keys, modes,
PHB persona, and VOIDAI/VOIDAI BOT packaging stay unchanged. Premium requests
are explicit and only use the OpenRouter key already configured.

## Why this exists

GPT-6.3 Astra exposes capabilities that are useful to route to:

- 1,050,000-token context
- 128,000-token output
- reasoning effort levels
- tool calling and structured outputs
- text, image, file, and audio input
- web search and apply-patch tools
- a cheaper asynchronous batch variant

These are product features. They do not transfer model weights into VOIDASI GPT.

## Enable it

Set these in the Worker or local environment:

```text
PREMIUM_ENABLED=1
PREMIUM_MODEL=openai/gpt-6.3-astra
PREMIUM_REASONING_EFFORT=medium
PREMIUM_MAX_OUTPUT_TOKENS=8192
```

Keep `OPENROUTER_API_KEY` as the only new provider key. Do not add an OpenAI key
unless you deliberately switch away from OpenRouter.

For local CLI/SDK use:

```text
VOIDAI_PREMIUM_ENABLED=1
VOIDAI_PREMIUM_MODEL=openai/gpt-6.3-astra
VOIDAI_PREMIUM_REASONING_EFFORT=medium
VOIDAI_PREMIUM_MAX_OUTPUT_TOKENS=8192
VOIDAI_PREMIUM_MAX_INPUT_CHARS=180000
```

## Worker request

Send `premium: true` on a chat request:

```json
{
  "premium": true,
  "mode": "deep",
  "reasoning_effort": "high",
  "response_format": { "type": "json_object" },
  "messages": [{ "role": "user", "content": "..." }]
}
```

Premium routing is available for `deep`, `coder`, `github`, and `builder`. Other
modes keep their current routing. If the premium call fails, the normal fallback
path still runs.

`tools`, `tool_choice`, `verbosity`, and `response_format` are passed to
OpenRouter when supplied. They are not added to requests that do not ask for
them. When the model returns tool calls without text, the Worker returns the
calls and the SDK exposes them as `ChatResult.tool_calls`. VOIDAI does not
execute tools automatically; the caller decides what to run.

The Worker caps premium output at 8,192 tokens so a bad request cannot create a
large bill. Lower `PREMIUM_MAX_OUTPUT_TOKENS` if you need a tighter cap. Direct
SDK calls can pass a larger `max_tokens` when you control the client.

## SDK

```python
client.chat(
    messages,
    model="openai/gpt-6.3-astra",
    reasoning_effort="high",
    response_format={"type": "json_object"},
)
```

## Batch evaluation

Use `openai/gpt-6.3-astra:batch` for offline evaluation and bulk analysis. Do
not use the batch model for interactive chat.

## Boundaries

- API access only.
- No model weights.
- No training data.
- No hidden reasoning extraction.
- No distillation into a competing model without written permission.
- No change to the existing keys, URLs, modes, or persona.
- No claim that premium routing makes VOIDASI GPT the same model.

OpenAI's terms apply through OpenRouter. Cloudflare and OpenRouter are gateways;
they cannot grant rights to OpenAI's weights.
