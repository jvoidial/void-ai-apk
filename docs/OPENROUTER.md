# OpenRouter privacy and DPA controls

OpenRouter updated its [Privacy Policy](https://openrouter.ai/privacy) on
2026-12-02. The updated [Data Processing Agreement](https://openrouter.ai/data-processing-agreement)
is dated 2026-12-02 and takes effect 2027-01-10. This page describes the
technical controls in VOIDAI and the operator steps that remain outside the
code. It is not legal advice. The full provider inventory is in
[COMPLIANCE.md](COMPLIANCE.md); a hosted deployment should publish
[PRIVACY.md](PRIVACY.md) and [TERMS.md](TERMS.md).

## What the app sends

The Worker, CLI, SDK, backend, and search helper send chat prompts and model
responses to OpenRouter only when `OPENROUTER_API_KEY` is set and OpenRouter is
selected by the normal fallback order. They send no payment card data, no
OpenRouter account password, and no provider key other than the OpenRouter key
in the Authorization header.

The app does not use OpenRouter web search, plugins, or server tools. Web search
uses the separate Tavily/DuckDuckGo path. ZDR therefore applies to the model
inference request, not to those separate search providers.

## Defaults in this repository

Every OpenRouter request includes:

```json
{
  "provider": {
    "data_collection": "deny",
    "zdr": true
  }
}
```

- `data_collection: "deny"` excludes endpoints that store prompts
  non-transiently or may train on them.
- `zdr: true` routes only to Zero Data Retention endpoints, subject to the
  account's Safety Retention setting.
- The default is `global`, which uses `https://openrouter.ai/api/v1` and is
  available worldwide, subject to OpenRouter's own availability. The app does
  not add a country allowlist or geoblock.
- `OPENROUTER_REGION=auto` is an opt-in EU routing aid. It sends
  EU/EEA/UK/CH requests to `https://eu.openrouter.ai/api/v1` and all other
  requests to the global endpoint. Set `OPENROUTER_REGION=eu` or `us` to force
  one regional endpoint.
- If no EU endpoint can serve the model, the EU request fails. The Worker then
  uses the remaining providers; it does not retry the same prompt on the global
  OpenRouter endpoint.

Environment variables:

| Variable | Default | Purpose |
| --- | --- | --- |
| `OPENROUTER_REGION` | `global` | `global`, `eu`, `us`, or `auto` |
| `OPENROUTER_ZDR` | `on` | Set `off` only for non-sensitive public workloads |
| `OPENROUTER_DATA_COLLECTION` | `deny` | Set `allow` only for non-sensitive public workloads |
| `OPENROUTER_EU_BASE_URL` | `https://eu.openrouter.ai/api/v1` | Override the EU endpoint |
| `OPENROUTER_US_BASE_URL` | `https://us.openrouter.ai/api/v1` | Override the US endpoint |
| `OPENROUTER_BASE_URL` | `https://openrouter.ai/api/v1` | Override the global endpoint |

The Python SDK and Worker both default to `global`, so the service stays
available to users in every country. Set `OPENROUTER_REGION=auto` on the Worker
to use `request.cf.country` for EU routing, or `eu` for an EU-only deployment.
In-region routing covers API payloads; OpenRouter account, billing, and
operational records may still be processed in the US.

## Global availability

The default `global` endpoint has no VOIDAI country allowlist. The app does not
geoblock users, and the Worker does not reject requests by country. The EU
routing path is an opt-in feature for residency, not a worldwide restriction.

If you serve a global audience and do not need EU residency, keep
`OPENROUTER_REGION=global` (or unset it). If you enable `auto` or `eu`, EU
requests require an OpenRouter Business or Enterprise plan with in-region
routing. Without that plan, those requests fail closed instead of silently
using the global endpoint.

Scope limit: region routing applies only to OpenRouter. The Worker can still
fall back to Groq, Gemini, Workers AI, or the local answer path, and those
providers are not region-pinned. If you need EU-only processing end to end,
remove the non-EU provider keys from that deployment or use a dedicated
EU-only Worker. `OPENROUTER_REGION=eu` alone does not make the whole app
EU-only.

## Own model through OpenRouter

OpenRouter routes model ids in its catalog. It does not ingest an arbitrary
Hugging Face repository or call a private endpoint. To use a VOIDASI model
through OpenRouter, the model must first be available from a provider that
OpenRouter lists. Until then, host the merged weights on a Hugging Face
Inference Endpoint and point the Worker at that endpoint directly with
`OWN_MODEL_URL`; see [OWN_MODEL.md](OWN_MODEL.md).

If OpenRouter does list the model, set the Worker secrets to the API root and
the exact model id:

```bash
npx wrangler secret put OWN_MODEL_URL   # https://openrouter.ai/api
npx wrangler secret put OWN_MODEL_NAME  # the OpenRouter model id
npx wrangler secret put OWN_MODEL_KEY   # OPENROUTER_API_KEY
npx wrangler secret put OWN_MODEL_PRIMARY # 1
```

The Worker detects an `openrouter.ai` host and adds the same `provider` block
to `OWN_MODEL_*` calls that it adds to `callOpenRouter`: `data_collection` is
`deny` and `zdr` is `true` by default. The direct endpoint route avoids
OpenRouter entirely if you do not want that intermediary.

## Operator checklist

1. Review the updated OpenRouter DPA. It is incorporated into the OpenRouter
   terms, so accepting the terms is the acceptance path; record the date and
   keep a copy for your records.
2. Confirm the plan. OpenRouter in-region routing is a Business/Enterprise
   feature; Business is self-serve. If the account does not have it, EU
   requests will fail closed.
3. If you need EU residency for people in the EU, EEA, UK, or Switzerland,
   set `OPENROUTER_REGION=auto` on the Worker or `eu` for a forced EU-only
   deployment, and use an EU-eligible model. Do not point those requests at the
   US endpoint. If you need the DPA's EU-only processing addendum (Exhibit A),
   elect it in writing with OpenRouter.
4. Keep `OPENROUTER_ZDR=on` and `OPENROUTER_DATA_COLLECTION=deny` for any
   workload that may contain personal data. These defaults can reduce the
   number of available free models. The app then falls back to Groq, Gemini,
   Workers AI, or the local answer path.
5. Do not submit special-category or sensitive personal data. The app cannot
   reliably detect it, and the OpenRouter DPA restricts some categories
   outright. If a sensitive-data use case is unavoidable, review the DPA's
   sensitive-data section and use ZDR-only routing with tools and features
   disabled.
6. Review the other providers separately. Groq, Gemini, Workers AI, Tavily,
   Supabase, and Cloudflare have their own terms and data locations. The
   OpenRouter DPA does not cover them.
7. Re-check this page after an OpenRouter DPA update. A material adverse update
   is supposed to arrive by email at least 30 days before it takes effect.

## Privacy Policy note

The 2026-12-02 Privacy Policy describes advertising measurement on OpenRouter's
own website and apps. VOIDAI has no OpenRouter ad SDK, cookie, or conversion
pixel, so that part does not change the API client. It does mean that visiting
`openrouter.ai` in a browser is governed by OpenRouter's cookie and privacy
choices.

## What the code cannot do

The code cannot accept a DPA on the account holder's behalf, verify the
account's plan, or decide whether a prompt contains personal data. Those are
operator decisions. The defaults here are conservative, but they are not a
compliance certification.
