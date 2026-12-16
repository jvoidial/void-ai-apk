# Full release: apps, GPT, and Astra

`release.yml` builds the app packages and can also build full model weights on
the same run. The default tag-push path still builds only the app packages.
Full models are opt-in because they need a CUDA runner and reviewed data.

## Automatic app release on version bump

`.github/workflows/release-on-version.yml` runs when a push to `main` changes
the Android, iOS, desktop, or README version. It validates every surface with
`scripts/release_version.py`, creates the `v<version>` tag when it is missing,
and dispatches `release.yml`. A tag that already points at another commit is
rejected, so a version cannot be reused. `release-check.yml` verifies releases
created by the dispatch as well as releases created by a manual tag push. The
full-model path stays opt-in.

## What one run produces

App assets, published to the GitHub release:

- VOIDAI and VOIDAI BOT APKs
- VOIDAI and VOIDAI BOT unsigned IPAs
- Linux, Windows, and macOS desktop archives
- Linux, Windows, and macOS terminal archives
- Python wheel and sdist
- source ZIP
- tiny demo GPT/Astra checkpoints, tokenizers, and the demo models index
- SHA-256 sidecars and the signed ML-DSA-65 manifest

Full model assets, uploaded to Hugging Face:

- merged VOIDAI Astra QLoRA checkpoint, built on `unsloth/gpt-oss-20b`
  (the production own-model basis, `model_target=astra` by default)
- optional full VOIDAI GPT research checkpoint, built from a reviewed text
  corpus (`model_target=gpt` or `both`)
- model metadata and weight hashes attached to the GitHub release

The GitHub release does not store multi-gigabyte weights. It stores the model
notes and SHA-256 manifest. Hugging Face stores the weights.

