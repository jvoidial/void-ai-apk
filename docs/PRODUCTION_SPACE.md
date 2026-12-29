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
