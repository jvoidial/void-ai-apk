# VOIDAI Desktop & Bot 0.6.0 — Security-Hardened Release Prompt

Status: design gate, not shipped. This is the implementation brief for the next
desktop and VOIDAI BOT release. It keeps the existing Worker, Supabase, and PHB
contracts. It does not authorize key changes, a new PHB mode, or a
“quantum-proof” claim. Optional ML-DSA-65 / ML-KEM-768 tooling is documented in
[QUANTUM.md](QUANTUM.md) and [PQC.md](PQC.md).

## Goal

Ship a native Windows/Linux desktop client and a bot backend that feel like a
polished general assistant while remaining honest about cryptography and
conservative about code execution.

Proposed shell: **Tauri 2 + Rust** with a React/TypeScript UI. Keep the existing
Python `VoidBot` as an optional sidecar during the transition; do not move
provider keys into the desktop binary.

The existing Python Tk tray client stays supported until the Tauri build passes
the release gates. Do not delete it in the same release.

## Non-negotiable security invariants

1. **HTTPS only.** Remote URLs must be `https://`. Plain HTTP is allowed only
   for loopback hosts (`localhost`, `127.0.0.1`, `::1`) used for local model
   servers.
2. **No credential-bearing redirects.** HTTP redirects are refused. Never
   forward `Authorization` or `X-VOID-KEY` to a new origin.
3. **Same-origin absolute URLs only.** A generic request helper may not send
   credentials to a URL outside the configured base origin.
4. **Secrets stay out of the frontend.** The Worker gate key, Supabase token,
   and provider keys must never enter WebView memory, logs, telemetry, crash
   reports, or plugin processes. Use the OS keychain; the 0600 config is a
   fallback, not the preferred store.
5. **No silent code execution.** No `eval`, `exec`, `Function`, dynamic
   `require`, `shell=True`, or model-generated shell commands. Tool actions
   require an explicit user confirmation.
6. **Model output is untrusted input.** Markdown, HTML, LaTeX, links, images,
   file names, and tool arguments are sanitized before rendering or execution.
7. **Plugins are denied by default.** No plugin network, filesystem, clipboard,
   microphone, camera, or process access without an explicit permission grant.
8. **Updates are signed.** No unsigned installer, unsigned delta, downgrade, or
   arbitrary update URL.
9. **Telemetry is opt-in.** Default off. No prompts, replies, file names, audio,
   images, keys, or stable user identifiers.
10. **PQ claims are precise.** Hybrid TLS is transport confidentiality. It is
    not application-level PQ encryption or PQ certificate authentication.

## Architecture

```text
desktop/
├─ src-tauri/          Rust shell, keychain, updater, local IPC, PQ policy
├─ ui/                 React + TypeScript, sanitized rendering, theme
├─ sidecar/            Optional Python VoidBot bridge (stdio or local socket)
└─ plugins/            Signed manifests and sandbox launchers

python-src/voidai/    Existing SDK, bot session, PHB layer
cloudflare-worker/    Model gateway, memory, image/vision, gates
```

Rules:

- The desktop talks to the Worker over HTTPS. It does not call model providers
  directly and does not carry provider keys.
- If the Python sidecar remains, authenticate it with a 256-bit random token
  generated at launch. Bind only to loopback or a named pipe. Do not expose it
  on `0.0.0.0`.
- The sidecar may inherit only the minimum environment needed for the SDK. Do
  not pass the full parent environment to plugins or child processes.
- Conversation history is user data. Store it in the OS app-data directory with
  owner-only permissions; encrypt-at-rest is required for cloud sync, not for
  the local cache in the first release.

## Feature requirements and hardening

### 1. Floating cursor UI

Must:

- Detach, always-on-top, resize, dock, collapse to one icon.
- Auto-detect dark/light theme, with a manual override.
- Be keyboard navigable and readable at 100–200% display scaling.

Must not:

- Claim to be invisible to screen capture, remote support, or administrators.
- Capture global keystrokes. A global hotkey is a trigger only.
- Sit above password managers, lock screens, or OS security prompts as a
  click-through overlay.

### 2. Rich text

Use a vetted renderer with an explicit allowlist.

- Markdown: headings, tables, lists, code fences. No raw HTML by default.
- Code: syntax highlighting from a renderer that returns text nodes, not
  injected HTML.
- LaTeX: KaTeX with `trust: false`, `strict: "error"`, and no `\href`,
  `\url`, `\htmlClass`, or `\includegraphics`.
- Links: allow only `http` and `https`; open in the system browser after a
  confirmation; never `javascript:`, `file:`, `data:`, or `vbscript:`.
- Images: allow remote images only from an allowlist or through a proxy. Strip
  EXIF. Reject SVG or sanitize it with a dedicated SVG sanitizer.
