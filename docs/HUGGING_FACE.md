# Hugging Face hosting and compliance

Hugging Face is an optional host for VOIDAI GPT and VOIDAI Astra weights. The
app itself does not require Hugging Face, and the default chat path uses the
Cloudflare Worker and its provider fallbacks.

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
base_model: Qwen/Qwen3-8B
library_name: transformers
pipeline_tag: text-generation
```

Upload the model card as the repository README:

```bash
huggingface-cli upload YOUR_ORG/voidai-astra ./astra/out/voidai-astra-merged .
huggingface-cli upload YOUR_ORG/voidai-astra astra/MODEL_CARD.md README.md
```

The from-scratch `voidai-gpt` checkpoint is a custom PyTorch architecture. It is
published at [VOIDASI/voidasi-gpt](https://huggingface.co/VOIDASI/voidasi-gpt)
with a custom Transformers export under `transformers/` that requires
`trust_remote_code=True`, plus the native `serve.py`. The public checkpoint is
a 0.9M-parameter CPU training check, not full production weights.

## Published repositories

- [VOIDASI/voidasi-gpt](https://huggingface.co/VOIDASI/voidasi-gpt) — real
  CPU-trained tiny checkpoint, 18 facets, native server, and tested Transformers
  export.
- [VOIDASI/voidasi-gpt-0.6b](https://huggingface.co/VOIDASI/voidasi-gpt-0.6b) —
  CPU LoRA preview of Qwen3-0.6B with merged bfloat16 weights, adapter,
  training report, and model card.
- [VOIDASI/voidasi-gpt-8b-adapter](https://huggingface.co/VOIDASI/voidasi-gpt-8b-adapter) —
  the Qwen3-8B QLoRA adapter preview, with checkpoints and a SHA-256 manifest.
- [VOIDASI/voidasi-gpt-8b](https://huggingface.co/VOIDASI/voidasi-gpt-8b) —
  the merged 8B preview built from that adapter. The five safetensors shards,
  index, tokenizer, licence, and merge manifest are present. `MODEL_STATUS.json`
  reports `production_weights: false` and `evaluation: pending`; it is not a
  production claim until a fixed-prompt evaluation is published.
- [VOIDASI/glp-qwen3-0.6b](https://huggingface.co/VOIDASI/glp-qwen3-0.6b) —
  a 114 KB GLP over-refusal vector for `Qwen/Qwen3-0.6B`, published with a
  SHA-256 manifest. It is runtime steering, not a checkpoint.
- [VOIDASI/voidasi-astra](https://huggingface.co/VOIDASI/voidasi-astra) — the
  production QLoRA target. It currently carries the recipe and training gates,
  not full weights. `MODEL_STATUS.json` reports `trained: false`.
- [VOIDASI/voidasi-bot](https://huggingface.co/spaces/VOIDASI/voidasi-bot) — BOT
  release index. The reviewed source is mirrored in `hf-spaces/voidasi-bot/`
  and uploaded with `.github/workflows/sync-hf-spaces.yml`.
- [VOIDASI/voidasi-gpt](https://huggingface.co/spaces/VOIDASI/voidasi-gpt) —
  static model page for the 0.6B preview.
- [VOIDASI/voidasi-system](https://huggingface.co/spaces/VOIDASI/voidasi-system)
  — system map.
- Dataset repositories: `voidasi-astra-seed`, `voidasi-gpt-corpus`,
  `voidasi-coherence-curriculum`, `voidasi-production-prompts`,
  `voidasi-curriculum`, and `voidasi-production-curriculum`.

## Dataset viewer configs

A dataset repository with several JSONL files must declare explicit `configs`
in its README front matter when the files have different columns. Without them,
the viewer treats every JSONL file as part of the default config and fails with
`DatasetGenerationError: CastError` when it reaches a file with different keys.

Example:

```yaml
configs:
- config_name: default
  data_files:
  - split: train
    path: train.jsonl
  - split: validation
    path: val.jsonl
  - split: test
    path: test.jsonl
- config_name: eval
  data_files:
  - split: train
    path: eval_prompts.jsonl
```

Keep training rows in one schema (`messages`, `facet`, `provenance`) and keep
`eval_prompts.jsonl` in its own config. Do not merge prompt-only rows into a
conversation split; the columns do not match by design.

Full Astra or from-scratch GPT weights require a self-hosted CUDA run, a
reviewed 5k-20k example set, and an evaluation report. The workflows are
`build-astra.yml` and `build-voidai-gpt.yml`.

## Licensing

- Base weights: `Qwen/Qwen3-8B`, Apache 2.0.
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

### Proving the token writes

A token that answers `whoami` can still be refused for writes, which is what a
revoked or read-only Actions secret looks like from a workflow. Check before a
job runs:

```sh
HF_TOKEN=... python3 scripts/check_hf_token.py \
  --repo space:VOIDASI/voidasi-bot \
  --repo dataset:VOIDASI/voidai-package
```

The probe posts one byte to the `preupload` endpoint, which reports the upload
mode and creates no commit. Every Hugging Face workflow runs this check first
and stops with the fix in the log instead of a traceback: create a write token
at <https://huggingface.co/settings/tokens> and store it as the `HF_TOKEN`
repository secret under Settings, Secrets and variables, Actions. A
fine-grained token needs write on the VOIDASI repositories; the Space deploy
also needs to create repositories.

## Release synchronization

`hf-spaces/voidasi-bot/releases-history.json` is the complete published-tag
index. Its `latest` field names the newest app release and `newest` the newest
tag of any lane, so a desktop or GGUF publish does not displace the app
version. `scripts/sync_release_history.py` refreshes it after every release.

The signed `releases.json` carries the newest twelve entries with full asset
metadata plus a `versions` list naming every app version and its sidecar under
`releases/<tag>.json`. Each version is labelled with its own trust level:
`pinned` when the build was signed with the key in `keys/`, `self-signed` when
it carried a one-off key, and `none` when it was published before signing
existed. `scripts/sync_release_index.py --tag <tag>` publishes one release;
`--backfill` adds a sidecar for every app release the index is missing, so a
version can never drop out of the Space. `scripts/sync_release_index.py
--refresh` rebuilds the current tag in place. The index always includes every
release asset, including terminal APK and IPA files that were added after the
first release template.

The 0.6B preview is copied from Hugging Face into every GitHub release by
`scripts/fetch_own_model_release_assets.py`. Verify both hosts after a release:

```bash
python3 scripts/check_model_sync.py
```

It compares the Hugging Face LFS SHA-256 (`lfs.oid`) with the GitHub release
digest, and checks the small model-card and status files by SHA-256. This is a
public check and needs no HF token. It does not upload or modify either host.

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
