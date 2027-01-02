# Compliance and terms inventory

This page is an engineering compliance checklist, not legal advice and not a
certification. It records the providers VOIDAI uses, the terms that apply, the
controls already in the code, and the actions an operator must take before a
public deployment.

Last reviewed: 2026-12-06.

## Status

- No SOC 2, ISO 27001, HIPAA, GDPR, CCPA, or PCI certification is claimed.
- VOIDAI is a general-purpose assistant. It is not a medical device, law
  practice, financial adviser, or emergency service.
- The app does not sell personal data and does not include an advertising SDK.
- The source is `MIT`. The combined Android, desktop, and terminal binaries
  ship under the same terms, with the notices for the Apache-2.0 and LGPL
  components they include.
- Public app distribution is by GitHub release and sideload. MIT carries no
  store-distribution conflict, so an App Store or Play build needs the usual
  review, permissions, and privacy work rather than a licensing review.

## Data flow

| Surface | Data | Destination | Notes |
|---|---|---|---|
| Chat | Prompts, replies, mode, optional user id | Cloudflare Worker, then a model provider | Memory is enabled only for signed-in users |
| Local history | Conversations, settings, BOT OPS state | Browser `localStorage` or app storage | Cleared by the user; not sent unless the user sends it |
| Account | GitHub identity, email or JWT `sub` | Supabase Auth | OAuth scopes should stay minimal |
| Legal acceptance | User or device id, terms and privacy versions, timestamp, IP, user agent | Supabase | Write-only evidence table; service-role Worker token; no public read policy |
| Memory | Reflections, working memory, self-narrative, intent state, conversation archive | Supabase | Per-user rows; production needs RLS and a service-role Worker token |
| Images | Prompt and generated image | Cloudflare Workers AI or Pollinations | Image prompts are user content |
| Vision | Downscaled image plus prompt | Groq, OpenRouter, Gemini, or Workers AI | Raw image data is not added to chat history |
| Voice | Microphone audio | Local STT URL or the browser speech API | Voice is opt-in; no audio is stored by VOIDAI |
| Search | Query text | Tavily, Serper, DuckDuckGo, or Google | Search providers have their own terms |
| Weather and places | Place text or coordinates | Open-Meteo, Nominatim, postcodes.io, Zippopotam.us | Attribution and non-commercial limits apply to Open-Meteo |
| Protein | Amino-acid sequence | ESM Atlas / ESMFold or the configured design backend | Benign-target attestation and blocklist apply |
| Models | Weights and model card | Hugging Face | Optional; subject to HF terms and regional availability |
| Static assets | Three.js, KaTeX | jsDelivr CDN | Integrity attributes are used |

## Provider terms

| Provider | Used for | Terms | Privacy | Key obligations |
|---|---|---|---|---|
| Groq | Primary chat | https://groq.com/terms-of-use/ | https://groq.com/privacy-policy/ | Lawful use, rate limits, no reverse engineering, provider data policy |
| OpenRouter | Fallback chat, optional research, opt-in GPT-6.3 Astra | https://openrouter.ai/terms | https://openrouter.ai/privacy | DPA, ZDR, `data_collection: deny`, region routing, no web tools unless explicitly requested |
| OpenRouter DPA | Data processing | https://openrouter.ai/data-processing-agreement | Same | Accept the DPA, confirm plan, handle sensitive data |
| Google Gemini API | Fallback chat, vision, translation | https://ai.google.dev/gemini-api/terms | https://policies.google.com/privacy | No sensitive data, safety settings, usage limits |
| Cloudflare Workers / Workers AI | Gateway, image generation, hosting | https://www.cloudflare.com/website-terms/ | https://www.cloudflare.com/privacypolicy/ | Acceptable use, billing, no abuse, no credential leakage |
| Supabase | Auth, database, memory | https://supabase.com/terms | https://supabase.com/privacy | DPA at https://supabase.com/legal/dpa, RLS, region, backups |
| GitHub | OAuth sign-in, releases | https://docs.github.com/en/site-policy/github-terms/github-terms-of-service | https://docs.github.com/en/site-policy/privacy-policies/github-privacy-statement | Minimal scopes, token secrecy, acceptable use |
| Hugging Face | Optional full-weight hosting | https://huggingface.co/terms-of-service | https://huggingface.co/privacy | Content policy at https://huggingface.co/content-policy, model card, licence, regional limits |
| Tavily | Research search | https://www.tavily.com/terms | https://www.tavily.com/privacy | Query limits, attribution, no unlawful use |
| Serper | Optional Google search | https://serper.dev/terms | https://serper.dev/privacy | Query limits, no resale or abuse |
| DuckDuckGo | Fallback search | https://duckduckgo.com/terms | https://duckduckgo.com/privacy | No automated abuse, attribution |
| Pollinations | Image fallback | https://pollinations.ai/terms | https://pollinations.ai/privacy | No illegal or abusive prompts, rate limits |
| ESM Atlas / ESMFold | Protein folding | https://esmatlas.com/about | https://github.com/facebookresearch/esm | CC BY 4.0 attribution, fair use, no wet-lab claim |
| Open-Meteo | Weather | https://open-meteo.com/en/licence | Same | CC BY 4.0 attribution; free tier is non-commercial |
| OpenStreetMap Nominatim | Place lookup | https://operations.osmfoundation.org/policies/nominatim/ | https://osmfoundation.org/wiki/Privacy_Policy | Attribution, low request rate, no bulk geocoding |
| Wikimedia | Knowledge, books, atlas | https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use | https://foundation.wikimedia.org/wiki/Policy:Privacy_policy | CC BY-SA attribution and share-alike for derived text |
| jsDelivr | Three.js and KaTeX | https://www.jsdelivr.com/terms | https://www.jsdelivr.com/privacy-policy | Keep MIT notices and integrity attributes |
| Apple | iOS distribution | https://developer.apple.com/app-store/review/guidelines/ | https://www.apple.com/legal/privacy/ | Apple App Store review, permissions, sideload policy |
| Google Play | Optional Android store | https://play.google.com/about/developer-content-policy/ | https://policies.google.com/privacy | Data safety form, permissions, privacy policy |
| OpenAI API | Optional provider | https://openai.com/policies/terms-of-use/ | https://openai.com/policies/privacy-policy/ | No competing-model training, no sensitive data |
| DeepSeek API | Optional provider | https://cdn.deepseek.com/policies/en-US/deepseek-open-platform-terms-of-service.html | https://cdn.deepseek.com/policies/en-US/deepseek-privacy-policy.html | Provider terms, data location, no sensitive data |