- No autoplay audio/video, no iframe embeds, no remote fonts.
- CSP: `default-src 'none'`; script only from the app bundle; no `unsafe-eval`;
  `connect-src` limited to the Worker origin; `frame-ancestors 'none'`.

### 3. Multimodal input/output

Voice:

- Push-to-talk, not always-listening.
- Prefer local `whisper.cpp`. If a remote transcriber is used, require explicit
  consent and show the destination.
- Write recordings to a 0600 temp file, delete after transcription, and never
  include audio in logs or telemetry.
- TTS is local by default. No voice cloning in 0.6.0.

Images:

- `/image` remains Worker-side. Do not add a local unauthenticated image server.
- Enforce prompt length, safety blocklist, response content type, and byte cap.
- Decode images in a sandboxed process or the platform image decoder. Do not
  render SVG. Strip metadata before display or save.

Files:

- Drag-and-drop copies into an app-owned sandbox; do not open files in place.
- Enforce per-file and total-size caps; sniff MIME; reject mismatched types.
- PDF parsing: JavaScript disabled, no embedded file execution, page/time caps.
- Office/macro files: reject macros; convert in a sandbox if supported.
- CSV: escape formula prefixes (`=`, `+`, `-`, `@`) on export.
- Show a prompt-injection warning when file text is inserted into context.

### 4. Plugins

Do not ship a general plugin runtime in 0.6.0 unless it passes the isolation
tests below. A “separate process with limited FS/Net” is not, by itself, a
security boundary.

Manifest requirements:

- JSON Schema validation; max size; UTF-8 only.
- `name`, `version`, `entry`, `permissions`, `publisher`, `signature`.
- `entry` must be a relative path inside the plugin directory. Reject absolute
  paths, `..`, symlinks, hard links, and device files.
- Permission allowlist: `network:<host>`, `files:plugin-data`,
  `clipboard:read`/`write`, `notifications`. Deny `shell`, `process`, `env`,
  `secrets`, and bare `files:*`.
- Signature verification against a pinned publisher key. No signature, no load.
- No auto-update from a plugin. Updates are user-approved and re-verified.

Sandbox requirements:

- Windows: AppContainer or a restricted token plus Job Object limits.
- Linux: bubblewrap or Landlock + seccomp; no network namespace unless granted.
- macOS: sandbox profile; no inherited TCC permissions.
- CPU, memory, wall-clock, file-size, and open-file limits.
- No access to the Worker gate key, Supabase token, browser profile, SSH keys,
  or the user’s home directory.
- IPC: length-prefixed JSON with a schema and a maximum message size. Never
  `pickle`, `eval`, or shell interpolation.

Starter plugins:

- Web search (Tavily): network permission limited to `api.tavily.com`.
- Calculator: no permissions.
- PQ-C helper: no network or filesystem access; use only a vetted library and
  published test vectors. Do not label it “military-grade” or “unbreakable.”

### 5. Post-quantum cryptography

Correct the original wording:

- **TLS key exchange:** hybrid `X25519MLKEM768` is verified on the Worker and
  Supabase. This protects confidentiality against harvest-now-decrypt-later.
- **TLS authentication:** public CAs still issue classical ECDSA/RSA
  certificates. There is no public WebPKI Dilithium/ML-DSA certificate chain in
  this project. Do not claim “Dilithium signatures for all client-server
  traffic.”
- **Application signatures:** optional. If added, use ML-DSA through a vetted,
  maintained binding with known-answer tests. Pin the public key, keep the
  private key in the OS keychain, and support rotation. This is not TLS.
- **No home-grown crypto.** No JavaScript Kyber/Dilithium/Falcon, no custom
  nonce schemes, no “quantum-proof” labels.
- **Settings UI:** never display private keys. Show fingerprints, algorithm,
  creation date, rotation, and an encrypted export/backup flow with a
  confirmation. A compromised desktop can read any key it uses; do not pretend
  otherwise.

Read [docs/PQC.md](PQC.md) before touching this area.

### 6. Dynamic model routing

- Routing and provider keys stay server-side in the Worker.
- The desktop may send a mode and a task hint, not an arbitrary provider URL.
- Allowlist provider hosts; validate the Worker URL at startup and in Settings.
- Timeouts, bounded retries, and a circuit breaker. Do not retry a request that
  may already have executed a tool.
- Tool calls require user confirmation and a visible argument preview.
- Treat retrieved web pages and files as untrusted context. Keep system
  instructions separate from retrieved text.

### 7. Collaboration and persistence

0.6.0 scope: read-only share links, not live multi-user editing.

- Token: at least 256 bits from the OS CSPRNG. Store only a SHA-256 hash.
- Expiry, maximum uses, revocation, and owner-only deletion.
- No email, user id, prompt, or conversation title in the URL.
- `Referrer-Policy: no-referrer`; no token in query strings that leak to third
  parties; no token in logs.
