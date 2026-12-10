# Hosting VOIDAI GPT on Cloudflare

VOIDAI GPT has two hosting paths. Both use the existing Cloudflare account and
leave Supabase URLs, keys, and bindings unchanged.

## 1. Hosted persona model (live now, no GPU)

This is the zero-infrastructure path. Cloudflare runs the model; there is no
server for you to patch or pay for separately.

- Public URL: `https://voidai-gpt.jacoboliverrevellangel.workers.dev`
- Health: `GET /health`
- Models: `GET /v1/models`
- Chat: `POST /v1/chat/completions`
- Alias: `POST /voidai-gpt`
- State questions: explicit thresholds, voxels, energy, coherence persistence,
  geometry, shadow-triangle, light-ratio, and Schumann requests return
  `model_used: "voidai-state"` before any provider call.
- Auth: `Authorization: Bearer <VOIDAI key>` or `X-VOID-KEY: <VOIDAI key>`
- Base model: OpenAI `gpt-oss-20b`, Apache-2.0
- Persona: VOIDAI Astra, using `astra/system_prompt.txt`
- Full custom weights: no

Example:

```bash
curl -s https://voidai-gpt.jacoboliverrevellangel.workers.dev/v1/chat/completions \
  -H "Authorization: Bearer $VOIDAI_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Who are you?"}],"max_tokens":120}'
```

### How the request flows

```text
app / curl
  -> voidai-gpt Worker
     -> Cloudflare Workers AI @cf/openai/gpt-oss-20b
        OR, when Workers AI quota is exhausted,
     -> void-ai-proxy Worker /voidai-gpt
        -> Groq openai/gpt-oss-20b
        -> OpenRouter
        -> Pollinations
```

The `voidai-gpt` Worker is a service binding client of `void-ai-proxy`. No
public Worker-to-Worker fetch is used, so Cloudflare error 1042 does not apply.

### Free-plan quota

Workers AI free allocation is 10,000 neurons per day. It is currently used up,
so the hosted Worker routes through `void-ai-proxy` to Groq. When the quota
resets, or after upgrading to Workers Paid, switch back to Workers AI:

```bash
cd cloudflare-worker
printf '%s' '0' | npx wrangler secret put PREFER_UPSTREAM --config wrangler.gpt.toml
```

Set it to `1` to prefer the `void-ai-proxy` route again.

### Deploy or update

```bash
cd cloudflare-worker
npx wrangler deploy --config wrangler.gpt.toml
```

Secrets on the `voidai-gpt` Worker:

- `VOIDAI` - same key the app uses
- `UPSTREAM_URL` - `https://void-ai-proxy.jacoboliverrevellangel.workers.dev`
- `PREFER_UPSTREAM` - `1` for the proxy route, `0` for Workers AI

The main Worker also exposes `POST /voidai-gpt` with the same request and
response shape. That route is backed by Groq/OpenRouter/Workers AI and is
deployed as Worker **3.8.36**.

## 2. Host your own checkpoint (custom weights)

Cloudflare Workers AI does not accept arbitrary full model weights. It only
accepts LoRA adapters for specific Mistral, Llama, and Gemma bases, not
`gpt-oss`. To serve `voidai-gpt-tiny-demo.pt` or a larger checkpoint you built,
you need a container or GPU host.

Use the included server:

```bash
python3 voidai-gpt/serve.py \
  --ckpt voidai-gpt-tiny-demo.pt \
  --tokenizer voidai-gpt-tiny-demo-tokenizer.json \
  --host 0.0.0.0 --port 8000 \
  --model-name voidai-gpt \
  --api-key "$VOIDAI_MODEL_KEY"
```

Put that behind any HTTPS host. Then set these on `void-ai-proxy`:

```bash
cd cloudflare-worker
npx wrangler secret put OWN_MODEL_URL   # https://your-host.example.com
npx wrangler secret put OWN_MODEL_NAME  # voidai-gpt
npx wrangler secret put OWN_MODEL_KEY   # same as serve.py --api-key
npx wrangler secret put OWN_MODEL_PRIMARY # 1 to try it first
npx wrangler deploy
```

