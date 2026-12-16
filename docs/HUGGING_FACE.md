# Hugging Face hosting and compliance

Hugging Face is an optional host for VOIDAI GPT and VOIDAI Astra weights. The
app itself does not require Hugging Face, and the default chat path uses the
Cloudflare Worker and its provider fallbacks.

## VOIDASI profile and connection check

The project profile is <https://huggingface.co/VOIDASI>. It is a Hugging Face
user account, not an organization. A read-only check on 2026-12-16 found the
profile reachable with 2 public models, 2 public datasets, 1 public Space, and
1 public container. Private repositories and uploads cannot be verified without
a fresh `HF_TOKEN`.

The hosted verifier checks the profile on every run:

```bash
python3 scripts/verify_hosted_versions.py --chat
```

A passing line looks like:

```text
PASS   Hugging Face VOIDASI   profile reachable; 2 public models, 2 datasets, 1 space
```

## Public system Space and collection

The public system map is
<https://huggingface.co/spaces/VOIDASI/voidasi-system>. It renders the canonical
mode, PHB, geometry, symbolic-consciousness, engine, asset, and build-path data
from `python-src/voidai`. The source is in `hf-space/`; regenerate the manifest
with:

```bash
python3 scripts/build_hf_space.py
python3 -m unittest tests.test_hf_space -v
```

The curated collection is
<https://huggingface.co/collections/VOIDASI/voidasi-system-6b225885bace62e7b130b2cb>.
It groups the two public models, two public datasets, and the system Space.

The Space is static and carries no credentials. It reads `system.json`; it does
not call a model, Supabase, or a private endpoint. The symbolic-consciousness
panel reports the bounded workspace checks and keeps the non-sentience boundary
visible.

To check a specific private repository or endpoint, set a fresh token locally
and use the Hub API. Do not paste the token into chat, a commit, or an issue:

```bash
export HF_TOKEN=...   # fresh write token, never committed
python3 - <<'PY'
import os
from huggingface_hub import HfApi
api = HfApi(token=os.environ["HF_TOKEN"])
print(api.whoami()["name"])
print([m.id for m in api.list_models(author="VOIDASI", token=os.environ["HF_TOKEN"])])
PY
```

Use `VOIDASI/voidasi-astra` for the QLoRA model and `VOIDASI/voidasi-gpt` for
the from-scratch GPT. Pass them as the `hf_repo`, `astra_hf_repo`, or
`gpt_hf_repo` input. `scripts/hf_publish.py` creates the repository as private
unless `--public` is passed.

## Keyless CI/CD

The GitHub Actions model workflows use OIDC instead of a long-lived `HF_TOKEN`
secret. The workflow sets `permissions: id-token: write` and
`HF_OIDC_RESOURCE`, and `huggingface_hub` exchanges the GitHub identity for a
one-hour Hugging Face token.

Configure two different things on Hugging Face:

- **Account CI/CD identity** (`Settings -> Authentication -> CI/CD Access`):
  read-only access to gated repos, your rate limits, and optional Inference
  Providers calls. Use `HF_OIDC_RESOURCE=VOIDASI` for this token. The model
  workflows expose this as the `hf_read_resource` input; leave it empty for
  public base models.
