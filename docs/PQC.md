# Post-quantum cryptography (PQC) plan

VOIDAI does **not** currently implement post-quantum cryptography. This is
deliberate: a home-grown Kyber/Dilithium implementation would be worse than
having none.

## What ships today

- TLS to the Cloudflare Worker uses the provider's managed TLS stack.
- Supabase OAuth and storage use their managed TLS and JWT handling.
- The Worker gate key and Supabase access token are shared secrets, not
  long-term identity keys.
- The Python SDK and desktop client use the same Worker/OpenAI transport.

## Safe adoption path

1. **Use a vetted implementation.** Open Quantum Safe (`liboqs`,
   `liboqs-python`), BoringSSL, OpenSSL 3.5+, or a managed provider that exposes
   ML-KEM/ML-DSA. Never write primitives or custom padding.
2. **Prefer hybrid TLS first.** Deploy X25519MLKEM768 at the edge and verify it
   with `openssl s_client -groups X25519MLKEM768`. This protects traffic without
   changing application key formats.
3. **Add signatures second.** Use ML-DSA-65 (or the provider's equivalent) for
   release-signing and service-to-service tokens only after the library and
   operational key lifecycle are reviewed.
4. **Migrate stored secrets last.** Re-wrap stored secrets with an envelope key
   from a KMS/HSM that supports hybrid or PQ key exchange. Do not re-encrypt
   production rows until a rollback path exists.
5. **Keep a classical fallback.** Hybrid modes are the transition mechanism.
   A PQ-only deployment without a tested fallback is an outage waiting to
   happen.

## Suggested endpoints (future, versioned)

These are design targets, not current routes:

- `POST /pqc/v1/encapsulate`
- `POST /pqc/v1/decapsulate`
- `POST /pqc/v1/sign`
- `POST /pqc/v1/verify`

Each endpoint must state the algorithm, parameter set, encoding, and library
version in its response. Test vectors must come from NIST PQC-CIF or the
library's own KAT suite.

## Falsification criteria

- If the selected library cannot pass its known-answer tests in CI, do not ship.
- If hybrid TLS is not negotiated end to end, do not claim PQ readiness.
- If the migration cannot be rolled back, do not re-encrypt production data.
- If a vendor cannot document key custody and rotation, do not use it for
  release signing.

## Current status

| Layer | Status |
| --- | --- |
| TLS transport | Provider-managed; hybrid PQ not verified by this repo |
| Worker gate key | Classical shared secret |
| Supabase JWT | Provider-managed |
| Release signing | Classical APK/IPA signing |
| Application PQC endpoints | Not implemented |
| Desktop client PQC | Not implemented |

Do not add a `pqc` badge to the app or release notes until the TLS check and
library KAT tests are part of CI.