Do not point `OWN_MODEL_URL` at `voidai-gpt.jacoboliverrevellangel.workers.dev`
while that Worker uses `UPSTREAM_URL=void-ai-proxy`. That creates a request
loop.

### Cloudflare Containers

If your account has Containers enabled, the same `serve.py` can run in a
container. The container needs Python, torch, and the checkpoint. CPU-only is
fine for the tiny and small configs; the 85M, 304M, and 1.2B configs need a
GPU host for useful speed.

## Registry RLS

The Worker reads `voidai_models` with the Supabase anon key. If that table has
RLS enabled, it needs an explicit select policy or `/sync/status` reports
`model_registry: 0` even when the SQL editor can see the rows.

Apply [`../supabase/registry_rls.sql`](../supabase/registry_rls.sql):

```sql
grant usage on schema public to anon, authenticated;
grant select on public.voidai_models to anon, authenticated;
alter table public.voidai_models enable row level security;
drop policy if exists voidai_models_read_enabled on public.voidai_models;
create policy voidai_models_read_enabled
  on public.voidai_models for select to anon, authenticated
  using (enabled = true);
notify pgrst, 'reload schema';
```

This is select-only. Anon cannot insert, update, or delete registry rows.
Verified result: `/sync/status` reports `model_registry: 2` and
`model_registry_ready: true`.

`own_model.configured` can still be `false` because `voidai-astra.base_url` is
null. The registry row is metadata; it does not become an inference endpoint
until `base_url` points to a real host. Do not point it at the hosted
`voidai-gpt` Worker while that Worker upstreams to `void-ai-proxy`.

## 3. Supabase and GitHub roles

Supabase is the control plane, not an inference runtime. It stores users,
memory, reflections, sync state, and the `voidai_models` registry. It cannot run
PyTorch inside an Edge Function.

GitHub stores the source and release assets. GitHub Actions can train or test,
but it is not a persistent public inference server.

Recommended split:

| Service | Job |
|---|---|
| GitHub | source, releases, checkpoints, SHA-256, signed manifest |
| Supabase | auth, memory, sync, model registry metadata |
| Cloudflare `voidai-gpt` | public OpenAI-compatible endpoint |
| Cloudflare Workers AI | GPU inference for open `gpt-oss-20b` when quota allows |
| Groq / OpenRouter | fallback inference when Workers AI quota is exhausted |
| Container or GPU host | your own custom checkpoint |

## Limits

- The hosted endpoint is `gpt-oss-20b` with the VOIDAI Astra prompt. It is not
  the 0.9M from-scratch checkpoint.
- The from-scratch model is in `voidai-gpt/`; it is real code and a real trained
  demo, but it is not a 20B model.
- Cloudflare Workers AI free tier is 10,000 neurons per day.
- The hosted endpoint caps output at 4,096 tokens.
- The `VOIDAI` key is required for chat. Health and model listing are public.


## Deploy from GitHub Actions

The repository includes `scripts/deploy-gpt.workflow.yml`, a ready-to-copy
GitHub Actions workflow. Copy it to `.github/workflows/deploy-gpt.yml` in a
repository where the token has `workflow` scope. It deploys `wrangler.gpt.toml`
when `voidai-gpt-worker.js` changes on `main`, or when run manually. Configure
these repository secrets first:

- `CLOUDFLARE_API_TOKEN` with Workers Scripts edit access
- `CLOUDFLARE_ACCOUNT_ID`

The existing `VOIDAI` Worker secret is preserved across deploys. Set it once if
it is missing:

```bash
cd cloudflare-worker
npx wrangler secret put VOIDAI --config wrangler.gpt.toml
```


For a direct deploy without GitHub Actions:

```bash
./scripts/deploy_gpt_worker.sh
```

The script runs `wrangler deploy --config wrangler.gpt.toml` from
`cloudflare-worker/`.