- **Repo trusted publisher** (each model repo's `Settings -> Trusted
  Publishers`): write access to that one model repo. Use
  `HF_OIDC_RESOURCE=VOIDASI/voidasi-gpt` or
  `HF_OIDC_RESOURCE=VOIDASI/voidasi-astra` for uploads.

For the account identity and each repo publisher, pin provider `GitHub
Actions`, repository `jvoidial/void-ai-apk`, and the workflow or branch that
should be allowed. Tokens expire after 60 minutes. A CI/CD identity cannot push
to a repo, and a repo publisher cannot read unrelated private repos.

## Availability

- VOIDAI adds no country allowlist. The default OpenRouter `global` endpoint is
  available worldwide, subject to OpenRouter's own availability. See
  [OPENROUTER.md](OPENROUTER.md).
- Hugging Face hosting is separate. It is governed by Hugging Face's
  [Terms of Service](https://huggingface.co/terms-of-service),
  [Content Policy](https://huggingface.co/content-policy), and
  [Privacy Policy](https://huggingface.co/privacy), plus applicable export and
  sanctions law.
- Hugging Face may restrict or suspend access in some countries. VOIDAI cannot
  promise that a Hugging Face model repository or Inference Endpoint is
  reachable everywhere.
- Inference Endpoints currently run in selected North America and Europe
  regions. They are not a per-request worldwide routing layer. Choose the
  region that matches your users and data-residency policy.
- If you need a globally available default, keep the Cloudflare Worker path.
  Use Hugging Face for custom full weights only when its terms and regional
  availability fit your deployment.

## What to upload

Upload the merged Transformers directory, not the training adapter:

- `config.json`
- tokenizer files
- `*.safetensors`
- the base model's Apache 2.0 licence and NOTICE files
- `README.md` generated from `astra/MODEL_CARD.md`

`astra/MODEL_CARD.md` carries the Hugging Face YAML front matter:

```yaml
license: apache-2.0
base_model: openai/gpt-oss-20b
library_name: transformers
pipeline_tag: text-generation
```

Upload the model card as the repository README:

```bash
huggingface-cli upload YOUR_ORG/voidai-astra ./astra/out/voidai-astra-merged .
huggingface-cli upload YOUR_ORG/voidai-astra astra/MODEL_CARD.md README.md
```

Do not upload the from-scratch `voidai-gpt` checkpoint as a Transformers model.
It is a custom PyTorch architecture. Use its packaged `serve.py` on a GPU host,
or use a standard Transformers checkpoint for TGI/vLLM.

## Licensing

- Base weights: `openai/gpt-oss-20b`, Apache 2.0.
- Fine-tuned Astra derivative: Apache 2.0 with notices preserved.
- The VOIDAI application remains GPL-2.0-or-later.
- Do not train on OpenAI API outputs, closed-model outputs, or another person's
  private conversations.
- Do not remove the base model attribution or licence files.
- If you use a different base, check its model card and licence before upload.

## Data and credentials

- `HF_TOKEN` is a write credential. Keep it in the build runner or a local
  shell; never put it in the APK, IPA, WebView, Worker source, or a public
  model repository.
- Use a private model repository unless you have reviewed every file for
  private data and licence compatibility.
- Do not upload conversation exports, personal data, API keys, or environment
  dumps.
- Keep training data review and consent records outside the model repository.
- Do not bypass gated-model acceptance or access controls.

## Model card checks

Run the local checker before upload:

```bash
python3 scripts/check_hf_model_card.py astra/MODEL_CARD.md
```

It checks the YAML front matter, licence, base model, task tag, and the required
safety and attribution sections. The test suite also covers the model card and
the hosting notes.

## Inference Endpoint

1. Create a private Hugging Face model repository.
2. Upload the merged checkpoint and the model card as `README.md`.
3. Create an Inference Endpoint with vLLM or TGI and choose the region.
4. Point the Worker at the endpoint:

```bash
cd cloudflare-worker
npx wrangler secret put OWN_MODEL_URL      # https://YOUR-ENDPOINT.endpoints.huggingface.cloud/v1
npx wrangler secret put OWN_MODEL_NAME     # voidai-astra
npx wrangler secret put OWN_MODEL_KEY      # HF token or your bearer key
npx wrangler secret put OWN_MODEL_PRIMARY  # 1 to try Astra first
npx wrangler deploy
```

The endpoint key is a secret. It must not appear in the app or in release
assets.

## Operator checklist

1. Confirm the base model licence and keep its NOTICE and licence files.
2. Confirm the training data is owned, consented, and free of closed-model
   outputs.
3. Upload the model card as `README.md`.
4. Use a private repository unless the weights and data are cleared for public
   release.
5. Choose an endpoint region that matches your residency policy.
6. Keep `HF_TOKEN` out of source, app bundles, logs, and release assets.
7. Re-check Hugging Face's terms and regional availability before claiming
   worldwide model hosting.