## Open-source and model licences

- App source: `MIT`; see `LICENSE` and `LICENSING.md`.
- Android, desktop, and terminal binaries: `MIT`, plus the third-party notices
  for the Apache-2.0 and LGPL components. `LICENSE-GPL-3.0.txt` ships with the
  desktop archive for the LGPL-3.0 libraries.
- Third-party notices: `THIRD_PARTY_NOTICES.md`.
- Astra base: `Qwen/Qwen3-8B`, Apache 2.0. Keep the licence and NOTICE files
  with merged weights.
- VOIDAI GPT is a custom PyTorch architecture. It is not a Transformers
  checkpoint and must not be presented as one.
- Do not train on OpenAI API outputs, closed-model outputs, or another person's
  private conversations.
- Do not remove the Three.js, KaTeX, or other bundled MIT notices.
- Hosted service terms are a contract, not a replacement for MIT or Apache
  rights. Any proprietary weights or paid API need a separate written licence.
- The VOIDAI names and logo are covered by [TRADEMARK.md](../TRADEMARK.md). Use
  `™`, not `®`, until a registration is granted.
- Platform appeals, automation labels, restrictions, and false statements go in
  [EVIDENCE_LOG.md](EVIDENCE_LOG.md). Keep originals in the ignored
  `legal-evidence/` directory. See
  [UK_PLATFORM_ENFORCEMENT.md](UK_PLATFORM_ENFORCEMENT.md).

## Privacy baseline

The operator is the data controller for a hosted deployment. The code provides
controls, not a complete privacy programme.

- Lawful basis: consent, contract, or legitimate interests, depending on the
  deployment. The operator must document it.
- Data minimisation: do not ask for special-category data, government ids,
  health records, or credentials. The app cannot reliably detect them.
- Retention: local history stays until the user clears it. Supabase rows stay
  until the user deletes the conversation or the operator applies a retention
  policy. Provider retention follows each provider's terms.
- Access and portability: the app exports conversations; the CLI and SDK can
  read user data; Supabase can export rows.
- Deletion: the app deletes local conversations and archived conversations.
  Account deletion is not automated. The operator must delete the Supabase auth
  user and all rows for that user on request.
- Correction: users can edit or clear local history and start a new thread.
- Objection and restriction: users can sign out, disable memory, avoid optional
  features, or stop using the service.
- International transfers: Cloudflare, Supabase, model providers, search
  providers, and Hugging Face may process data outside the user's country. Use
  the EU options where required and record the transfer mechanism.
- Children: VOIDAI is not directed to children. The operator must set an age
  gate at 13 or 16 as local law requires.
- Terms evidence: use the first-run clickwrap and keep the server-side record
  (user or device id, versions, timestamp, IP, user agent). A local
  `localStorage` row alone is not server evidence.
- Sale and advertising: VOIDAI does not sell personal data and has no ad SDK.
  OpenRouter's website may use advertising measurement; the app does not load
  it.

See [PRIVACY.md](PRIVACY.md) for the notice template.

## Security baseline

- Provider keys stay in Worker secrets. The app carries only the Worker gate key
  and the Supabase anon key.
- Remote URLs must be HTTPS. Plain HTTP is for loopback or local development
  only.
- The Worker uses timing-safe gate comparisons, CORS allowlists, bounded input,
  and secret redaction.
