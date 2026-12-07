# Post-quantum cryptography (PQC)

VOIDAI uses post-quantum cryptography in three distinct places:

1. **Transport** — hybrid `X25519MLKEM768` TLS to the Cloudflare Worker and
   Supabase.
2. **Release integrity** — optional ML-DSA-65 signatures over a SHA-256 release
   manifest.
3. **Application tooling** — optional ML-DSA-65 signatures and ML-KEM-768
   encapsulation through the vetted `cryptography` package.

Android APK and iOS IPA signatures remain platform-classical. That is a protocol
and store compatibility limit, not a hidden setting.

## What ships today

- TLS to the Worker negotiates hybrid X25519MLKEM768.
- Supabase OAuth and storage negotiate hybrid X25519MLKEM768.
- Certificate signatures remain ECDSA P-256 because public CAs do not yet issue
  PQ certificates.
- The Worker gate key and Supabase access token are shared/provider-managed
  secrets, not long-term identity keys.
- The Python SDK and desktop client use the same Worker/OpenAI transport.
- `voidai[pqc]` adds ML-DSA-65 and ML-KEM-768 without making the base SDK depend
  on a third-party package.
- `voidai pqc manifest ... --sign` signs the release manifest, not each binary.

## Verified hybrid transport

The check must be re-run for each release environment:

    python3 scripts/check_tls_pq.py

The script fails unless the hybrid group and certificate verification succeed.
It checks transport only; it does not test application cryptography.

## Safe adoption path

1. **Use a vetted implementation.** VOIDAI uses `cryptography` 51+ and OpenSSL
   3.5+. It does not implement ML-KEM, ML-DSA, or custom padding.
2. **Prefer hybrid TLS first.** Hybrid TLS protects traffic without changing
   application key formats.
3. **Add release signatures second.** ML-DSA-65 covers the release manifest and
   every SHA-256 entry in it.
4. **Keep package signing classical.** Android and iOS verifiers require their
   platform schemes. Do not replace them unilaterally.
5. **Migrate stored secrets last.** Re-wrap stored secrets with an envelope key
   from a KMS/HSM that supports hybrid or PQ key exchange. Do not re-encrypt
   production rows until a rollback path exists.
6. **Keep a classical fallback.** A PQ-only deployment without a tested fallback
   is an outage waiting to happen.

## Release manifest

    python -m pip install "voidai[pqc]"
    voidai pqc keygen --out .keys
    voidai pqc manifest dist/* \
      --root dist \
      --version 1.8.33 \
      --out dist/release-manifest.json \
      --sign \
      --key .keys/ml-dsa-65-private.pem

Publish:

- `release-manifest.json`
- `release-manifest.json.mldsa65.sig`
- `ml-dsa-65-public.pem`

Verify:

    voidai pqc verify dist/release-manifest.json \
      --sig dist/release-manifest.json.mldsa65.sig \
      --pub ml-dsa-65-public.pem

The private key stays in the signing environment. Never commit `.keys`.

## ML-KEM-768

    voidai pqc kem-keygen --out .keys
    voidai pqc encapsulate --pub .keys/ml-kem-768-public.pem
    voidai pqc decapsulate \
      --key .keys/ml-kem-768-private.pem \
      --ciphertext BASE64

Encapsulation returns a shared secret and ciphertext. The CLI withholds the
shared secret by default and prints its SHA-256; add `--show-secret` only when
you need to pipe it. Treat the shared secret as key material: do not log it,
paste it into chat, or store it in the repository.

## Current status

| Layer | Status |
| --- | --- |
| TLS transport | Hybrid X25519MLKEM768 verified on Worker and Supabase |
| Worker gate key | Classical shared secret |
| Supabase JWT | Provider-managed |
| Release signing (APK/IPA) | Classical platform signatures |
| Release manifest | Optional ML-DSA-65 signature |
| Application PQC | Optional ML-DSA-65 and ML-KEM-768 via `voidai[pqc]` |
| Quantum Lab | Local statevector simulation, BB84 education, QAOA demo |

## Falsification criteria

- If the selected library cannot pass its known-answer tests, do not ship.
- If hybrid TLS is not negotiated end to end, do not claim PQ transport.
- If the release manifest cannot be verified with the published public key, do
  not publish the release.
- If the migration cannot be rolled back, do not re-encrypt production data.
- If a vendor cannot document key custody and rotation, do not use it for
  release signing.
- Do not add a `pqc` badge to the app or release notes. State the layer and the
  limit.
