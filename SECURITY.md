# Security policy

VOIDAI is a general-purpose assistant with a Cloudflare Worker, Supabase
storage, mobile WebViews, a desktop tray client, and a Python CLI/SDK. This page
explains how to report a vulnerability and what is in scope.

## Supported versions

Security fixes target the latest tagged release and the current `main` branch.
Older releases may not receive a fix. The current release is listed in
`README.md` and `CHANGELOG.md`.

## Report a vulnerability

Do not open a public issue for a security problem. Send a private report to:

- Email: jacobgrainger@live.co.uk
- Repository security advisory: use the "Report a vulnerability" button on the
  GitHub Security tab.

Spam and harassment will be deleted without response. A legitimate security
report is never treated as spam.

Include:

- A short description and impact.
- The affected surface (Android, iOS, desktop, CLI, Worker, SDK, release
  pipeline).
- The version, commit, or release tag.
- Reproduction steps or a minimal proof of concept.
- Any suggested fix.

Do not include real provider keys, Supabase tokens, gate keys, passwords, private
keys, or another person's data. Redact screenshots and logs. If a secret may have
leaked, say so without pasting the value.

## What to expect

- Acknowledgement within 3 business days.
- An initial assessment within 7 business days.
- A fix or mitigation plan for a confirmed high-severity issue as soon as
  practical.
- Credit in the release notes if you want it and disclosure is coordinated.

These are targets, not a legal guarantee. This project has no bug bounty.

## Safe harbour

If you act in good faith, avoid privacy violations, avoid service disruption,
and give the maintainers reasonable time to fix the issue before disclosure, the
maintainers will not pursue legal action for your research. This does not
authorise access to another person's account, data, or system, and it does not
override the law.

## In scope

- Authentication and session handling.
- Worker gate checks, CORS, and request authorisation.
- Supabase row scoping, RLS, and cross-user data access.
- Secret leakage in source, logs, errors, releases, or app bundles.
- Prompt injection that crosses a security boundary or exposes secrets.
- Path traversal, unsafe file handling, and attachment validation.
- Release signing, checksums, manifest coverage, and update integrity.
- WebView, deep-link, and OAuth callback handling.
- Image, vision, protein, and search endpoints.
- Desktop IPC, local server, and hotkey handling.
- Denial of service that is cheap to trigger and affects other users.

## Out of scope

- Model hallucinations, biased output, or wrong answers without a security
  boundary crossing.
- Missing security headers on a static marketing site.
- Reports that require a rooted device, a compromised browser, or a malicious
  extension already controlling the user's device.
- Social engineering of the maintainers.
- Spam, bulk requests, or automated scanning that disrupts the service.
- Claims that a symbolic PHB or quantum feature is not real sentience or real
  quantum hardware. The documentation already says so.
- Third-party provider outages or provider-side vulnerabilities. Report those to
  the provider.

## Security baseline

- Provider keys stay in Worker secrets. The app carries only the Worker gate key
  and the Supabase anon key.
- Remote URLs must be HTTPS. Plain HTTP is for loopback or local development.
- Untrusted scholarly XML is parsed with `defusedxml`.
- PyTorch checkpoints load with `weights_only=True`.
- Local STT and model servers bind `127.0.0.1` by default. Set `--host` or
  `VOIDAI_STT_HOST` explicitly to expose them.
- Hugging Face downloads accept `HF_REVISION`; pin a commit for reproducible
  builds.
- Shell launchers use `#!/usr/bin/env bash` so Termux, Linux, macOS, and Git Bash
  all resolve the interpreter.
- Gate comparisons are timing-safe.
- Release assets have SHA-256 sidecars and an ML-DSA-65 manifest signature.
- `scripts/check_secrets.py` scans tracked files for credential-shaped strings.
- `scripts/check_release_assets.py` scans APK/IPA archives before publishing.

See [docs/COMPLIANCE.md](docs/COMPLIANCE.md) for provider terms, data flows, and
the operator hardening checklist.