- Supabase production must use RLS and a service-role Worker token. The default
  schema comments explain the guest-mode exception; guest mode is not suitable
  for a public multi-tenant deployment.
- Release assets are checked with `scripts/check_release_assets.py`,
  `scripts/verify_release_packages.py`, and `scripts/verify_pq_release.py`.
- Report vulnerabilities through `SECURITY.md`, not a public issue.
- Android requests only `INTERNET`, `ACCESS_NETWORK_STATE`, and `RECORD_AUDIO`.
  Photos come from the system file picker, so the app does not request
  `CAMERA`. iOS uses `PHPicker` for photos and declares microphone,
  speech-recognition, and photo-library usage strings. Live camera is disabled
  on iOS, so it does not request `NSCameraUsageDescription`.
- Android disables app backup with `android:allowBackup="false"`. The operator
  should exclude iOS app data from iCloud backup where local privacy requires
  it.

## AI-specific rules

- AI output is not professional advice. Medical, legal, financial, and safety
  decisions need a qualified human.
- The PHB, vortex, and symbolic layers are control and visualisation models.
  They are not sentience, physiology, quantum states, or physical measurements.
- Protein features are benign-target only. They refuse pathogen, toxin,
  virulence, and weaponisation work. Output is not wet-lab validated.
- Image generation blocks explicit and abusive prompts. The operator must add
  moderation if the public use case requires it.
- Do not impersonate OpenAI, xAI, Grok, or any other provider. VOIDAI Astra is
  not GPT-6 Astra.
- Label speculative, religious, and fictional content. Do not present it as
  verified fact.
- Do not describe VOIDAI as AGI, a person, sentient, or conscious in public
  materials unless there is defensible evidence. The code and docs describe a
  symbolic control and visualisation architecture, not sentience.
- Third-party platforms control their own moderation. The hosted terms include
  a platform-neutrality and non-retaliation clause, but it cannot bind a
  platform that has not accepted the terms, and it cannot override community
  standards, moderation decisions, or applicable law.
- The terms prohibit false statements that the operator is an automated account
  or bot. A platform's own automation label is still governed by that platform's
  rules and appeal process. Depending on jurisdiction, a false and damaging
  label may also support a separate defamation, unfair-competition, or consumer
  claim; this page is not legal advice.
- Released source and weights remain under their open licences. Hosted terms
  cannot revoke rights granted by `MIT`, `Apache-2.0`, or another model licence.

## Distribution and export

- GitHub Releases is the primary distribution channel. iOS IPAs are unsigned.
- Direct sideloading is the supported path; an App Store build needs the usual
  review, permissions, and privacy work.
- Google Play distribution needs a data safety form, permission review, and a
  privacy policy.
- The operator must comply with export controls and sanctions. Do not provide
  the service in a sanctioned country or to a sanctioned person where
  prohibited.
- The app adds no country allowlist, but that is not a legal authorisation to
  serve every jurisdiction. Provider availability and local law still apply.

## Known gaps and operator actions

1. Enable Supabase RLS and set a service-role Worker token for production.
2. Provide an account-deletion path that removes the auth user and all rows.
3. The shared UI now has a first-run terms and privacy clickwrap. Apply
   `supabase/legal_acceptances.sql` and set `SUPABASE_SERVICE_ROLE_KEY` so
   acceptances persist. Add an age gate if the deployment needs one.
4. Set a retention policy for reflections, working memory, archives, and logs.
5. Accept the OpenRouter DPA and confirm the plan and region.
6. Accept the Supabase DPA and record the version and date.
7. Review the Groq, Google, Cloudflare, Tavily, Serper, Pollinations, and ESM
   Atlas terms for the intended use.
8. Confirm the Open-Meteo licence. The free tier is non-commercial; use a paid
   plan or self-host for commercial use.
9. Restrict Android cleartext traffic and iOS arbitrary WebView loads for a
   production store build. Local STT and development hosts need an explicit
   exception.
10. Review the app-store build, permissions, and privacy labels.
11. Keep the Hugging Face model card, licence, and NOTICE files with any weights.
12. Run `python3 scripts/check_secrets.py` and the release verifiers before
    publishing.
13. Re-check this page after a provider terms change.

## Verification

```bash
python3 -m pytest -q
psql "$SUPABASE_DB_URL" -v ON_ERROR_STOP=1 -f supabase/legal_acceptances.sql
python3 scripts/check_secrets.py
python3 scripts/check_hf_model_card.py astra/MODEL_CARD.md
python3 scripts/verify_release_packages.py --version 1.8.55 --sdk-version 0.7.13 release-assets
python3 scripts/verify_pq_release.py \
  --manifest release-assets/release-manifest.json \
  --signature release-assets/release-manifest.json.mldsa65.sig \
  --public-key release-assets/ml-dsa-65-public.pem \
  --root release-assets \
  --require-all
```

The compliance tests are `tests/test_compliance_docs.py`,
`tests/test_openrouter_compliance.py`, `tests/test_huggingface_compliance.py`,
and `tests/test_licensing.py`.
