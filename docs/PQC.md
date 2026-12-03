# Post-quantum cryptography (PQC) plan

VOIDAI does **not** implement application-level post-quantum cryptography.
Transport uses hybrid PQ key exchange, but no PQ signatures or KEMs are
implemented in app code. This is deliberate: a home-grown Kyber/Dilithium
implementation would be worse than having none.

## What ships today

- TLS to the Cloudflare Worker negotiates hybrid X25519MLKEM768.
- Supabase OAuth and storage negotiate hybrid X25519MLKEM768.
- Certificate signatures remain ECDSA P-256 because public CAs do not yet
  issue PQ certificates. That is an authentication limit shared by the whole
  public Web, not a VOIDAI-specific setting.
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

## Verified hybrid transport

On 2026-12-03 the Worker and Supabase endpoints both completed TLS 1.3 with
`TLS_AES_256_GCM_SHA384`, a valid certificate chain, and a negotiated
`X25519MLKEM768` key exchange. Re-run the check with OpenSSL 3.5+:

    python3 scripts/check_tls_pq.py

The script fails unless both the hybrid group and certificate verification
succeed. It checks transport only; it does not test application cryptography.

There is no public evidence that RSA-2048 or elliptic-curve cryptography has
been broken. A hybrid exchange is still the right default because it requires
an attacker to break both X25519 and ML-KEM-768. Ethereum wallet signatures and
Android APK signing remain classical by protocol; changing them unilaterally
would break compatibility, so they are tracked rather than replaced.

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
| TLS transport | Hybrid X25519MLKEM768 verified on Worker and Supabase |
| Worker gate key | Classical shared secret |
| Supabase JWT | Provider-managed |
| Release signing | Classical APK/IPA signing |
| Application PQC endpoints | Not implemented |
| Desktop client PQC | Not implemented |

Do not add a `pqc` badge to the app or release notes until the TLS check and
library KAT tests are part of CI.