- Rate-limit link creation and access. Return 404 for missing/expired links to
  avoid enumeration.
- Live multi-user chat is deferred until per-user authorization and message
  authenticity are designed.

Encrypted cloud sync:

- Derive a key from a user passphrase with Argon2id and a random salt.
- Encrypt with XChaCha20-Poly1305 or AES-256-GCM; unique nonce per message.
- AAD binds user id, device id, schema version, and message id.
- Do not upload plaintext titles, prompts, file names, or embeddings.
- Provide a recovery code. A lost key means lost history; say so before sync.
- Conflict resolution is explicit; never silently overwrite newer data.

### 8. Auto-update and telemetry

Updates:

- Tauri updater with a pinned minisign public key.
- Windows Authenticode, macOS notarization, Linux signed checksums.
- Reject unsigned, malformed, downgraded, or wrong-channel updates.
- Download over HTTPS, verify before execution, install atomically, keep one
  rollback version.
- Staged rollout and a server-side kill switch. No arbitrary update URL.

Telemetry:

- Off by default. A clear opt-in screen, separate from the license.
- Events limited to latency buckets, error codes, app version, OS family, and
  feature name.
- No prompts, replies, file names, paths, audio, images, keys, tokens, or stable
  device/user identifiers.
- Local aggregation, bounded buffer, retention limit, export/delete control.
- Crash dumps are opt-in and scrubbed.

### 9. Documentation and onboarding

- First-run wizard: Worker URL, gate key, theme, hotkey, microphone consent,
  telemetry choice. No plugin installation by default.
- Explain the difference between hybrid TLS and application PQC in one screen.
- Local API docs (`/docs`) only on loopback, with a per-launch bearer token and
  `Host`/`Origin` validation. No Swagger UI in a production/public bind.
- Do not put real keys, tokens, or user data in examples or screenshots.

## Threat model

| Threat | Asset | Required control |
|---|---|---|
| Network attacker | Gate key, Supabase token, chats | HTTPS, no redirects, same-origin auth, certificate validation |
| Malicious model output | Host, files, keys | Sanitized rendering, no HTML/JS execution, tool confirmation |
| Malicious plugin | Files, keys, network | Signed manifests, OS sandbox, deny-by-default permissions |
| Compromised update | Whole app | Signed manifest, pinned key, no downgrade, atomic rollback |
| Stolen laptop | Local history, tokens | OS keychain, disk encryption guidance, optional app lock |
| Shared session link | Conversation | 256-bit token, hash at rest, expiry, revocation, no PII |
| Telemetry endpoint | User privacy | Opt-in, content-free events, no stable id |
| Local web page / DNS rebinding | Local API | Loopback bind, Host/Origin checks, bearer token, no CORS `*` |
| Prompt injection from files/web | Tools, data | Treat context as untrusted, confirm tools, isolate system prompt |

## Release gates

Run all of these before tagging:

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile $(find python-src voidai-backend -name '*.py')
node --check cloudflare-worker/worker.js
python3 scripts/check_release_assets.py downloads/
python3 scripts/check_tls_pq.py
```

Add and pass:

- `test_sdk_rejects_plaintext_remote_base_url`
- `test_sdk_rejects_cross_origin_absolute_request`
- `test_sdk_does_not_follow_redirects`
- `test_bot_sanitizes_user_and_caps_input`
- plugin manifest traversal/symlink/signature tests
- Markdown/LaTeX XSS corpus
- update signature/downgrade rejection tests
- session token hash/expiry/revocation tests
- telemetry payload content-free assertions
- local API Host/Origin/auth tests
- PQ known-answer tests if any application PQ primitive is added

## Explicit non-goals and claims to avoid

- “Quantum-proof,” “unbreakable,” “military-grade,” or “RSA is broken.”
- “Dilithium secures all TLS traffic.”
- Arbitrary third-party plugin execution in 0.6.0.
- Live multi-user editing without an authorization design.
- Silent telemetry or background screen recording.
- Replacing Ethereum `secp256k1` or Android APK signing with PQ algorithms.
- Bundling provider keys, the Worker gate key, or Supabase service keys.

## Delivery order

1. Land transport hardening and tests (already started in this change).
2. Build the Tauri shell with sanitized Markdown/LaTeX/code and keychain storage.
3. Add voice and file ingestion with local-only defaults.
4. Add signed updates and a hardened local API.
5. Add read-only share links and encrypted sync.
6. Add plugins only after the sandbox passes escape tests; otherwise ship
   built-in tools without a third-party runtime.

The release is not “Grok Bot with PQ” until the gates above pass. Until then it
is a hardened desktop client with verified hybrid TLS and honest limits.
