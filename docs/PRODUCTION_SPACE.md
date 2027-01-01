# Production Space

`hf-spaces/voidasi-production` is a Gradio Space that runs on free CPU and
calls a free Groq or OpenRouter model. It is a hosted client, not the VOIDASI
fine-tune and not local inference.

## Deploy

The one-click path is the GitHub Actions workflow **Deploy VOIDASI Production
Space**. It needs these repository secrets:

- `HF_TOKEN` with write access to `VOIDASI`
- `GROQ_API_KEY` or `OPENROUTER_API_KEY`

The workflow:

1. validates the bundle with `scripts/deploy_production_space.py --dry-run`;
2. creates or updates `VOIDASI/voidasi-production`;
3. writes the provider key as a Space secret, never into a file;
4. uploads the Space;
5. waits for `RUNNING` or `SLEEPING`;
6. prints the Space URL.

### When the create call answers 401

`VOIDASI/voidasi-production` does not exist yet: the account holds
`voidasi-bot`, `voidasi-gpt`, and `voidasi-system`. Every run of the workflow so
far stopped at `POST /api/repos/create` with `401 Unauthorized`, and the message
`Invalid username or password` means the repository secret is a read-only or
fine-grained token. A token that reads `whoami` can still be refused here.

Fix, once:

1. Create a token with write access at
   <https://huggingface.co/settings/tokens>, then replace the `HF_TOKEN`
   repository secret.
2. Either rerun the workflow, which creates the Space, or create it by hand at
   <https://huggingface.co/new-space> and rerun to upload the bundle.

The script prints that guidance instead of a traceback when the create call
answers 401 or 403.

## Run locally

```bash
cd hf-spaces/voidasi-production
GROQ_API_KEY=... python3 app.py
```

## Limits

- Free CPU Space; provider rate limits apply.
- Not `VOIDASI/voidasi-gpt-8b` and not a 35B local model.
- No 60k tok/s claim.
- A Space can sleep when idle.
- The gate remains the evidence for the fixed prompt suite.

## The GGUF Space

`deploy/hf-space-gguf` is the other path: it serves the published GGUF with
llama.cpp instead of torch, so the image is small and the weights are 373 MiB.
It answers on `/` with a Gradio chat page and on `/v1/chat/completions` with the
OpenAI schema, in one process on port 7860.

    python3 scripts/deploy_hf_space.py --dry-run \
        --space-dir deploy/hf-space-gguf --repo-id VOIDASI/voidasi-gguf

Hugging Face now answers `402 Payment Required` when a free account creates a
Docker or Gradio Space on `cpu-basic`. Static Spaces remain free. Without PRO,
run the bundle anywhere Docker runs:

    docker build -t voidasi-gguf deploy/hf-space-gguf
    docker run -p 7860:7860 voidasi-gguf

The whole Space lifecycle has a terminal console:

    python3 scripts/hf_space.py all --bundle deploy/hf-space-gguf \
        --repo-id VOIDASI/voidasi-gguf --wait 900

It builds, deploys, waits for `RUNNING`, then sends a prompt and prints the
tokens per second. `plan`, `status`, `verify`, `vars`, `secrets`, `pause`,
`restart` and `delete` are the other subcommands.