Hugging Face hosting is optional and subject to Hugging Face's
[Terms of Service](https://huggingface.co/terms-of-service),
[Content Policy](https://huggingface.co/content-policy), and
applicable export law. Hugging Face may restrict access in some countries, and
Inference Endpoints run only in selected North America and Europe regions. The
app itself adds no country allowlist. See
[HUGGING_FACE.md](HUGGING_FACE.md) for the upload, model-card, licence, and
`HF_TOKEN` checklist.

## Prerequisites

1. A self-hosted GitHub Actions runner with CUDA. Use the label `gpu`, or pass
   your own label with `model_runner`.
2. Enough VRAM:
   - Astra QLoRA on `gpt-oss-20b`: about 16 GB minimum, 24 GB comfortable.
   - GPT `base`: one modern GPU.
   - GPT `1b`: eight or more GPUs, or a long rented run.
3. Reviewed training data available on the runner:
   - `astra_data`: user/assistant JSON or JSONL conversations. Required for the
     default `model_target=astra`.
   - `gpt_data`: a text, JSON, or JSONL corpus. Required only for
     `model_target=gpt` or `both`.
4. Hugging Face Trusted Publishers on the selected model repos. No `HF_TOKEN`
   secret is needed. The workflow exchanges the GitHub Actions OIDC token for a
   one-hour repo-scoped token. Add a publisher on each model repo with provider
   `GitHub Actions`, repository `jvoidial/void-ai-apk`, and the workflow
   (`release.yml`, `build-voidai-gpt.yml`, or `build-astra.yml`). If you leave
   the workflow claim empty, pin the branch instead.
5. Hugging Face repositories. `astra_hf_repo` is required for the default
   Astra build; `gpt_hf_repo` is required only for `gpt` or `both`. Add an
   account CI/CD identity for `VOIDASI` if the build downloads gated base
   models, and pass `-f hf_read_resource=VOIDASI`.

Do not use closed-model outputs as training data. Do not upload private
conversations without review and consent.

## One command

The tag must already exist. To build from the current commit, create and push a
tag first, then dispatch the workflow against it:

```bash
gh workflow run release.yml \
  -f tag=v1.8.55 \
  -f build_models=true \
  -f model_target=astra \
  -f model_runner=gpu \
  -f astra_base=unsloth/gpt-oss-20b \
  -f astra_epochs=1 \
  -f astra_data=/data/reviewed-conversations.jsonl \
  -f astra_hf_repo=your-org/voidai-astra-20b
```

To include the optional from-scratch GPT research model, add
`-f model_target=both`, `-f gpt_mode=base`, `-f gpt_data=/data/gpt-corpus`, and
`-f gpt_hf_repo=your-org/voidai-gpt-base`. For the 1B GPT configuration, use
`-f gpt_mode=1b`.

The model job fails before training if the repo for the selected target,
`gpt_data` for a non-`tiny` GPT build, or `astra_data` for an Astra build is
missing. This prevents a release from silently publishing demos as full models.

App jobs build the requested tag. The model job checks out the repository
default branch, so an older tag can still use the latest trainer scripts. The
model metadata records the tag and the Hugging Face repos used for the build.

## Cloud GPU and simulation

For a rented GPU or notebook instead of a GitHub runner, use
`scripts/cloud_gpu_build.sh`. For a CPU-only end-to-end simulation, use
`scripts/simulate_full_build.py`. See [CLOUD_GPU.md](CLOUD_GPU.md).

## Separate model runs

Use these when you want to build weights without rebuilding the apps:

```bash
gh workflow run build-voidai-gpt.yml \
  -f mode=base \
  -f runner=gpu \
  -f data=/data/gpt-corpus \
  -f upload_hf=true \
  -f hf_repo=your-org/voidai-gpt-base

gh workflow run build-astra.yml \
  -f runner=gpu \
  -f base=unsloth/gpt-oss-20b \
  -f data=/data/reviewed-conversations.jsonl \
  -f epochs=1 \
  -f upload_hf=true \
  -f hf_repo=your-org/voidai-astra-20b
```

## Serving

The Astra merged model is a standard Transformers checkpoint. Create a TGI or
vLLM Inference Endpoint for the Hugging Face repo and point the Worker at it:

```bash
cd cloudflare-worker
npx wrangler secret put OWN_MODEL_URL
npx wrangler secret put OWN_MODEL_NAME
npx wrangler secret put OWN_MODEL_KEY
npx wrangler secret put OWN_MODEL_PRIMARY
npx wrangler deploy
```

The from-scratch VOIDAI GPT is a custom PyTorch architecture. Hugging Face can
store it, and its packaged `serve.py` can serve it on a GPU host, but TGI and
vLLM cannot load it as a standard Transformers model.

## Verification

After the release is published:

```bash
gh workflow run release-check.yml -f tag=v1.8.55
```

For a local check of a downloaded release:

```bash
mkdir -p release-assets
gh release download v1.8.55 --dir release-assets
(cd release-assets && for f in *.sha256; do sha256sum -c "$f"; done)
python3 scripts/verify_pq_release.py \
  --manifest release-assets/release-manifest.json \
  --signature release-assets/release-manifest.json.mldsa65.sig \
  --public-key release-assets/ml-dsa-65-public.pem \
  --root release-assets \
  --require-all
python3 scripts/verify_release_packages.py \
  --version 1.8.55 --sdk-version 0.7.13 release-assets
python3 scripts/check_hf_model_card.py astra/MODEL_CARD.md
```

The verifier checks APK signatures, IPA package identities, desktop and terminal
archives, wheel/sdist contents, source ZIP contents, SHA-256 sidecars, and the
ML-DSA-65 manifest. `--require-all` fails when an uploaded artifact is missing
from the manifest. The manifest itself, its signature, and its SHA-256 sidecar
are the only files excluded from coverage.

v1.8.53 was verified this way: 45 assets, 20 SHA-256 sidecar files, a signed
manifest covering 42 files, and 257 package checks across 18 assets. v1.8.55
is the current release; current main is 1.8.55. v1.8.55 adds six terminal
archives and six sidecars, and the verifier now requires 24 package assets.

v1.8.50 was verified with 45 assets, 25 SHA-256 sidecar entries, a signed
manifest covering 42 files, and 233 package checks across 18 assets.
