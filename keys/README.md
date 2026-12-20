# Release signing key

Every release from v1.8.1 carries an ML-DSA-65 public key, a
`release-manifest.json`, and a detached signature over that manifest.

## The pinned key

```
keys/release-ml-dsa-65-public.pem
fingerprint  a23461cbfec43781        (first 16 hex of sha256 over the PEM, stripped)
sha256       7f7ec92f4975061551fd8e31c8eb6b0931e7e0d6f9bf133663216156596a3bbf
```

It signs **v1.8.49 through v1.8.60**. `scripts/check_release_keys.py` holds every
release at or after the first pinned one to this key, so a release signed with
an unexpected key fails the check instead of quietly passing.

## History

- v1.5.0 - v1.7.20, `desktop-v0.1.*`, `astra-build-*`: **unsigned**, they predate
  the signed manifest.
- v1.8.1 - v1.8.48: each release generated a **fresh keypair**, so the signature
  proves the manifest and the key shipped together, not that this project signed
  it. 44 releases, 44 keys.
- v1.8.49 onward: one key from the `PQC_PRIVATE_KEY` secret
  (`.github/workflows/release.yml`), falling back to a generated key only when
  the secret is absent.

## Verifying a download

```bash
curl -LO https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.60/release-manifest.json
curl -LO https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.60/release-manifest.json.mldsa65.sig
curl -LO https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.60/release-manifest.json.sha256
sha256sum -c release-manifest.json.sha256

python3 -m pip install "voidai[pqc]"
python3 - <<'PY'
from voidai import pqc
print(pqc.verify_file("release-manifest.json", "release-manifest.json.mldsa65.sig",
                      "keys/release-ml-dsa-65-public.pem"))
PY
```

Use the pinned key from this repository, not the `ml-dsa-65-public.pem` attached
to the release: the attached key is what a substituted release would also
replace.

## Rotating the key

Generate a new pair, publish the public half here in the same commit that starts
signing with it, and update the fingerprint above. Releases signed before the
rotation stay verifiable with the old key; the checker reports them as legacy
rather than failed.
