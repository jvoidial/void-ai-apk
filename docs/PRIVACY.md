# VOIDAI privacy notice

This is a privacy notice template for a VOIDAI deployment. The operator must
replace the placeholders, confirm the facts, and have counsel review it before
publishing. It is not legal advice and does not create a certification.

Effective date: 2026-12-06
Operator: [OPERATOR NAME]
Contact: jacobgrainger@live.co.uk

## Scope

This notice covers the VOIDAI apps, desktop client, CLI, SDK, HTTP server, and
the hosted Worker. It does not cover third-party sites you open from VOIDAI or
services you use with your own account.

## What VOIDAI collects

- Account data: a GitHub identity, email address or JWT `sub`, and the session
  token needed to keep you signed in. GitHub OAuth scopes should stay minimal.
- Chat data: prompts, replies, selected mode, and the messages you send.
- Memory data: reflections, working memory, self-narrative, intent state, and
  conversation archives for signed-in users.
- Images and attachments: prompts, generated images, and images you choose to
  analyse. Raw images are not added to chat history by the app.
- Voice data: microphone audio when you enable voice input. Audio is sent to
  your configured speech-to-text endpoint or the browser speech API. VOIDAI does
  not store the audio.
- Local data: conversations, settings, BOT OPS state, and local telemetry under
  the app data directory or browser `localStorage`.
- Legal acceptance data: account or device id, accepted terms and privacy
  versions, acceptance timestamp, IP address, and user agent. The hosted UI
  records this when you accept the terms.
- Technical data: request time, status, model or provider name, and bounded
  error text. Logs must not contain provider keys, gate keys, Supabase tokens,
  passwords, or full prompts.

VOIDAI does not ask for government identifiers, health records, biometric data,
or financial account numbers. Do not send special-category data. The app cannot
reliably detect it.

## Why VOIDAI uses data

- To answer your messages and keep a conversation going.
- To provide memory and continuity when you are signed in.
- To generate or analyse an image you requested.
- To run research, weather, place, protein, or other optional tools you invoke.
- To secure the service, debug failures, enforce limits, and prevent abuse.
- To comply with law and respond to valid legal requests.

## Legal bases

Depending on the deployment, the operator relies on one or more of these:

- Performance of a contract or steps you asked for before a contract.
- Your consent for optional features such as voice, memory, or analytics.
- Legitimate interests in security, abuse prevention, and service reliability.
- Legal obligation.
- Consent and contract evidence for the terms acceptance record. Keep the
  record for as long as the account or the limitation period requires.

The operator must document the basis it actually uses.

## Who receives data

- Cloudflare: Worker hosting, Workers AI, and network security.
- Supabase: authentication, database, and memory storage.
- Groq, OpenRouter, Google, OpenAI, DeepSeek, or another configured model
  provider: the prompt and reply needed to answer you.
- Tavily, Serper, DuckDuckGo, or Google: the search query when you use research
  or live search.
- Pollinations or Cloudflare Workers AI: the image prompt when you generate an
  image.
- ESM Atlas / ESMFold or the configured design backend: the amino-acid sequence
  when you use protein tools.
- Hugging Face: model weights and model card, not your chat data unless you
  point VOIDAI at a Hugging Face endpoint.
- GitHub: OAuth sign-in and release downloads.
- jsDelivr: static Three.js and KaTeX assets.

Each provider processes data under its own terms and privacy policy. See
[COMPLIANCE.md](COMPLIANCE.md) for the current links.

VOIDAI does not sell personal data and does not include an advertising SDK. It
does not use OpenRouter web search, plugins, or server tools.

## International transfers

Cloudflare, Supabase, model providers, search providers, and Hugging Face may
process data outside your country. Where required, the operator must use the
provider's data processing agreement, standard contractual clauses, or another
valid transfer mechanism. The OpenRouter EU endpoint and EU Supabase region are
available when the account and plan support them.

## Retention

- Local history stays until you clear it or uninstall the app.
- Supabase rows stay until you delete the conversation, the operator applies a
  retention policy, or you ask for deletion.
- Legal acceptance rows stay for the account or limitation period because they
  are evidence that the terms were accepted.
- Provider logs follow each provider's retention policy.
- Backups may keep deleted rows for a bounded period. The operator must document
  that period.
- VOIDAI does not keep voice audio.

The operator must set a retention schedule and delete data that is no longer
needed.

## Your choices and rights

Depending on your location, you may have the right to:

- Access the personal data held about you.
- Correct inaccurate data.
- Delete your data.
- Export your data in a portable format.
- Object to or restrict processing.
- Withdraw consent for optional features.
- Complain to a data protection authority.

In the app, you can export a conversation, delete a conversation, clear local
history, sign out, and avoid optional features. The CLI and SDK can export local
data. Account deletion is not automated. Send a deletion request to
jacobgrainger@live.co.uk; the operator must delete the Supabase auth user and
all rows for that user.

## Children

VOIDAI is not directed to children. The operator must set an age gate at 13 or
16 as local law requires and must not knowingly collect data from children
below that age. If you believe a child provided data, contact
jacobgrainger@live.co.uk.

## Security

VOIDAI uses HTTPS for remote services, keeps provider keys in Worker secrets,
uses timing-safe gate checks, bounds input, redacts secrets from errors, and
publishes SHA-256 sidecars and a signed release manifest. Legal acceptance rows
are write-only for clients and are read only through the service role. No system
is perfectly secure. Report a vulnerability through [SECURITY.md](../SECURITY.md).

## Changes

The operator may update this notice. Material changes should be announced in
the app or repository before they take effect. The effective date at the top
shows the current version. A material change may require a new clickwrap
acceptance; the new record keeps the old versions and timestamps.

## Contact

[OPERATOR NAME]
[POSTAL ADDRESS]
jacobgrainger@live.co.uk

Spam and harassment will be deleted without response.

For a hosted deployment, the operator is the data controller. The VOIDAI
maintainers provide the software, not the hosted service.
